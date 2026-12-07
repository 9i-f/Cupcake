# Third-party notices

Cupcake's own code, pixel art and installer artwork are under the [GNU General Public License v2.0 or later](LICENSE).

The installer and `Cupcake.exe` also contain the following components, each under its own license.

| Component | What it does in Cupcake | License |
|---|---|---|
| [Python](https://www.python.org) | The language runtime, bundled by PyInstaller | [Python Software Foundation License](https://docs.python.org/3/license.html) |
| [Tcl/Tk](https://www.tcl-lang.org) | Draws Cupcake's windows and menu (through tkinter) | [Tcl/Tk license (BSD-style)](https://www.tcl-lang.org/software/tcltk/license.html) |
| [PyInstaller](https://pyinstaller.org) bootloader | Starts Cupcake from `Cupcake.exe` | [GPL-2.0 with a bootloader exception](https://github.com/pyinstaller/pyinstaller/blob/develop/COPYING.txt) |
| [Inno Setup](https://jrsoftware.org/isinfo.php) | Builds `Cupcake-setup.exe` | [Inno Setup license](https://jrsoftware.org/files/is/license.txt) |

Python's bundled libraries (such as OpenSSL, libffi, zlib and others in its standard distribution) are covered by the licenses listed in [Python's license page](https://docs.python.org/3/license.html#licenses-and-acknowledgements-for-incorporated-software).

Cupcake uses no images, sounds or fonts from other projects: she, her effects and her icons are drawn in code in `cupcake/art/pets.py` and `cupcake/art/sprites.py`.
