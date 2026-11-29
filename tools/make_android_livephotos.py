"""Package all 16 pure-code Blender 5.2 dioramas (Seasons 1-3, excluding #03 aero testcell)
into universal Android single-file Motion Photos (3:4 vertical 1080x1440, MVIMG_*.jpg).

Features:
- Seasons 1 & 2 (10 scenes): Reuses existing verified 1080x1080@30fps raw PNG sequences,
  seamlessly extending the clean studio backdrop top (+180px) & bottom (+180px) via
  smooth border-row gradient extrapolation + gentle anti-band blur -> crisp 1080x1440.
- Season 3 (6 scenes, #12-#17): Uses native 1080x1440@30fps rendered PNG sequences.
- Dual-compatible Android XMP metadata (Google Motion Photo V2 Container:Directory +
  legacy MicroVideo V1 MicroVideoOffset) for Xiaomi HyperOS/MIUI, OPPO ColorOS, vivo OriginOS,
  Huawei/Honor, Samsung OneUI, Google Photos, Xiaohongshu & WeChat Live Photos.
- Full automated verification: decodes still JPEG (1080x1440) AND slices exact embedded MP4
  tail via XMP byte-length to verify via ffprobe!
"""
import io
import os
import re
import sys
import struct
import statistics
import subprocess
import tempfile
import datetime
from PIL import Image

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.environ.get("DIORAMA_VIDEO_ROOT", os.path.join(REPO_ROOT, "output"))
OUT_DIR = os.path.join(ROOT, "android_livephotos_16")
TMP_DIR = os.path.join(OUT_DIR, "_tmp_mp4")
VERIFY_DIR = os.path.join(OUT_DIR, "_verify_stills")

# Complete curated 16-scene lineup (6 brand-new Season 3 structural masterpieces + 10 Seasons 1-2 classics)
SCENES_16 = [
    # Season 3 — 6 Structural Innovation Dioramas (native 1080x1440, 105 frames = 3.5s)
    ("MVIMG_01_popup_book.jpg",    "s3", os.path.join(ROOT, "frames_s3_3x4", "12_book"),     105, 53, "摊开立体书 · 悬崖树屋与浮空图书馆"),
    ("MVIMG_02_suitcase.jpg",      "s3", os.path.join(ROOT, "frames_s3_3x4", "13_suitcase"), 105, 53, "复古皮箱 · 地中海海岸悬崖山城"),
    ("MVIMG_03_vertical_metro.jpg","s3", os.path.join(ROOT, "frames_s3_3x4", "14_metro"),    105, 53, "双层剖面 · 山城穿楼轻轨与地下地铁站"),
    ("MVIMG_04_iceberg_aurora.jpg","s3", os.path.join(ROOT, "frames_s3_3x4", "15_iceberg"),  105, 53, "倒锥冰山 · 极光科考站与冰下蓝鲸"),
    ("MVIMG_05_cloud_viaduct.jpg", "s3", os.path.join(ROOT, "frames_s3_3x4", "16_viaduct"),  105, 53, "悬跨镂空 · 云海峡谷蒸汽火车石拱桥"),
    ("MVIMG_06_tree_bakery.jpg",   "s3", os.path.join(ROOT, "frames_s3_3x4", "17_tree"),     105, 53, "螺旋树干 · 百年巨树三层森林面包房"),
    # Seasons 1 & 2 — 10 Classic Dioramas (existing 1080x1080 -> seamless 1080x1440, 150 frames = 5.0s)
    ("MVIMG_07_sakura.jpg",        "s12", os.path.join(ROOT, "frames", "06_sakura"),         150, 75, "樱花铁道平交道与复古电车"),
    ("MVIMG_08_ginkgo.jpg",        "s12", os.path.join(ROOT, "frames", "01_ginkgo"),         150, 75, "穿楼银杏的秋日街角书屋"),
    ("MVIMG_09_jiangnan.jpg",      "s12", os.path.join(ROOT, "frames", "08_jiangnan"),       150, 75, "江南烟雨石拱桥与临水茶肆"),
    ("MVIMG_10_lighthouse.jpg",    "s12", os.path.join(ROOT, "frames", "04_lighthouse"),     150, 75, "礁石切面上的海崖灯塔与天文屋"),
    ("MVIMG_11_clocktower.jpg",    "s12", os.path.join(ROOT, "frames", "11_clocktower"),     150, 75, "黄昏欧式钟楼与复古有轨电车"),
    ("MVIMG_12_konbini.jpg",       "s12", os.path.join(ROOT, "frames", "02_konbini"),        150, 75, "雨夜高架桥下的 24 小时便利店"),
    ("MVIMG_13_darkroom.jpg",      "s12", os.path.join(ROOT, "frames", "05_darkroom"),       150, 75, "斜顶阁楼里的摄影暗房与桌搭"),
    ("MVIMG_14_onsen.jpg",         "s12", os.path.join(ROOT, "frames", "07_onsen"),          150, 75, "雪夜温泉旅馆与竹林风吕"),
    ("MVIMG_15_steampunk.jpg",     "s12", os.path.join(ROOT, "frames", "09_steampunk"),      150, 75, "蒸汽朋克浮空温室与黄铜飞艇"),
    ("MVIMG_16_deepsea.jpg",       "s12", os.path.join(ROOT, "frames", "10_deepsea"),        150, 75, "深海玻璃穹顶观测站"),
]


