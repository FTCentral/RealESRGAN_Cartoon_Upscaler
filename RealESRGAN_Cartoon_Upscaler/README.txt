REAL-ESRGAN CARTOON VIDEO UPSCALER - WINDOWS
============================================

WHAT THIS APP DOES
- Local 2x or 4x upscaling for animated/cartoon video, with a dark-mode interface.
- Queue multiple videos at once: add them with Add Videos… (multi-select) or drag & drop files/folders onto the window.
- Uses the official Real-ESRGAN NCNN-Vulkan portable engine with the realesr-animevideov3 x2 and x4 models.
- Uses your GPU through Vulkan. No CUDA Toolkit, PyTorch, or system-wide Python packages are required.
- Extracts video frames, upscales them on the GPU, then rebuilds an MP4 with H.264 or H.265 video and AAC audio.
- Temporary PNG frames are stored in an "Upscaled" temp folder inside the output location and deleted after each video.

FOLDER LAYOUT
- INSTALL.bat is the only file in the main folder.
- RealESRGAN_Cartoon_Upscaler\ (created by the installer) holds everything else:
  - CartoonUpscaler.py : the application
  - RUN.bat : launch the app without reinstalling
  - DIAGNOSTICS.bat : prints Python, FFmpeg, NVIDIA, engine and model diagnostics
  - README.txt : this file
  - engine\ : realesrgan-ncnn-vulkan.exe, DLLs and models\ (AnimeVideo-v3 x2 and x4)
  - _vendor\ : optional tkinterdnd2 library for drag & drop (installed locally by the installer)
  - upscaler.log : processing and error log
  - install.log : installer and GUI launch log
- If the app files are sitting loose next to INSTALL.bat, the installer copies them into the subfolder and removes the loose copies after a successful install.

YOUR EXISTING SOFTWARE
- Python 3 with Tkinter and the Python Launcher (py.exe). The installer adds tkinterdnd2 to the app's _vendor folder via pip (internet needed once).
- FFmpeg and FFprobe available on PATH.
- A current graphics driver with Vulkan support.

INSTALL
1. Extract this folder to a location with enough free disk space, for example D:\AI\RealESRGAN_Cartoon_Upscaler.
2. Double-click INSTALL.bat. The window stays open after setup or app exit.
3. The installer checks Python/Tkinter/FFmpeg/FFprobe, downloads the official portable engine, verifies the AnimeVideo-v3 x2 and x4 model files, and installs optional drag-and-drop support into _vendor.
4. If drag-and-drop support cannot be downloaded (for example no internet), setup still succeeds and the app works with the Add Videos… button.
5. The GUI opens automatically. If anything fails, send install.log from the RealESRGAN_Cartoon_Upscaler subfolder.
6. Later, launch the app with RUN.bat inside the RealESRGAN_Cartoon_Upscaler folder (or run INSTALL.bat again to verify everything).

RUN
1. Add videos: click Add Videos… (select one or many) or drag & drop video files/folders onto the window.
   Supported: mp4, mkv, mov, avi, webm, m4v, mpg, mpeg, wmv, flv, ts, mts, m2ts, 3gp, ogv.
2. Choose 2x or 4x output scale (applies to pending items in the queue).
3. Adjust settings if needed (see below).
4. Choose where output files go: beside each source video (default, inside an "Upscaled" subfolder) or in one custom folder.
5. Click Start Queue. Each pending, failed or cancelled video is processed in order; completed videos are skipped.
6. Use Stop to cancel the current video; the remaining videos stay pending so you can restart later.
7. Output names: <video>_2x_upscaled.mp4 or <video>_4x_upscaled.mp4. Existing files are never overwritten; " (1)", " (2)" etc. are appended.
8. Remove Selected (or Delete key) removes chosen queue rows, Clear Completed removes finished/failed/cancelled rows.

SETTINGS
- Output scale: 2x or 4x (multiplies both width and height).
- Tile size: 256 is a good start for an 8 GB GPU. If Vulkan reports allocation errors or the engine crashes, retry with 128. 0 means no tiling and uses much more VRAM.
- GPU: Auto, or pick a specific GPU (NVIDIA GPUs are detected automatically; GPU 0/1/2 are listed for other Vulkan adapters). Passed to the engine as -g.
- Quality (CRF 0–51): lower is better quality and bigger files. Default 16. 0 is near-lossless, 23 is visibly compressed.
- Preset: x264/x265 encoding speed vs compression. Default medium.
- Video codec: H.264 (libx264) for maximum compatibility, or H.265 / HEVC (libx265) if your FFmpeg build includes it (smaller files, hvc1 tag for Apple/QuickTime compatibility).
- Audio: AAC 128 / 192 / 256 / 320 kbps, or No audio to drop the audio track.
- Variable frame rate: if the source is VFR, Average fps (default) encodes at the stream's average frame rate to keep the original duration; Max fps uses the maximum frame rate (may drift). VFR sources are noted in upscaler.log.

PROGRESS AND STATUS
- Each queue row shows status, per-video progress and elapsed time.
- The top progress bar is overall queue progress; the status line shows current video, elapsed time and estimated time remaining.
- Progress phases per video: frame extraction (0–8%), GPU upscaling (8–90%), final MP4 encoding (90–100%, read from FFmpeg's live progress output).
- Before upscaling, the app estimates temporary disk space from the extracted frames; if less space is free you are asked before continuing.

TROUBLESHOOTING
- Python/Tkinter fails: repair Python and include Tcl/Tk support. The app itself installs no system-wide Python packages.
- Drag & drop unavailable: the label in the app shows this if tkinterdnd2 could not be installed into _vendor (for example no internet during install). Run INSTALL.bat again with internet access, or just use Add Videos….
- Engine fails or models missing: run INSTALL.bat again to re-download/re-verify the portable package.
- Vulkan allocation fails: lower tile size to 128, close GPU-heavy applications, or pick the correct GPU if you have more than one.
- Output encoding fails: inspect upscaler.log. The app uses H.264/H.265 video and AAC audio.
- "Encoder unavailable": your FFmpeg build lacks libx265; choose H.264.

IMPORTANT
- 4x multiplies both dimensions by four: 1280x720 becomes 5120x2880 (5K), not 4K. 2x makes 1280x720 become 2560x1440.
- Temporary extracted and upscaled PNG frames may use many GB. They are stored in a temporary folder inside the output folder and deleted after each video (also on cancel/failure).
- Variable-frame-rate input is encoded as constant frame rate using the chosen fps mode. This can slightly alter timing for VFR sources.
- AnimeVideo-v3 is made for animation, but it does not guarantee perfect temporal consistency. Inspect fast movement and fine outlines for flicker or artifacts.
- This is the NCNN-Vulkan build. It uses Vulkan rather than CUDA; NVIDIA's normal Windows graphics driver supplies Vulkan support.

OFFICIAL REFERENCES
Real-ESRGAN: https://github.com/xinntao/Real-ESRGAN
Anime video model instructions: https://github.com/xinntao/Real-ESRGAN/blob/master/docs/anime_video_model.md
Windows portable release: https://github.com/xinntao/Real-ESRGAN/releases/tag/v0.2.5.0
FFmpeg: https://ffmpeg.org/
tkinterdnd2: https://pypi.org/project/tkinterdnd2/
