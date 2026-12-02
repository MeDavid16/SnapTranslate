# SnapTranslate
Translate a screen shot portion of your screen.

**Version 2.2**

Box any text on screen and read it in your language. English, Chinese
(Simplified/Traditional), Spanish, Korean, Japanese.

**Download:** get `SnapTranslate.exe` from the [Releases](../../releases) page.

**Use:** run `SnapTranslate.exe` (one file, nothing to install). Pick From/To,
press **Ctrl+Alt+T** anywhere, drag a box. Click the translation or press Esc
to close it.

- Hold right-click / **Original** - see the original text
- **A− / A+** or Ctrl+mouse wheel - text size
- **🔍 Magnify** (or M) - a sharp magnifier lens over the translation; mouse wheel zooms 1.5×–4×
- **Copy** - translation to clipboard
- **Ctrl+Alt+R** - translate the same area again (games, subtitles, chats)
- Settings: hotkeys, overlay or text card, match-page or high-contrast style,
  text size, keep on top, start with Windows
- File > History - your last 40 translations
- **🌐 Language** menu - interface in English, 简体中文, 繁體中文, Español, 한국어, 日本語
- Settings > Text style > **Bold text** for extra readability

Text is read locally (Tesseract OCR); translation uses Google Translate and needs
internet. Settings and the error log live in `%APPDATA%\SnapTranslate`.

**Build:** double-click `BUILD.bat` -> `SnapTranslate.exe`.
**QA:** double-click `SELFTEST.bat` -> `selftest_report\report.txt`.
**Microsoft Store:** see `store/STORE-GUIDE.md`; `store/build_msix.py` builds the package.

Privacy policy: [PRIVACY.md](PRIVACY.md)

## Project layout

| File | Purpose |
|---|---|
| `snaptranslate.py` | App: window, menus, hotkeys, selector, overlay, magnifier, card, history |
| `core.py` | Engine: OCR (Tesseract), translation (Google + MyMemory backup), layout and rendering |
| `i18n.py` | Interface text in English, 简体中文, 繁體中文, Español, 한국어, 日本語 |
| `selftest.py`, `scenes.py` | Automated QA (`SnapTranslate.exe --selftest <folder>`) |
| `build.ps1`, `BUILD.bat`, `SnapTranslate.spec`, `pack_engine.py`, `make_icon.py`, `version_info.txt` | One-file Windows build |
| `engine_slim/` | Debug-stripped Tesseract binaries (see THIRD_PARTY_NOTICES.md) |

Made by David Wu, M.D.