def sample_corner_bg_colors(img: Image.Image):
    """Sample pure studio background RGB from left/right top & bottom corners (avoiding center plinth!).
    Uses per-channel median across two 80x16 corner patches to ignore any falling rain/snow particles.
    """
    rgb = img.convert("RGB")
    w, h = rgb.size
    cw, ch = 80, 16

    def patch_median(boxes):
        rs, gs, bs = [], [], []
        for box in boxes:
            p = rgb.crop(box)
            pixels = p.get_flattened_data() if hasattr(p, 'get_flattened_data') else p.getdata()
            for r, g, b in pixels:
                rs.append(r)
                gs.append(g)
                bs.append(b)
        return (int(statistics.median(rs)), int(statistics.median(gs)), int(statistics.median(bs)))

    top_rgb = patch_median([(0, 0, cw, ch), (w - cw, 0, w, ch)])
    bot_rgb = patch_median([(0, h - ch, cw, h), (w - cw, h - ch, w, h)])
    return top_rgb, bot_rgb


def extend_square_to_3x4_pil(img: Image.Image) -> Image.Image:
    """Seamlessly extend a 1080x1080 studio-backdrop diorama frame to 1080x1440 (+180 top / +180 bottom)
    using pure corner-sampled backdrop RGB so foreground plinth tips near y=1079 NEVER smear downward.
    """
    w, h = img.size
    if (w, h) == (1080, 1440):
        return img.convert("RGB")
    img = img.convert("RGB")
    pad = 180
    top_rgb, bot_rgb = sample_corner_bg_colors(img)
    out = Image.new("RGB", (w, h + 2 * pad), bot_rgb)
    out.paste(Image.new("RGB", (w, pad), top_rgb), (0, 0))
    out.paste(img, (0, pad))
    return out


