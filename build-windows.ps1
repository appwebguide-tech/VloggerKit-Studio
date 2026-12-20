$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$bundle = @()
foreach ($module in 'desktop','studio','editor','manager','support') {
    $bundle += @('--hidden-import', $module, '--add-data', "$module.py;.")
}
foreach ($module in 'rembg','onnxruntime','faster_whisper','pytesseract','torch','scipy','pandas','PySide6','PyQt5','PyQt6','PySide2','webview.platforms.qt') {
    $bundle += @('--exclude-module', $module)
}
python -m PyInstaller --noconfirm --clean --onefile --windowed --icon VloggerKit.ico --add-data 'VloggerKit.ico;.' --collect-all av --collect-all dxcam --hidden-import matplotlib.pyplot --hidden-import mediapipe.tasks.c --collect-binaries mediapipe --collect-data mediapipe --hidden-import comtypes --hidden-import cv2 --collect-data webview --hidden-import webview.platforms.edgechromium --hidden-import webview.platforms.winforms --hidden-import _portaudiowpatch --name VloggerKit-Studio-4.4.0-preview.2-win-x64 --add-data 'VloggerKit.html;.' --add-data 'backdrops.png;.' @bundle portable.py
exit $LASTEXITCODE
