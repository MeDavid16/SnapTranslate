# SnapTranslate
Translate a screen shot portion of your screen.

**Version 2.3**

Box any text on screen and read it in your language. English, Chinese
(Simplified/Traditional), Spanish, Korean, Japanese.

**Download:** get `SnapTranslate.exe` from the [Releases](../../releases) page.

**Use:** run `SnapTranslate.exe` (one file, nothing to install). Pick From/To
(or **Auto-detect**), press **Ctrl+Alt+T** anywhere, drag a box. Click the
translation or press Esc to close it.

- **Auto-detect** finds the language for you; a screen that mixes languages is
  translated piece by piece, and text already in your language is left alone
- **View ▾** on the toolbar: replace the text in place, side by side, stacked
  (above/below), original only, or a plain text card
- Forms, tables, menus and diagrams keep their layout: each label, cell and
  button is translated where it is
- **Settings > Appearance**: three window styles (Aurora, Glass, Neon), light,
  dark or **Match Windows**, and accent colors including your Windows accent
  color (follows Windows changes automatically)
- **Style**: Literal, Natural, Conversational, Professional or Localized. Styles
  use the optional **Claude AI** engine (Settings > Translation engine, your own
  Anthropic API key, stored encrypted), which reads the whole capture as context
  and keeps names, terms, idioms and jokes right. Google Translate is the free
  default.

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

Text is read locally (Tesseract OCR, at low priority so games keep their frame
rate); translation uses Google Translate (or Claude AI if you turn it on) and
needs internet. Settings and the error log live in `%APPDATA%\SnapTranslate`.

**Build:** double-click `BUILD.bat` -> `SnapTranslate.exe`.
**QA:** double-click `SELFTEST.bat` -> `selftest_report\report.txt`.
**Microsoft Store:** see `store/STORE-GUIDE.md`; `store/build_msix.py` builds the package.

Privacy policy: [PRIVACY.md](PRIVACY.md)

## Project layout

| File | Purpose |
|---|---|
| `snaptranslate.py` | App: window, menus, hotkeys, selector, overlay, magnifier, card, history |
| `core.py` | Engine: OCR (Tesseract), language detection, translation (Google + MyMemory backup, optional Claude AI), layout and rendering |
| `ui3d.py`, `icon_art.py`, `theme.py` | Rendered 3D interface artwork, the app icon, colour themes |
| `storeshots.py`, `STORESHOTS.bat` | Makes the Microsoft Store screenshots with the real app |
| `i18n.py` | Interface text in English, 简体中文, 繁體中文, Español, 한국어, 日本語 |
| `selftest.py`, `scenes.py` | Automated QA (`SnapTranslate.exe --selftest <folder>`) |
| `build.ps1`, `BUILD.bat`, `SnapTranslate.spec`, `pack_engine.py`, `make_icon.py`, `version_info.txt` | One-file Windows build |
| `engine_slim/` | Debug-stripped Tesseract binaries (see THIRD_PARTY_NOTICES.md) |

Made by David Wu, M.D.