def encode_mp4_3x4(frame_dir: str, kind: str, n_frames: int, mp4_path: str):
    """Encode clean Android-compatible H.264 MP4 (1080x1440, 30fps, yuv420p, +faststart) with quiet -threads 3."""
    inp = os.path.join(frame_dir, "frame_%04d.png")
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error", "-threads", "3",
        "-framerate", "30", "-i", inp,
        "-frames:v", str(n_frames),
    ]
    if kind == "s3":
        cmd += ["-vf", "scale=1080:1440:flags=lanczos,format=yuv420p"]
    else:
        # Pure corner-sampled studio backdrop color bars (+180 top / +180 bottom) -> zero plinth smearing!
        first_frame = Image.open(os.path.join(frame_dir, "frame_0001.png"))
        top_rgb, bot_rgb = sample_corner_bg_colors(first_frame)
        top_hex = f"0x{top_rgb[0]:02x}{top_rgb[1]:02x}{top_rgb[2]:02x}"
        bot_hex = f"0x{bot_rgb[0]:02x}{bot_rgb[1]:02x}{bot_rgb[2]:02x}"
        dur = f"{n_frames / 30.0:.4f}"
        fc = (
            f"color=c={top_hex}:s=1080x180:r=30:d={dur}[top];"
            f"color=c={bot_hex}:s=1080x180:r=30:d={dur}[bot];"
            f"[top][0:v][bot]vstack=inputs=3:shortest=1,format=yuv420p[v]"
        )
        cmd += ["-filter_complex", fc, "-map", "[v]"]

    cmd += [
        "-c:v", "libx264", "-threads", "3",
        "-profile:v", "high", "-level:v", "4.1",
        "-crf", "17", "-preset", "medium",
        "-pix_fmt", "yuv420p",
        "-movflags", "+faststart",
        mp4_path,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg failed for {mp4_path}: {res.stderr}")


def build_xmp_packet(mp4_len: int, presentation_ts_us: int) -> bytes:
    """Build standard Google Motion Photo V2 + legacy MicroVideo V1 dual-compatible XMP XML."""
    xml = (
        '<?xpacket begin="\xef\xbb\xbf" id="W5M0MpCehiHzreSzNTczkc9d"?>'
        '<x:xmpmeta xmlns:x="adobe:ns:meta/" x:xmptk="Adobe XMP Core 5.1.0-jc003">'
        '<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
        '<rdf:Description rdf:about="" '
        'xmlns:GCamera="http://ns.google.com/photos/1.0/camera/" '
        'xmlns:Container="http://ns.google.com/photos/1.0/container/" '
        'xmlns:Item="http://ns.google.com/photos/1.0/container/item/" '
        'GCamera:MotionPhoto="1" '
        'GCamera:MotionPhotoVersion="1" '
        f'GCamera:MotionPhotoPresentationTimestampUs="{presentation_ts_us}" '
        'GCamera:MicroVideo="1" '
        'GCamera:MicroVideoVersion="1" '
        f'GCamera:MicroVideoOffset="{mp4_len}" '
        f'GCamera:MicroVideoPresentationTimestampUs="{presentation_ts_us}">'
        '<Container:Directory>'
        '<rdf:Seq>'
        '<rdf:li rdf:parseType="Resource">'
        '<Container:Item Item:Mime="image/jpeg" Item:Semantic="Primary" Item:Length="0" Item:Padding="0"/>'
        '</rdf:li>'
        '<rdf:li rdf:parseType="Resource">'
        f'<Container:Item Item:Mime="video/mp4" Item:Semantic="MotionPhoto" Item:Length="{mp4_len}" Item:Padding="0"/>'
        '</rdf:li>'
        '</rdf:Seq>'
        '</Container:Directory>'
        '</rdf:Description>'
        '</rdf:RDF>'
        '</x:xmpmeta>'
        '<?xpacket end="w"?>'
    )
    return xml.encode("utf-8")


def inject_xmp_into_jpeg(jpeg_bytes: bytes, xmp_bytes: bytes) -> bytes:
    """Insert a valid APP1 XMP segment immediately after JPEG SOI (0xFFD8) / APP0."""
    if not jpeg_bytes.startswith(b"\xff\xd8"):
        raise ValueError("Invalid JPEG header")
    header = b"http://ns.adobe.com/xap/1.0/\x00"
    payload = header + xmp_bytes
    seg_len = len(payload) + 2
    if seg_len > 65535:
        raise ValueError("XMP segment exceeds 64KB")
    app1 = b"\xff\xe1" + struct.pack(">H", seg_len) + payload

    # Insert right after SOI (or after initial APP0 JFIF if present)
    pos = 2
    if jpeg_bytes[2:4] == b"\xff\xe0":
        app0_len = struct.unpack(">H", jpeg_bytes[4:6])[0]
        pos = 4 + app0_len
    return jpeg_bytes[:pos] + app1 + jpeg_bytes[pos:]


def make_motion_photo(out_jpg: str, kind: str, frame_dir: str, n_frames: int, hero_frame: int):
    # 1. Encode embedded 1080x1440 MP4
    mp4_path = os.path.join(TMP_DIR, os.path.splitext(os.path.basename(out_jpg))[0] + ".mp4")
    encode_mp4_3x4(frame_dir, kind, n_frames, mp4_path)
    with open(mp4_path, "rb") as f:
        mp4_bytes = f.read()
    mp4_len = len(mp4_bytes)

    # 2. Prepare crisp 1080x1440 still cover JPEG from hero_frame
    still_src = os.path.join(frame_dir, f"frame_{hero_frame:04d}.png")
    img = Image.open(still_src)
    if kind != "s3":
        img = extend_square_to_3x4_pil(img)
    else:
        img = img.convert("RGB")
        if img.size != (1080, 1440):
            img = img.resize((1080, 1440), Image.Resampling.LANCZOS)

    # Save a clean copy for visual inspection
    img.save(os.path.join(VERIFY_DIR, os.path.splitext(os.path.basename(out_jpg))[0] + ".png"))

    # Add clean standard EXIF tags so Android gallery timestamps & orientation are valid
    exif = img.getexif()
    now_str = datetime.datetime.now().strftime("%Y:%m:%d %H:%M:%S")
    exif[271] = "Antigravity Studio"       # Make
    exif[272] = "Blender 5.2 Cycles"       # Model
    exif[274] = 1                          # Orientation = Normal
    exif[306] = now_str                    # DateTime
    exif[36867] = now_str                  # DateTimeOriginal

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=95, subsampling=0, exif=exif.tobytes())
    jpeg_bytes = buf.getvalue()

    # 3. Inject dual Motion Photo V2 + MicroVideo V1 XMP metadata & append raw MP4 bytes right after EOI!
    ts_us = int(((hero_frame - 1) / 30.0) * 1_000_000)
    xmp_bytes = build_xmp_packet(mp4_len, ts_us)
    jpeg_with_xmp = inject_xmp_into_jpeg(jpeg_bytes, xmp_bytes)
    final_bytes = jpeg_with_xmp + mp4_bytes

    with open(out_jpg, "wb") as f:
        f.write(final_bytes)

    return len(final_bytes), mp4_len


