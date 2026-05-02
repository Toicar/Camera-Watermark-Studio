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

## Use Cases
- Add camera, lens, and shooting settings to exported photography work
- Keep a consistent border and signature style for social media posting
- Build more suitable layouts for both landscape and portrait photos
- Batch process a group of photos with the same visual settings

## System Requirements
- Operating system: `Windows` recommended; the packaged build is currently a Windows portable app
- Python: `Python 3.10+` recommended
- Core dependencies: `PyQt6`, `Pillow`
- Display environment: a normal desktop resolution is enough; the preview supports scaling and drag positioning

## Download Options
### Download Source Code
- Click `Code -> Download ZIP` on the repository page
- Or clone the repository directly

### Download the App Package
- Go to the repository `Releases` page
- Download `CameraWatermarkStudio-win64.zip`
- Extract it and run `CameraWatermarkStudio.exe`

## Quick Start
### Option 1: Run the packaged app
1. Download `CameraWatermarkStudio-win64.zip`
2. Extract it to a local folder
3. Double-click `CameraWatermarkStudio.exe`

### Option 2: Run from source
```powershell
cd t:\tryingsthfun\camerawatermark\watermark\python_app
python -m pip install -r requirements.txt
python main.py
```

## Recommended Workflow
1. Import one sample photo and choose a base border style first
2. Decide whether to show `EXIF`, then keep only the fields you really need
3. Add an author line or import a `PNG` signature
4. Fine-tune border color, opacity, and image-text spacing
5. Drag the watermark to the final position in preview
6. Once the result looks right, run batch export for the full set

## Tutorial
### 1. Import a photo
- Click `Open Photo`
- Or drag a `JPG / JPEG / PNG / WEBP` image into the window

### 2. Choose the visual style
- Pick a filter in the `Film Style` section
- Select a border style: `Simple / Polaroid / Film / Blur Fill`
- If automatic color matching is enabled, switch among the `Top 3` palette candidates by clicking the color swatches

### 3. Select watermark content
- Choose whether to show `EXIF`
- Select the fields you want to display, such as camera model, lens, focal length, aperture, shutter speed, and ISO
- Add author name, location, or notes in the custom text field

### 4. Add a signature
- Type a text signature
- Or import a transparent `PNG` signature
- The local signature library lets you save, switch, and remove imported signatures

### 5. Adjust the layout
- Use `Border Adjustment` to fine-tune border color, opacity, size, ratio, and image-text spacing
- Use `Watermark Layout` to adjust fonts, font sizes, alignment, portrait layout, and offsets
- You can also drag the watermark directly in the preview area

### 6. Export the result
- Click `Export Watermarked Image` to export the current photo
- Click `Batch Export` to apply the current configuration to a folder
- Use `Advanced Export` to control format, quality, maximum edge size, and EXIF preservation

## Style and Feature Notes
### Border styles
- `Simple`: clean and minimal, good for everyday sharing
- `Polaroid`: a classic instant-film feeling for casual storytelling
- `Film`: stronger negative-film aesthetics, suitable for documentary, street, and night shots
- `Blur Fill`: uses blurred colors from the original photo as background, especially useful for portrait images and cover-style output

### Automatic color matching
- Automatic color matching recommends a background color based on the image palette and the built-in traditional Chinese color set
- You can switch among the `Top 3` candidates by clicking the color swatches
- When the background is too bright, the text color automatically shifts darker to keep it readable

### Signatures and fonts
- Text signatures and `PNG` signatures can participate in the same layout
- Imported `PNG` signatures are automatically trimmed to remove empty margins and can be saved in the local signature library
- Signature font and EXIF font are configurable separately, which works better for mixed Chinese and English content

## Supported Content
### Image formats
- Import: `JPG / JPEG / PNG / WEBP`
- Export: the app supports normal single-image export and batch export through the current workflow

### Local app data
- The app stores the local signature library and part of the UI state in `python_app/user_data/`
- You usually do not need to commit this directory when sharing source code or rebuilding the app

## FAQ
### Why is EXIF not showing?
- The original image may not contain EXIF metadata
- The related EXIF fields may not be selected
- You can also manually fill EXIF fields to override what is displayed

### Why is my PNG signature not visible?
- Make sure the PNG is not fully transparent
- Check whether scale, opacity, or offsets move it out of the visible area
- Try resetting the PNG controls and preview again

### Why is drag preview not perfectly identical to the final export?
- The preview is scaled to fit the current window, so small visual differences are normal
- It is best to make a final fine adjustment before exporting the finished image

### How do I get better color harmony?
- Pick the border style first, then enable automatic color matching
- If the default result feels off, switch among the `Top 3` candidates directly
- For night scenes, star trails, or mixed warm/cool lighting, candidate 2 or candidate 3 is often more stable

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

## Build

```powershell
cd t:\tryingsthfun\camerawatermark\watermark\python_app
python build_release.py
```

After the build completes, the following files are generated:
- `release/CameraWatermarkStudio-win64.zip`
  - Windows portable app package
- `release/CameraWatermarkStudio-source.zip`
  - Source code archive

If you only want to use the app, download the `win64.zip` package first. Download the source archive only if you want to modify or rebuild the project.

## Dependencies
- `PyQt6`
- `Pillow`
- `PyInstaller`
