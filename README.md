# ScreenLens

Real-time screen translation overlay for Windows using local AI — no API keys, no internet required after setup.

Select any region on your screen, and ScreenLens continuously monitors it, translates the text, and displays the result in a transparent overlay window.

![Platform](https://img.shields.io/badge/platform-Windows%2011-blue)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![GPU](https://img.shields.io/badge/GPU-NVIDIA%20CUDA-green)
![License](https://img.shields.io/badge/license-MIT-green)

---

## Features

- **Real-time OCR** via Windows Runtime OCR (no external library needed)
- **Local AI translation** via `google/translategemma-4b-it` — runs entirely on your GPU
- **Auto language detection** — Japanese, Korean, Chinese, English
- **Transparent overlay** — stays on top, draggable, resizable, collapsible
- **LRU translation cache** — instant results for repeated text
- **System tray** integration

---

## Requirements

| Component | Requirement |
|-----------|------------|
| OS | Windows 10/11 (64-bit) |
| Python | 3.10 or higher |
| GPU | NVIDIA GPU with CUDA support |
| VRAM | ~8 GB (for translategemma-4b-it in bf16) |
| CUDA | 12.8+ recommended (for Blackwell / RTX 50xx) |

> **RTX 30/40 series users**: See the note in `install.bat` for the CUDA 12.1 PyTorch install command.

---

## Installation

1. Clone the repository:
   ```
   git clone https://github.com/JMLee40/ScreenLensTranslator.git
   cd ScreenLensTranslator
   ```

2. Run the installer:
   ```
   install.bat
   ```
   This will:
   - Create a Python virtual environment
   - Install PyTorch (CUDA 12.8 nightly)
   - Install all required packages
   - Optionally create a desktop shortcut

3. On first launch, the AI model (~8 GB) is downloaded automatically from Hugging Face.

---

## Usage

**Launch:** Double-click the desktop shortcut, or run `run.bat`

| Step | Action |
|------|--------|
| 1 | App loads — a loading splash appears while the AI model initializes (30–60 sec) |
| 2 | The translation overlay appears on screen |
| 3 | Click **[영역]** in the overlay title bar to select a screen region |
| 4 | Drag to select the area containing text you want to translate |
| 5 | ScreenLens monitors the region and translates automatically |

### Overlay Controls

| Button | Action |
|--------|--------|
| `▼ / ▶` | Collapse / expand the overlay |
| `영역` | Select a new screen region |
| `중지` | Stop monitoring |
| `A- / A+` | Decrease / increase font size |
| `⚙` | Open settings |
| `✕` | Quit the application |

---

## Project Structure

```
ScreenLensTranslator/
├── main.py                  # Entry point
├── translate.py             # TranslateGemma-4B translation engine
├── translate_nllb.py        # Alternative: NLLB-200 engine
├── config.py                # App settings (dataclass + JSON I/O)
├── config.json              # Default user settings
├── requirements.txt         # pip dependencies (excluding PyTorch)
├── install.bat              # Full installation script
├── run.bat                  # Launch without console window
├── make_shortcut.bat        # Create desktop/start menu shortcuts
├── refresh_icon.bat         # Clear Windows icon cache
├── setup_shortcut.ps1       # PowerShell shortcut installer
├── assets/
│   ├── make_icon.py         # Icon generator (PIL)
│   ├── icon.ico             # App icon
│   └── icon.png             # App icon (PNG)
├── core/
│   ├── cache.py             # LRU translation cache
│   ├── pipeline.py          # OCR → cache → translate → UI loop
│   └── translation_worker.py # Background translation thread
├── ocr/
│   └── windows_ocr.py       # Windows Runtime OCR wrapper
├── capture/
│   └── screen_capture.py    # Screen capture via mss
└── ui/
    ├── overlay_window.py    # Transparent translation overlay
    ├── region_selector.py   # Fullscreen drag-to-select UI
    ├── region_indicator.py  # Green border around monitored area
    ├── control_panel.py     # Settings panel
    └── tray_icon.py         # System tray icon (pystray)
```

---

## Alternative Translation Engine

`translate_nllb.py` provides a faster alternative using `facebook/nllb-200-distilled-1.3B`:
- ~1–5 seconds per translation (vs. 5–10 sec for TranslateGemma-4B)
- ~2.5 GB VRAM
- Supports 200 languages

To use it, rename `translate.py` → `translate_gemma.py` and `translate_nllb.py` → `translate.py`.

---

## License

MIT License — see [LICENSE](LICENSE) for details.
