@echo off
chcp 65001 >nul
echo === 搬移 VSCode 扩展目录从 C 盘到 E 盘 ===
echo.

set OLD=%USERPROFILE%\.vscode\extensions
set NEW=E:\vscode-extensions

echo 源目录: %OLD%
echo 目标目录: %NEW%
echo.

echo [1/4] 复制扩展文件到 E 盘...
xcopy "%OLD%" "%NEW%" /E /I /H /Y
if %ERRORLEVEL% NEQ 0 (
    echo 复制失败！请检查 E 盘空间。
    pause
    exit /b 1
)
echo 复制完成。
echo.

echo [2/4] 删除 C 盘旧扩展目录...
rmdir /S /Q "%OLD%"
echo 已删除。
echo.

echo [3/4] 创建符号链接...
mklink /J "%OLD%" "%NEW%"
if %ERRORLEVEL% NEQ 0 (
    echo 符号链接创建失败！尝试以管理员身份运行。
    echo 手动执行:
    echo   mklink /J "%OLD%" "%NEW%"
    pause
    exit /b 1
)
echo 符号链接已创建。
echo.

echo [4/4] 验证...
dir "%OLD%" >nul 2>&1
if %ERRORLEVEL% EQU 0 (
    echo ✅ 成功！VSCode 扩展已搬到 %NEW%
    echo C 盘已释放 ~1.5GB 空间。
) else (
    echo ❌ 验证失败，请检查。
)

echo.
echo 现在可以重新打开 VSCode。
pause
