@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo สร้างไฟล์ .exe (ต้องมี Python ในเครื่อง ทำครั้งเดียว)
python -m pip install --upgrade pyinstaller
python -m PyInstaller --noconfirm --onefile --windowed --name PoE2-Leveling-TH ^
  --add-data "guide_th.json;." --add-data "areas.json;." --add-data "news_th.json;." leveling_overlay.py
echo.
echo เสร็จแล้ว: ไฟล์อยู่ที่ dist\PoE2-Leveling-TH.exe
pause
