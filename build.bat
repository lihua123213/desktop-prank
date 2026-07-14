@echo off
chcp 65001 >nul
echo ============================================
echo    Prank Script Builder
echo ============================================
echo.
echo 正在检查 PyInstaller...
python -m pip install pyinstaller --quiet 2>nul

echo 正在编译 prank.py 到单个 EXE 文件...
python -m PyInstaller --onefile --noconsole --clean ^
    --name "WindowsUpdate" ^
    prank.py

echo.
echo ============================================
echo    编译完成!
echo    EXE 文件位置: dist\WindowsUpdate.exe
echo ============================================
echo.
echo 提示：建议把 WindowsUpdate.exe 改名伪装，比如：
echo   - setup.exe
echo   - funny_video.exe
echo   - game_crack.exe
echo   - 学习资料.exe
pause
