# Voice Notes App -- Windows Setup Guide (Whisper + FFmpeg)

This guide explains how to set up everything required to run the local
Whisper-based Voice Notes application on Windows.

------------------------------------------------------------------------

## 1. Install Python

1.  Download Python from: https://www.python.org/downloads/windows/
2.  Install Python 3.10+ (3.11--3.13 are fine).
3.  During installation:
    -   ✅ Check **"Add Python to PATH"**
4.  Verify installation:

``` powershell
python --version
```

------------------------------------------------------------------------

## 2. Create and Activate a Virtual Environment (Recommended)

Inside your project folder:

``` powershell
python -m venv venv
venv\Scripts\activate
```

Upgrade pip:

``` powersshell
python -m pip install --upgrade pip
```

------------------------------------------------------------------------

## 3. Install Required Python Packages

Install the dependencies:

``` powershell
pip install openai-whisper sounddevice soundfile numpy torch
```

If `torch` fails, install manually from:

https://pytorch.org/get-started/locally/

For CPU-only systems, use the default pip install version.

------------------------------------------------------------------------

## 4. Install FFmpeg (Required by Whisper)

Whisper requires `ffmpeg` and `ffprobe`.

### Step 1 -- Download FFmpeg

Go to:

https://www.gyan.dev/ffmpeg/builds/

Download:

**ffmpeg-release-essentials.zip**

------------------------------------------------------------------------

### Step 2 -- Extract

Extract the zip to:

    C:\ffmpeg

You should see:

    C:\ffmpeg\bin\ffmpeg.exe
    C:\ffmpeg\bin\ffprobe.exe

------------------------------------------------------------------------

### Step 3 -- Add FFmpeg to PATH

1.  Press `Win + R`
2.  Type: `sysdm.cpl`
3.  Go to **Advanced → Environment Variables**
4.  Under both:
    -   **User variables → Path**
    -   **System variables → Path**
5.  Click **Edit → New**
6.  Add:

```{=html}
<!-- -->
```
    C:\ffmpeg\bin

7.  Click OK on everything.
8.  Close and reopen all terminals and IDEs.

------------------------------------------------------------------------

### Step 4 -- Verify FFmpeg

``` powershell
ffmpeg -version
ffprobe -version
```

Both must print version information.

Also verify from Python:

``` powershell
python -c "import shutil; print(shutil.which('ffmpeg')); print(shutil.which('ffprobe'))"
```

Both must print full paths.

------------------------------------------------------------------------

## 5. Optional (Reliable Windows Fix)

If PATH issues persist, prepend FFmpeg inside your Python app before
importing Whisper:

``` python
import os
FFMPEG_BIN = r"C:\ffmpeg\bin"
os.environ["PATH"] = FFMPEG_BIN + os.pathsep + os.environ.get("PATH", "")
```

Place this at the very top of your main script.

------------------------------------------------------------------------

## 6. Run the Application

``` powershell
python voicenotes_app.py
```

On first run, Whisper will download the selected model (e.g., base).

------------------------------------------------------------------------

## Notes

-   CPU-only systems will show:
    `FP16 is not supported on CPU; using FP32 instead` → This is normal.
-   GPU acceleration requires CUDA + compatible PyTorch.
-   Models available: `tiny`, `base`, `small`, `medium`, `large`.

------------------------------------------------------------------------

You now have a fully local transcription setup with no API key required.
