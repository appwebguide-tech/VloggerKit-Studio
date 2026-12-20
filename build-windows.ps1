$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$bundle = @()
foreach ($module in 'studio','editor','manager','support') {
    $bundle += @('--hidden-import', $module, '--add-data', "$module.py;.")
}
foreach ($module in 'numpy','cv2','mediapipe','rembg','onnxruntime','faster_whisper','pytesseract','torch','matplotlib','scipy','pandas','PIL') {
    $bundle += @('--exclude-module', $module)
}
python -m PyInstaller --noconfirm --clean --onefile --console --name VloggerKit-Studio-4.3.3-preview.1-win-x64 --add-data 'VloggerKit.html;.' --add-data 'backdrops.png;.' @bundle portable.py
exit $LASTEXITCODE
