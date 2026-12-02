"""Native font choices plus a bundled CJK font for portable Linux builds."""
import ctypes
import ctypes.util
import sys
from pathlib import Path
from matplotlib import font_manager,rcParams


def configure_fonts(base):
    font=Path(base)/'fonts/NotoSansCJKsc-Regular.otf'
    if font.exists():
        font_manager.fontManager.addfont(str(font))
        if sys.platform.startswith('linux'):
            library=ctypes.util.find_library('fontconfig')
            if library:
                fc=ctypes.CDLL(library)
                fc.FcConfigAppFontAddFile.argtypes=[ctypes.c_void_p,ctypes.c_char_p]
                fc.FcConfigAppFontAddFile.restype=ctypes.c_int
                if not fc.FcConfigAppFontAddFile(None,str(font).encode()):
                    raise RuntimeError('Unable to register the bundled CJK font.')
                fc.FcConfigBuildFonts.argtypes=[ctypes.c_void_p]
                fc.FcConfigBuildFonts(None)
    choices=['Noto Sans CJK SC','Microsoft YaHei','PingFang SC','Heiti SC','DejaVu Sans']
    rcParams.update({'svg.fonttype':'none','pdf.fonttype':42,'axes.spines.top':False,
                     'axes.spines.right':False,'font.sans-serif':choices})
    return choices
