$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$bundle = @()
foreach ($module in 'desktop','studio','editor','manager','support') {
    $bundle += @('--hidden-import', $module, '--add-data', "$module.py;.")
}
foreach ($module in 'numpy','cv2','mediapipe','rembg','onnxruntime','faster_whisper','pytesseract','torch','matplotlib','scipy','pandas','PySide6','PyQt5','PyQt6','PySide2','webview.platforms.qt') {
    $bundle += @('--exclude-module', $module)
}
python -m PyInstaller --noconfirm --clean --onefile --windowed --icon VloggerKit.ico --add-data 'VloggerKit.ico;.' --collect-all av --collect-data webview --hidden-import webview.platforms.edgechromium --hidden-import webview.platforms.winforms --hidden-import _portaudiowpatch --name VloggerKit-Studio-4.4.0-preview.1-win-x64 --add-data 'VloggerKit.html;.' --add-data 'backdrops.png;.' @bundle portable.py
exit $LASTEXITCODE
