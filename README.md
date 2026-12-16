# Real-ESRGAN Cartoon Video Upscaler

A local, dark-mode Windows desktop app for upscaling animated and cartoon videos **2x or 4x** with Real-ESRGAN's portable NCNN-Vulkan engine (AnimeVideo-v3 model). Queue as many videos as you like, drag and drop files or folders, and let your GPU do the work — no CUDA, PyTorch, ComfyUI, or system-wide Python packages required.

> Everything runs on your own PC. Videos are never uploaded anywhere.

---

## Table of contents

- [Features](#features)
- [Requirements](#requirements)
- [Installation](#installation)
- [Quick start](#quick-start)
- [Queue controls](#queue-controls)
- [Upscaling settings](#upscaling-settings)
- [Output files](#output-files)
- [How it works](#how-it-works)
- [Progress, disk space and cancellation](#progress-disk-space-and-cancellation)
- [Project structure](#project-structure)
- [Troubleshooting](#troubleshooting)
- [Tips for best results](#tips-for-best-results)
- [Contributing and development](#contributing-and-development)
- [Credits and third-party components](#credits-and-third-party-components)

---

## Features

- **Dark-mode interface** — custom dark theme for the whole app, including the window title bar.
- **2x or 4x upscaling** — switch scale with one click; both AnimeVideo-v3 model sets are verified by the installer.
- **Video queue** — add many videos at once, with per-video status, progress and elapsed time.
- **Drag & drop** — drop multiple video files (or folders of videos) straight onto the window.
- **Detailed output control** — CRF quality, x264/x265 preset, H.264 or H.265 video, AAC bitrate or mute.
- **GPU selection** — Auto, or a specific GPU (NVIDIA GPUs are detected automatically).
- **Accurate progress** — live extraction/encoding progress from FFmpeg and incremental frame counting during upscaling, plus overall queue progress, elapsed time and ETA.
- **Safe output handling** — never overwrites existing files; outputs get ` (1)`, ` (2)`, etc.
- **Disk-space awareness** — estimates temporary frame space from the real extracted frames and asks before continuing if space is low.
- **Flexible output location** — beside each source video in an `Upscaled` subfolder, or one custom folder for the whole queue.
- **VFR-aware** — detects variable-frame-rate sources and lets you encode at average or max frame rate.
- **Clean cancellation** — Stop cancels the current video, cleans up temporary frames, and leaves the rest of the queue pending.
- **Self-contained install** — `INSTALL.bat` is the only file in the main folder; everything else lives in a single subfolder and downloaded files stay out of Git.

---

## Requirements

| Requirement | Details |
|---|---|
| **Windows** | Windows 10 or 11 (64-bit) |
| **Python 3** | With Tkinter and the Python Launcher (`py.exe`) available on `PATH` |
| **FFmpeg + FFprobe** | Both must be available on `PATH` |
| **Graphics driver** | Vulkan-capable GPU from NVIDIA, AMD or Intel, with a current driver |
| **Internet** | Needed once during installation (engine, models and drag-and-drop library download) |
| **Disk space** | Several GB free where you process videos (temporary PNG frames) |

> The installer downloads `tkinterdnd2` into the app's local `_vendor` folder via `pip`. It does not modify your system Python installation. Without internet, setup still succeeds and drag & drop is replaced by the **Add Videos…** button.

---

## Installation

1. Download or clone this repository and place the folder somewhere with plenty of free disk space, for example `D:\AI\RealESRGAN_Cartoon_Upscaler`.
2. Double-click **`INSTALL.bat`** in the main folder.
3. The installer will:
   - create the `RealESRGAN_Cartoon_Upscaler` application folder if needed (and move loose app files into it),
   - check Python, Tkinter, FFmpeg and FFprobe,
   - download the official portable Real-ESRGAN NCNN-Vulkan package,
   - verify both the **x2** and **x4** AnimeVideo-v3 model files,
   - install optional drag-and-drop support into `_vendor`,
   - test-launch the engine and open the GUI.
4. If anything fails, the window stays open and shows `install.log` from the application folder.

After installation, the main folder contains only:

```
RealESRGAN_Cartoon_Upscaler\
├── INSTALL.bat
└── RealESRGAN_Cartoon_Upscaler\
```

To launch the app later, use **`RUN.bat`** inside the `RealESRGAN_Cartoon_Upscaler` folder — or run `INSTALL.bat` again to verify everything and launch.

### Updating

- **App updates:** `git pull` (or download the new release) and run `RUN.bat`. Your downloaded engine, models, logs and outputs are left untouched.
- **Engine/model refresh:** delete the `RealESRGAN_Cartoon_Upscaler\engine` folder and run `INSTALL.bat` again.

---

## Quick start

1. **Add videos** — click **Add Videos…** (multi-select supported) or drag & drop files/folders onto the window.
2. **Pick a scale** — **2x** or **4x**.
3. **Adjust settings** if needed (defaults are sensible for most cartoon/anime sources).
4. **Choose an output folder** — beside each source video (default) or a custom folder.
5. Click **Start Queue**.

Each pending, failed or cancelled video is processed in order. Completed videos are skipped if you press Start again.

**Supported input extensions:** `mp4`, `mkv`, `mov`, `avi`, `webm`, `m4v`, `mpg`, `mpeg`, `wmv`, `flv`, `ts`, `mts`, `m2ts`, `3gp`, `ogv`. (Actual decoding depends on your FFmpeg build.)

---

## Queue controls

| Control | What it does |
|---|---|
| **Add Videos…** | Opens a multi-select file dialog to add videos to the queue. |
| **Drag & drop** | Drop video files or folders anywhere on the window. Folders add their top-level video files. Duplicate or non-video items are skipped. |
| **Remove Selected** / `Delete` | Removes selected rows that are not currently running. |
| **Clear Completed** | Removes Done, Failed and Cancelled rows. |
| **Start Queue** | Processes all pending items; Failed and Cancelled items are retried, Done items are skipped. |
| **Stop** | Cancels the current video and leaves the remaining queue pending so you can start again later. |
| **Open output folder** | Opens the most recent output location (or the custom folder / first queued video's `Upscaled` folder). |
| **Open log** | Opens `upscaler.log` in your default text editor. |

The queue table shows **Video file**, **Scale**, **Status**, **Progress** and **Time**, with colour-coded rows: blue = running, green = done, red = failed, grey = cancelled.

---

## Upscaling settings

| Setting | Default | Notes |
|---|---|---|
| **Output scale** | `4x` | `2x` or `4x`. Multiplies both width and height. Applies to all pending queue items. |
| **Tile size** | `256` | Lower uses less VRAM, higher is usually faster. `0` means no tiling and needs much more VRAM. With 8 GB VRAM start at `256`; retry with `128` if Vulkan reports allocation errors. |
| **GPU** | `Auto` | NVIDIA GPUs are detected via `nvidia-smi`; `GPU 0/1/2` are available as manual choices for other Vulkan adapters. Passed to the engine as `-g`. |
| **Quality (CRF 0–51)** | `16` | Lower = better quality and larger files. `0` is near-lossless, `23` is noticeably compressed. |
| **Preset** | `medium` | x264/x265 speed vs. compression: `ultrafast` … `veryslow`. |
| **Video codec** | `H.264 (libx264)` | Maximum compatibility. `H.265 / HEVC (libx265)` gives smaller files and is tagged `hvc1` for Apple/QuickTime compatibility — requires `libx265` in your FFmpeg build. |
| **Audio** | `AAC 192 kbps` | Choices: AAC 128 / 192 / 256 / 320 kbps, or **No audio** to drop the audio track. |
| **Variable frame rate** | `Average fps` | Used only for VFR sources. **Average fps** keeps the original duration; **Max fps** uses the maximum frame rate and may drift. |
| **Output folder** | Beside source | **Beside each source video** saves inside an `Upscaled` subfolder next to each input. **Custom folder** sends every output to one folder. |

The output scale is captured for every pending queue item when you toggle the radio buttons; the remaining settings are applied to the whole queue when you click **Start Queue**. All controls are locked while the queue is running.

---

## Output files

- **Naming:** `<source name>_2x_upscaled.mp4` or `<source name>_4x_upscaled.mp4`.
- **No overwrites:** if that file already exists, ` (1)`, ` (2)`, … is appended to the name.
- **Video:** MP4 with H.264 or H.265, `yuv420p` pixel format, `+faststart` for web playback.
- **Audio:** original audio is mapped if present and converted to AAC at the selected bitrate (or removed with **No audio**).
- **Metadata:** source container metadata is carried over.
- **Resolution examples:**
  - 2x: 1280×720 → 2560×1440
  - 4x: 1280×720 → 5120×2880 (not 4K — every dimension is multiplied by four)
- Partial encodes are written as `.part.mp4` and only renamed on success; cancelled or failed encodes are removed.

---

## How it works

1. **Probe** — `ffprobe` reads frame rate(s), resolution and duration. VFR is detected by comparing average and maximum frame rates.
2. **Extract frames** — FFmpeg extracts every video frame as lossless PNG (`frame%08d.png`) into a temporary folder inside the output location.
3. **Upscale on GPU** — `realesrgan-ncnn-vulkan.exe` upscales all frames with `realesr-animevideov3`:
   - 2x → `realesr-animevideov3-x2`
   - 4x → `realesr-animevideov3-x4`
4. **Encode** — FFmpeg rebuilds the MP4 from the upscaled frames at the chosen frame rate, using the selected codec, quality, preset and audio settings.
5. **Clean up** — temporary PNG frames are deleted after each video, whether it succeeds, fails or is cancelled.

The app is a single Tkinter GUI (`CartoonUpscaler.py`) that runs its queue worker in a background thread, streams progress over a thread-safe queue, and logs every command and error with timestamps to `upscaler.log`.

---

## Progress, disk space and cancellation

- **Per-video phases:**
  - Frame extraction: 0–8%
  - GPU upscaling: 8–90%
  - Final MP4 encoding: 90–100% (read from FFmpeg's live `-progress` output)
- **Overall progress bar** is the average progress across all queue items (Done = 100%).
- **Status line** shows the current video, position in queue, elapsed time and estimated remaining time.
- **Disk space check:** after extracting frames, the app measures their actual size and estimates temporary space as `input frames × (scale² + 1)`. If free space looks too low, you get a prompt asking whether to continue.
- **Temp frames** are stored in a `realesrgan_frames_*` folder inside the output folder and removed afterwards.
- **Stop** terminates the running FFmpeg/Real-ESRGAN process, marks the current video **Cancelled**, cleans up its frames and keeps the rest of the queue **Pending**.
- **Closing the window** during processing asks for confirmation, then stops the active process and exits.

---

## Project structure

```
RealESRGAN_Cartoon_Upscaler\
├── .gitignore                        # keeps engine, models, logs and outputs out of Git
├── README.md                         # this file
├── INSTALL.bat                       # installer + launcher (only file in the outer folder)
└── RealESRGAN_Cartoon_Upscaler\
    ├── CartoonUpscaler.py            # the application (GUI + worker)
    ├── setup.ps1                     # downloads/verifies engine + models, installs tkinterdnd2
    ├── RUN.bat                       # launch the app without reinstalling
    ├── DIAGNOSTICS.bat               # prints Python, FFmpeg, NVIDIA, engine and model diagnostics
    ├── README.txt                    # plain-text readme for offline use
    ├── engine\                       # created by INSTALL.bat (not in Git)
    │   ├── realesrgan-ncnn-vulkan.exe + DLLs
    │   └── models\
    │       ├── realesr-animevideov3-x2.param / .bin
    │       └── realesr-animevideov3-x4.param / .bin
    ├── _vendor\                      # optional tkinterdnd2 install for drag & drop (not in Git)
    ├── install.log                   # installer and GUI launch log (not in Git)
    └── upscaler.log                  # processing and error log (not in Git)
```

**Tracked by Git:** `.gitignore`, `README.md`, `INSTALL.bat`, `CartoonUpscaler.py`, `setup.ps1`, `RUN.bat`, `DIAGNOSTICS.bat`, `README.txt`.
**Downloaded/generated per machine:** `engine\`, `_vendor\`, logs, `__pycache__\`, `Upscaled\`, temp frames and `.part.mp4` files.

---

## Troubleshooting

| Problem | Fix |
|---|---|
| **`py.exe` not found / Python fails** | Install Python 3 from python.org with Tcl/Tk support, or repair your Python installation. |
| **Tkinter missing or broken** | Reinstall/repair Python and make sure the "tcl/tk and IDLE" option is enabled. |
| **FFmpeg/FFprobe not found** | Install FFmpeg and make sure both `ffmpeg.exe` and `ffprobe.exe` are on `PATH`. Restart the app after changing `PATH`. |
| **Engine or models missing** | Run `INSTALL.bat` again to re-download and verify the portable package. |
| **Drag & drop unavailable message** | `tkinterdnd2` could not be installed into `_vendor` (often no internet during setup). Re-run `INSTALL.bat` with internet, or just use **Add Videos…**. |
| **Vulkan allocation errors / engine crashes** | Lower tile size to `128`, close GPU-heavy apps, and pick the correct GPU if you have more than one. |
| **Real-ESRGAN fails with an exit code** | Open `upscaler.log` and read the recent log tail shown in the error dialog. |
| **"Encoder unavailable"** | Your FFmpeg build lacks `libx265` (or `libx264`). Choose H.264 or install a full FFmpeg build. |
| **Output encoding fails** | Inspect `upscaler.log`; make sure the output folder is writable and has free space. |
| **Not enough disk space** | Free space on the output drive, choose a different output folder, or use 2x instead of 4x. |
| **Wrong or missing audio** | Try a different AAC bitrate, or choose **No audio** if the source audio is unsupported. |
| **VFR timing slightly off** | VFR input is converted to constant frame rate. Try the other **Variable frame rate** option; small timing changes are expected for VFR sources. |
| **General diagnostics** | Run `DIAGNOSTICS.bat` inside the application folder and include its output plus `install.log` / `upscaler.log` in bug reports. |

---

## Tips for best results

- AnimeVideo-v3 is trained for animation; it works best on clean line art and flat colour. It does not guarantee perfect temporal consistency — inspect fast motion and thin outlines for flicker or artifacts.
- Keep **CRF 16** unless you need smaller files (try 18–20) or archival quality (try 10–14).
- On an 8 GB GPU, start with tile size **256**. If you see Vulkan out-of-memory errors, try **128**.
- 4x on HD sources produces very large frames and outputs (a 720p source becomes 5K). Make sure you have plenty of RAM/VRAM, disk space and time.
- For web sharing, H.264 + AAC 192 kbps is the safest compatibility choice; H.265 gives smaller files at similar quality.
- Use `Open log` when a video fails — every FFmpeg and Real-ESRGAN command and error is timestamped there.

---

## Contributing and development

1. Clone the repo and run `INSTALL.bat` once. The downloaded `engine\` and `_vendor\` folders are ignored by Git, so you can test freely.
2. Edit `RealESRGAN_Cartoon_Upscaler\CartoonUpscaler.py` (or `setup.ps1` / batch files).
3. Test locally with `RUN.bat` — logs are ignored too, so `git status` stays clean.
4. Keep test videos and output folders outside the repo (or rely on the ignored `Upscaled/` and temp-frame patterns).
5. Commit and push only source files:

```powershell
git add -A
git status          # engine\ and _vendor\ should not appear
git commit -m "Describe your change"
git push
```

If you ever need to change the engine or model package, update `setup.ps1` (URL/verification) and have users delete their `engine\` folder and re-run `INSTALL.bat`. Never commit `engine\` or `_vendor\` — they are large and machine-specific.

---

## Credits and third-party components

This project is a friendly Windows GUI wrapper around excellent open-source tools:

- [Real-ESRGAN](https://github.com/xinntao/Real-ESRGAN) by Xintao Wang — AnimeVideo-v3 model and upscaling research.
- [Real-ESRGAN NCNN-Vulkan portable build](https://github.com/xinntao/Real-ESRGAN/releases/tag/v0.2.5.0) — GPU inference engine used locally; downloaded by the installer.
- [ncnn](https://github.com/Tencent/ncnn) — high-performance neural network inference framework for mobile/desktop.
- [FFmpeg](https://ffmpeg.org/) — frame extraction and final video/audio encoding.
- [tkinterdnd2](https://pypi.org/project/tkinterdnd2/) — optional drag-and-drop support for Tkinter (MIT).

Please refer to each upstream project for its license and usage terms.
