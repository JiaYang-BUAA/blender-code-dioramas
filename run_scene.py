"""Unified cross-platform CLI runner for all 16 pure-code Blender 5.2 dioramas.

Usage examples:
  python run_scene.py --list
  python run_scene.py 01 --mode draft
  python run_scene.py 08_ginkgo_bookstore --mode final --threads 4
  python run_scene.py 04 --textures-only
  python run_scene.py 01 --blender "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe"
"""
import argparse
import os
import shutil
import subprocess
import sys

REPO_ROOT = os.path.dirname(os.path.abspath(__file__))

# (id, slug, title, cli_style)
# cli_style:
#   "mode" -> --mode draft|final
#   "flag" -> --draft | --final
#   "res"  -> --res 1024 --samples 48 --tag draft  |  --res 1920 --samples 128 --tag final
#   "pos"  -> draft | final
SCENES = [
    ("01", "01_popup_book",        "Pop-Up Book Library & Cliff Treehouse (摊开立体书)", "mode"),
    ("02", "02_suitcase_amalfi",   "Vintage Suitcase Amalfi Coast (复古皮箱山城)",       "flag"),
    ("03", "03_vertical_metro",    "Vertical Metro City & Underground (双层山城轻轨)",   "mode"),
    ("04", "04_iceberg_aurora",    "Inverted Iceberg Aurora Station (倒锥冰山极光)",     "flag"),
    ("05", "05_cloud_viaduct",     "Cloud Canyon Steam Viaduct (云海蒸汽拱桥)",          "flag"),
    ("06", "06_tree_bakery",       "Spiral Hollow-Tree Forest Bakery (螺旋巨树面包房)",  "mode"),
    ("07", "07_sakura_crossing",   "Sakura Railway Crossing & Tram (樱花铁道平交道)",    "res"),
    ("08", "08_ginkgo_bookstore",  "Autumn Ginkgo Corner Bookstore (穿楼银杏书屋)",      "res"),
    ("09", "09_jiangnan_teahouse", "Misty Jiangnan Canal & Teahouse (江南烟雨茶肆)",     "mode"),
    ("10", "10_cliff_lighthouse",  "Cliffside Lighthouse & Observatory (海崖灯塔)",      "mode"),
    ("11", "11_clocktower_tram",   "Dusk European Clocktower & Tram (黄昏欧式钟楼)",     "pos"),
    ("12", "12_rainy_konbini",     "Rainy Night Underpass Konbini (雨夜高架便利店)",     "res"),
    ("13", "13_darkroom_loft",     "Attic Photo Darkroom & Desk Loft (阁楼摄影暗房)",    "mode"),
    ("14", "14_snow_onsen",        "Snowy Night Onsen Ryokan (雪夜温泉旅馆)",            "mode"),
    ("15", "15_steampunk_dome",    "Steampunk Floating Conservatory (蒸汽朋克温室)",     "mode"),
    ("16", "16_deepsea_dome",      "Deep-Sea Glass Observatory Dome (深海玻璃穹顶)",     "mode"),
]


def find_blender(explicit: str | None) -> str:
    if explicit:
        if os.path.isfile(explicit):
            return explicit
        raise FileNotFoundError(f"Blender executable not found at: {explicit}")
    env_b = os.environ.get("BLENDER_BIN")
    if env_b and os.path.isfile(env_b):
        return env_b
    which_b = shutil.which("blender")
    if which_b:
        return which_b
    common_paths = [
        r"C:\Program Files\Blender Foundation\Blender 5.2\blender.exe",
        "/Applications/Blender.app/Contents/MacOS/Blender",
        "/usr/bin/blender",
    ]
    for p in common_paths:
        if os.path.isfile(p):
            return p
    raise FileNotFoundError(
        "Could not locate `blender` on PATH. Pass `--blender /path/to/blender` or set `BLENDER_BIN`."
    )


def resolve_scene(query: str):
    q = query.strip().lower()
    for entry in SCENES:
        sid, slug, _, _ = entry
        if q in (sid, slug, slug.split("_", 1)[1], str(int(sid))):
            return entry
    raise ValueError(f"Unknown scene '{query}'. Run `python run_scene.py --list` to see all 16 scenes.")


def build_extra_args(cli_style: str, mode: str, views: str | None) -> list[str]:
    args: list[str] = []
    if cli_style == "mode":
        args += ["--mode", mode]
        if views:
            args += ["--views"] + [v.strip() for v in views.split(",") if v.strip()]
    elif cli_style == "flag":
        args += [f"--{mode}"]
        if views:
            args += ["--views", views]
    elif cli_style == "res":
        if mode == "final":
            args += ["--res", "1920", "--samples", "128", "--tag", "final"]
        else:
            args += ["--res", "1024", "--samples", "48", "--tag", "draft"]
        if views:
            args += ["--views"] + [v.strip() for v in views.split(",") if v.strip()]
    elif cli_style == "pos":
        args += [mode]
        if views:
            args += [f"--views={views}"]
    return args


def main():
    parser = argparse.ArgumentParser(description="Build & render any of the 16 pure-code Blender dioramas.")
    parser.add_argument("scene", nargs="?", help="Scene ID (01-16) or folder slug (e.g. 01_popup_book)")
    parser.add_argument("--list", action="store_true", help="List all 16 scenes")
    parser.add_argument("--mode", choices=["draft", "final"], default="draft",
                        help="draft (1024px @ 48spp) or final (1920px @ 128spp)")
    parser.add_argument("--views", default=None,
                        help="Optional comma-separated view subset where supported (e.g. hero or hero,alt)")
    parser.add_argument("--textures-only", action="store_true",
                        help="Only run generate_textures.py (skip Blender)")
    parser.add_argument("--blender", default=None, help="Path to Blender 5.2+ executable")
    parser.add_argument("--threads", type=int, default=0, help="Blender CPU threads (0 = Blender default)")
    args = parser.parse_args()

    if args.list or not args.scene:
        print(f"{'ID':<4} {'Slug':<22} Title")
        print("-" * 78)
        for sid, slug, title, _ in SCENES:
            print(f"{sid:<4} {slug:<22} {title}")
        return

    sid, slug, title, cli_style = resolve_scene(args.scene)
    scene_dir = os.path.join(REPO_ROOT, "scenes", slug)
    tex_script = os.path.join(scene_dir, "generate_textures.py")
    build_script = os.path.join(scene_dir, "build_scene.py")

    print(f"=== [{sid}] {title} ===")
    print(f"[1/2] Generating procedural 2D textures: {tex_script}")
    subprocess.run([sys.executable, tex_script], cwd=scene_dir, check=True)

    if args.textures_only:
        print("[Done] Textures generated.")
        return

    blender_bin = find_blender(args.blender)
    extra = build_extra_args(cli_style, args.mode, args.views)
    cmd = [blender_bin, "-b", "--factory-startup"]
    if args.threads > 0:
        cmd += ["-t", str(args.threads)]
    cmd += ["--python", build_script, "--"] + extra

    print(f"[2/2] Building & rendering in Blender: {' '.join(cmd)}")
    subprocess.run(cmd, cwd=scene_dir, check=True)
    print(f"[Done] Scene outputs saved under: {scene_dir}")


if __name__ == "__main__":
    main()
