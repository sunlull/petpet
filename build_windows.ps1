# One-click Windows executable build script (requires PyInstaller)
# Usage: .\build_windows.ps1

python -m pip install -r requirements.txt pyinstaller
python -m PyInstaller `
    --noconfirm `
    --clean `
    --windowed `
    --name "PetPet" `
    main.py

Write-Host "`nBuild finished! Executable is at: dist\PetPet\PetPet.exe" -ForegroundColor Green
