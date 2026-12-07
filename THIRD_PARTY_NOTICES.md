# Third-party notices

League Watcher itself is under the MIT license (see `LICENSE`). This file lists what comes from others.

## In this repository

### Tabler Icons

The outline icons in `ui/index.html` and `ui/phone/index.html` (the `<symbol>` elements, except the app's own
claw mark) are taken from Tabler Icons, https://github.com/tabler/tabler-icons, partly with shortened paths.

```
MIT License

Copyright (c) 2020-2026 Paweł Kuna

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

### Sounds

`ui/phone/match.mp3` and `ui/phone/turn.mp3` were generated with ElevenLabs (https://elevenlabs.io). They are
not covered by the MIT license. They are part of League Watcher and may be passed on together with it. Under
ElevenLabs' terms they must not be offered, sold or licensed on their own, as separate audio files or as part
of a collection of sounds.

## Not in this repository, but in the installer

The installer is built with PyInstaller and bundles Python and these packages from PyPI. The exact versions
are in `constraints.txt`. The installer puts their license texts into the folder `licenses` next to the app
(`tools/collect_licenses.py` collects them during the build).

| Package | License | Project |
|---|---|---|
| Python 3.12 | PSF-2.0 | https://www.python.org |
| pywebview | BSD-3-Clause | https://pywebview.flowrl.com |
| pythonnet | MIT | https://pythonnet.github.io |
| clr_loader | MIT | https://github.com/pythonnet/clr-loader |
| bottle | MIT | https://bottlepy.org |
| proxy_tools | MIT | https://github.com/jtushman/proxy_tools |
| cffi | MIT-0 | https://github.com/python-cffi/cffi |
| pycparser | BSD-3-Clause | https://github.com/eliben/pycparser |
| typing_extensions | PSF-2.0 | https://github.com/python/typing_extensions |
| segno | BSD-3-Clause | https://github.com/heuer/segno |
| PyInstaller bootloader | GPL-2.0-or-later with the bootloader exception | https://pyinstaller.org |

pywebview includes the Microsoft Edge WebView2 SDK libraries (`WebView2Loader.dll`,
`Microsoft.Web.WebView2.Core.dll`, `Microsoft.Web.WebView2.WinForms.dll`), which are under Microsoft's
WebView2 SDK license. Its text and notices are in `build/licenses/`, taken from the NuGet package
`Microsoft.Web.WebView2` 1.0.3856.49.

## Used only for building

| Tool | License | Project |
|---|---|---|
| Pillow (icon and installer artwork) | MIT-CMU | https://python-pillow.org |
| PyInstaller | GPL-2.0-or-later with the bootloader exception | https://pyinstaller.org |
| Inno Setup | Inno Setup License | https://jrsoftware.org/isinfo.php |

## Riot Games

Champion, spell and rune names and pictures are loaded at run time from Riot's Data Dragon server. They are
not part of this repository and are not covered by the MIT license. Riot Games, League of Legends and all
associated properties are trademarks or registered trademarks of Riot Games, Inc.