def verify_motion_photo(jpg_path: str, expected_frames: int):
    """Strictly verify both the JPEG still image AND the exact embedded MP4 byte tail."""
    with open(jpg_path, "rb") as f:
        data = f.read()

    # 1. Verify still JPEG via Pillow
    img = Image.open(io.BytesIO(data))
    w, h = img.size
    assert (w, h) == (1080, 1440), f"Bad still size {(w, h)}"

    # 2. Extract XMP Item:Length & MicroVideoOffset
    m_v2 = re.search(rb'Item:Semantic="MotionPhoto"\s+Item:Length="(\d+)"', data)
    m_v1 = re.search(rb'GCamera:MicroVideoOffset="(\d+)"', data)
    assert m_v2 and m_v1, "Missing MotionPhoto XMP tags!"
    len_v2 = int(m_v2.group(1))
    len_v1 = int(m_v1.group(1))
    assert len_v2 == len_v1, f"Length mismatch V2={len_v2} vs V1={len_v1}"

    # 3. Verify JPEG EOI sits immediately before the MP4 tail AND tail starts with valid ISO BMFF 'ftyp'
    mp4_tail = data[-len_v2:]
    jpeg_head = data[:-len_v2]
    assert jpeg_head.endswith(b"\xff\xd9"), "JPEG head does not end cleanly at EOI (FFD9) right before MP4!"
    assert mp4_tail[4:8] == b"ftyp", f"Embedded MP4 does not start with ftyp atom! Got {mp4_tail[:12]!r}"

    # 4. Run ffprobe on the sliced MP4 tail to confirm decodable video stream!
    with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tf:
        tf.write(mp4_tail)
        tmp_mp4 = tf.name
    try:
        res = subprocess.run(
            [
                "ffprobe", "-v", "error", "-select_streams", "v:0",
                "-show_entries", "stream=codec_name,width,height,r_frame_rate,nb_frames:format=duration",
                "-of", "csv=p=0", tmp_mp4,
            ],
            capture_output=True, text=True, check=True,
        )
        lines = [ln.strip() for ln in res.stdout.strip().splitlines() if ln.strip()]
        stream_info = lines[0] if lines else ""
        dur_info = lines[1] if len(lines) > 1 else ""
        assert f"h264,1080,1440,30/1,{expected_frames}" in stream_info, f"Unexpected MP4 stream: {stream_info}"
        return f"OK | JPG 1080x1440 + MP4 {stream_info} ({float(dur_info):.2f}s)"
    finally:
        if os.path.exists(tmp_mp4):
            os.remove(tmp_mp4)


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    os.makedirs(TMP_DIR, exist_ok=True)
    os.makedirs(VERIFY_DIR, exist_ok=True)

    only = set(sys.argv[1:])
    print(f"=== Packaging Android Motion Photos (1080x1440 3:4) -> {OUT_DIR} ===")
    for fname, kind, fdir, n_frames, hero_f, title in SCENES_16:
        if only and not any(tok in fname for tok in only):
            continue
        if not os.path.isdir(fdir):
            raise FileNotFoundError(f"Missing frame dir: {fdir}")
        out_jpg = os.path.join(OUT_DIR, fname)
        tot_b, mp4_b = make_motion_photo(out_jpg, kind, fdir, n_frames, hero_f)
        v_msg = verify_motion_photo(out_jpg, n_frames)
        print(f"{fname:<30} | {tot_b/1048576:5.2f} MB (MP4 {mp4_b/1048576:4.2f} MB) | {v_msg} | {title}")

    # Clean up temporary standalone MP4s
    for fn in os.listdir(TMP_DIR):
        os.remove(os.path.join(TMP_DIR, fn))
    os.rmdir(TMP_DIR)
    print("ALL_16_ANDROID_MOTION_PHOTOS_VERIFIED")


if __name__ == "__main__":
    main()
