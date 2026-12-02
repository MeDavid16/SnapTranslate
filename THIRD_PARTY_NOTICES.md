# Third-party software

SnapTranslate bundles or uses the following open-source components:

| Component | Use | License |
|---|---|---|
| [Tesseract OCR](https://github.com/tesseract-ocr/tesseract) 5.4 (UB Mannheim Windows build) | Reads text from the screen. `engine_slim/` holds copies of `tesseract.exe` and `libtesseract-5.dll` with debug symbols stripped (no code changes). | Apache 2.0 |
| [tessdata_fast](https://github.com/tesseract-ocr/tessdata_fast) language models | eng, spa, chi_sim, chi_tra, kor, jpn | Apache 2.0 |
| Leptonica and other Tesseract runtime DLLs | Image I/O for Tesseract | BSD-style / respective licenses |
| [Python](https://www.python.org/) | Runtime | PSF License |
| [Pillow](https://python-pillow.org/) | Image processing and text rendering | MIT-CMU (HPND) |
| [mss](https://github.com/BoboTiG/python-mss) | Screen capture | MIT |
| [pynput](https://github.com/moses-palmer/pynput) | Esc key listener / non-Windows hotkeys | LGPL-3.0 |
| [PyInstaller](https://pyinstaller.org/) | Builds the single-file .exe | GPL-2.0 with bootloader exception |

Translations are provided by Google Translate and, as a backup, MyMemory.
