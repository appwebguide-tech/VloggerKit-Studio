# VloggerKit Studio

**Record. Edit. Go live.**

A Windows-first, local screen recording and content creation toolkit for tutorials, demonstrations and webcam videos.

![Version](https://img.shields.io/badge/version-4.4.0-blue) ![Platform](https://img.shields.io/badge/platform-Windows-blue) ![Status](https://img.shields.io/badge/status-preview-orange)

## Windows native preview

Preview 3 uses variable frame timing. The selected fps is a ceiling. Unchanged scenes hold their current frame, including the final frame, while desktop audio and mouse effects keep their timing. A lower frame count on static screens is expected.

Advanced Studio automatically lifts shadows before preview and portrait segmentation when the camera is dim. Disable **Auto brighten dim camera** for original exposure. Raw camera tracks stay unprocessed. Check the shutter and room lighting if the image is nearly black. Software cannot restore missing detail.

The Preview 3 EXE carries a self-signed VloggerKit Studio Preview signature. Windows does not trust this publisher by default and can still show a warning. Compare the downloaded file's SHA-256 against the release notes.

Download the Windows x64 EXE from [Releases](https://github.com/appwebguide-tech/VloggerKit-Studio/releases). The desktop recorder and player run without a browser, Python installation or external FFmpeg. System audio records all sound sent to the default Windows playback device. Microphone capture is off by default.

1. Select a display, resolution, target rate (30 or 60 fps), pointer and click effect. Native recording defaults to 1920 × 1080 at 30 fps. Other aspect ratios are fitted inside the 16:9 output without stretching or cropping. On supported systems, DirectX desktop duplication and NVIDIA NVENC accelerate the primary display. Other displays use GDI. The software encoder is x264. Actual speed depends on the display, system load and hardware. The status line reports measured fps and backend.
2. Press Record. The window minimizes by default. Restore it for pause and stop, or press F8 to stop.
3. Use Play take to review the saved Combined.mp4 (H.264 with AAC when audio is enabled). Recordings opens the destination folder. Set TOONDESK_FOLDER before launch to override the default.
4. For a local diagnostic, launch the EXE with `--check` for 1080p30 or `--check60` for 1080p60. After five seconds it records the primary screen and Windows sounds for twelve seconds. Click the targets, listen for four tones and review the automatic playback. Esc stops capture. The recording stays local. To check timing, run `python tests/verify_hd.py path/to/Combined.mp4 60` (use 30 for the default check).
5. Check devices samples the microphone and default camera in memory and tests portrait segmentation. The first use may download the MediaPipe model. The command-line equivalent, `--devices`, writes a local Device-check.txt summary in the recordings directory. A dark camera warning can indicate a closed physical shutter or poor lighting.

Advanced Studio retains the composition, camera, music, separate tracks, overlays and live output tools using the Windows WebView2 runtime. Use Escape or double-click to exit its live view. This mode still uses web media permissions. External services open their own links. Advanced Studio retains its original WebM recording pipeline. The 1080p30/60 controls apply to the native desktop recorder. MediaPipe is included. Alternate AI engines, transcription, OCR and export tools may require the source setup or external utilities.

Build on Windows x64 using Python 3.12 in a clean virtual environment. Run `python -m pip install -r requirements-windows.txt`, then `.\build-windows.ps1`. Output goes to dist.

## Advanced Studio features

- Screen and webcam capture, microphone and browser-supported computer audio.
- Mouse click animations and combined or separate recording tracks.
- AI-assisted webcam background replacement, with nine bundled scenes.
- Optional captions, OCR, video trimming and FFmpeg exports.
- Music mixing, channel branding and external YouTube Studio and OBS links.
- Dependency discovery and sequential installation.

## Running the original browser mode from source

1. Download and extract the complete project to a writable folder on Windows.
2. Install Python 3.12 if it is not already available.
3. Run `Setup_Optional.cmd`; select `A` for automatic installation or `I` to approve each missing dependency. `V` verifies existing installations.
4. Run `Start_VloggerKit.cmd` and open the preview.
5. Recommended and Tutorial request computer audio and enable desktop click effects with the Windows helper. Select Entire Screen and enable system audio in the browser sharing dialog. Check the computer audio meter and click counter before recording.
6. Record a short test and play the Combined track before a longer session.

See [the full user guide](START_HERE.txt) and [test notes](TESTS.txt).

## Project layout

| File | Purpose |
| --- | --- |
| `VloggerKit.html` | Recording interface and browser capture |
| `studio.py` | Local Windows helper |
| `setup.py`, `dependencies.py` | Optional dependency setup and discovery |
| `portrait.py`, `vision.py` | Webcam processing |
| `media.py`, `editor.py` | Media processing and editing |
| `YouTube_Official.cmd` | Official YouTube Studio and OBS links |
| `tests/` | Regression and smoke tests |

## YouTube and live streaming

Run `YouTube_Official.cmd` to open YouTube Studio or download/install OBS from its official distribution channel. No Google API client, OAuth companion or direct YouTube encoder is included. The clean live output remains available for OBS.

See [asset provenance](ASSET_LICENSES.md) and [third-party notices](THIRD_PARTY_NOTICES.md).

## Development and verification

Run `node tests/controls.js` and `python tests/setup_queue.py` from the project directory. Additional tests require FFmpeg, Pillow or Chromium; see TESTS.txt.

## Known limitations

This is a preview build. Browser sharing capabilities determine computer audio availability. Desktop click overlays require Entire Screen sharing and the Windows helper; use Combined output. Background replacement may show a safe placeholder during detection failures. Raw camera tracks can expose the actual room. Physical Windows audio, webcam and mouse capture still need end-to-end validation.

## Privacy and contributions

Keep recordings, credentials, OAuth files and diagnostic logs out of public commits. Review [security guidance](SECURITY.md) and [contribution guidelines](CONTRIBUTING.md) before submitting changes. Third-party packages and models retain their own licensing terms. See [LICENSE](LICENSE) for source and redistribution terms.
