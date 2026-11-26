@echo off
setlocal
chcp 65001 >nul

rem 从数据目录中的 *.count.csv 解析项目编号（如 CRK26-390-1.count.csv -> CRK26-390-1）
set "PROJECT_ID="
for %%f in ("*.count.csv") do (
    if not defined PROJECT_ID set "PROJECT_ID=%%~nf"
)
if defined PROJECT_ID set "PROJECT_ID=%PROJECT_ID:.count=%"

if defined PROJECT_ID (
    set "REPORT_DIR=%PROJECT_ID%_Report"
    echo 检测到项目编号: %PROJECT_ID%
) else (
    set "REPORT_DIR=report_output"
    echo [提示] 未找到 *.count.csv，使用默认输出目录: report_output
)
echo 报告输出目录: %REPORT_DIR%

python "E:\work\report_HTML\generate_report.py" "%CD%" "%REPORT_DIR%"
if errorlevel 1 (
    echo [错误] 报告生成失败，跳过打包。
    pause
    exit /b 1
)

echo 正在打包为 %REPORT_DIR%.zip ...
powershell -NoProfile -ExecutionPolicy Bypass -Command "Compress-Archive -Path '%REPORT_DIR%' -DestinationPath '%REPORT_DIR%.zip' -Force"
if errorlevel 1 (
    echo [错误] 打包失败，请手动压缩文件夹: %REPORT_DIR%
) else (
    echo 打包完成: %REPORT_DIR%.zip
)

pause
