r"""Cross-platform font fallback hook for Pillow (PIL.ImageFont.truetype).

Allows scripts authored on Windows (e.g., referencing C:\Windows\Fonts\msyhbd.ttc)
to run seamlessly on Windows, macOS, and Linux without modifying typography logic.
Override defaults via environment variables:
  DIORAMA_FONT_ZH    - CJK / Simplified Chinese font path
  DIORAMA_FONT_LATIN - Latin sans/serif font path
  DIORAMA_FONT_MONO  - Monospace font path
"""
import os
from PIL import ImageFont

_INSTALLED = False
_ORIG_TRUETYPE = ImageFont.truetype

_CJK_HINTS = ("msyh", "simhei", "simsun", "stkaiti", "stliti", "stxingka", "stxinwei", "sourcehan", "noto", "pingfang", "heiti")
_MONO_HINTS = ("consola", "cour", "mono", "menlo", "dejavusansmono")
_SERIF_HINTS = ("georgia", "times", "serif")

_CANDIDATES = {
    "zh": [
        os.environ.get("DIORAMA_FONT_ZH", ""),
        # Windows
        r"C:\Windows\Fonts\msyhbd.ttc",
        r"C:\Windows\Fonts\msyh.ttc",
        r"C:\Windows\Fonts\simhei.ttf",
        # macOS
        "/System/Library/Fonts/PingFang.ttc",
        "/System/Library/Fonts/STHeiti Medium.ttc",
        "/System/Library/Fonts/Hiragino Sans GB.ttc",
        "/Library/Fonts/Arial Unicode.ttf",
        # Linux
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
    ],
    "mono": [
        os.environ.get("DIORAMA_FONT_MONO", ""),
        r"C:\Windows\Fonts\consolab.ttf",
        r"C:\Windows\Fonts\consola.ttf",
        "/System/Library/Fonts/Menlo.ttc",
        "/System/Library/Fonts/Monaco.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
    ],
    "serif": [
        os.environ.get("DIORAMA_FONT_LATIN", ""),
        r"C:\Windows\Fonts\georgiab.ttf",
        r"C:\Windows\Fonts\georgia.ttf",
        r"C:\Windows\Fonts\timesbd.ttf",
        "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
        "/System/Library/Fonts/Supplemental/Georgia.ttf",
        "/System/Library/Fonts/Times.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf",
    ],
    "latin": [
        os.environ.get("DIORAMA_FONT_LATIN", ""),
        r"C:\Windows\Fonts\segoeuib.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "/System/Library/Fonts/SFNS.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    ],
}


def _pick_category(font_arg: str) -> str:
    low = os.path.basename(str(font_arg)).lower()
    if any(k in low for k in _CJK_HINTS):
        return "zh"
    if any(k in low for k in _MONO_HINTS):
        return "mono"
    if any(k in low for k in _SERIF_HINTS):
        return "serif"
    return "latin"


def _find_existing(category: str):
    order = [category] + [c for c in ("zh", "latin", "serif", "mono") if c != category]
    for cat in order:
        for path in _CANDIDATES[cat]:
            if path and os.path.isfile(path):
                return path
    return None


def _portable_truetype(font=None, size=10, index=0, encoding="", layout_engine=None):
    try:
        return _ORIG_TRUETYPE(font, size=size, index=index, encoding=encoding, layout_engine=layout_engine)
    except OSError:
        fallback = _find_existing(_pick_category(font or ""))
        if fallback:
            try:
                return _ORIG_TRUETYPE(fallback, size=size, index=0, encoding=encoding, layout_engine=layout_engine)
            except OSError:
                pass
        return ImageFont.load_default()


def install_font_fallback():
    global _INSTALLED
    if not _INSTALLED:
        ImageFont.truetype = _portable_truetype
        _INSTALLED = True
