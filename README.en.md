# Camera Watermark Studio

A desktop camera watermark tool built with `PyQt6 + Pillow`. It supports EXIF extraction, field selection, PNG signature import, style presets, automatic color matching, batch export, and multiple border styles.

- 中文说明: [README.md](./README.md)

## Features
- Read EXIF metadata and choose which fields to include in the watermark
- Support custom text, text signatures, and transparent `PNG` signatures
- Provide multiple border styles: `Simple / Polaroid / Film / Blur Fill`
- Support light and dark themes
- Support drag-and-drop image import and direct watermark dragging in preview
- Support automatic background color matching based on traditional Chinese colors with `Top 3` candidates
- Support batch export and advanced export options

## Project Structure
- `python_app/`
  - Main desktop application
- `python_app/main.py`
  - Application entry point
- `python_app/gui.py`
  - PyQt6 user interface
- `python_app/processor.py`
  - Image rendering and border layout logic
- `python_app/utils.py`
  - EXIF, fonts, color matching, and utility helpers
- `python_app/fonts/`
  - Built-in font resources

## Run Locally

```powershell
cd t:\tryingsthfun\camerawatermark\watermark\python_app
python -m pip install -r requirements.txt
python main.py
```

## Build a Runnable App

```powershell
cd t:\tryingsthfun\camerawatermark\watermark\python_app
python build_release.py
```

After the build completes, the following files are generated:
- `release/CameraWatermarkStudio-win64.zip`
  - Windows portable app package
- `release/CameraWatermarkStudio-source.zip`
  - Source code archive

## GitHub Download Options

### Download Source Code
- Option 1: Click `Code -> Download ZIP` on the repository page
- Option 2: Use GitHub-generated `Source code (zip)` from the Release page

### Download the App Package
- Go to the GitHub `Releases` page
- Download `CameraWatermarkStudio-win64.zip`

## GitHub Release Workflow

For detailed steps, see:
- [RELEASE_GUIDE.md](./RELEASE_GUIDE.md)

Minimal commands:

```powershell
cd t:\tryingsthfun\camerawatermark\watermark
git init -b main
git add .
git commit -m "feat: prepare desktop release package"
git remote add origin <your GitHub repository URL>
git push -u origin main
```

Then create a GitHub Release and upload:
- `release/CameraWatermarkStudio-win64.zip`

## Dependencies
- `PyQt6`
- `Pillow`
- `PyInstaller`
