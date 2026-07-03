@echo off
chcp 65001 >nul
setlocal

echo ==========================================
echo   构建: VoiceAssistant 安装包
echo ==========================================

REM 1. Activate virtual environment
call "%~dp0venv\Scripts\activate.bat"

REM 2. Install/upgrade PyInstaller
echo [1/4] 安装 PyInstaller...
pip install pyinstaller>=6.0.0 --quiet

REM 3. Clean previous build artifacts
echo [2/4] 清理旧构建...
if exist "%~dp0build" rmdir /s /q "%~dp0build"
if exist "%~dp0dist" rmdir /s /q "%~dp0dist"

REM 4. Build with PyInstaller (onedir mode → dist/VoiceAssistant/)
echo [3/4] PyInstaller 构建...
pyinstaller "%~dp0build.spec" --clean --noconfirm
if not exist "%~dp0dist\VoiceAssistant\VoiceAssistant.exe" (
    echo ==========================================
    echo  失败: PyInstaller 构建出错
    echo ==========================================
    pause
    exit /b 1
)

REM 5. Build installer with Inno Setup
echo [4/4] 构建安装包...
set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if exist "%ISCC%" (
    "%ISCC%" "%~dp0setup.iss"
    if exist "%~dp0dist\VoiceAssistant_Setup.exe" (
        echo ==========================================
        echo   成功!
        echo   安装包: dist\VoiceAssistant_Setup.exe
        echo   文件夹: dist\VoiceAssistant\
        echo ==========================================
    ) else (
        echo ==========================================
        echo   失败: Inno Setup 编译出错
        echo ==========================================
    )
) else (
    echo ==========================================
    echo   警告: 未找到 Inno Setup，跳过安装包构建
    echo   请安装 Inno Setup 后重试:
    echo   winget install JRSoftware.InnoSetup
    echo ==========================================
    echo   仅生成了文件夹: dist\VoiceAssistant\
    echo ==========================================
)

endlocal
pause
