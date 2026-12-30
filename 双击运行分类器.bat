@echo off
chcp 936 >nul
cd /d "%~dp0"
set PY="C:\Users\30214\AppData\Local\Programs\Python\Python312\python.exe"

:menu
echo.
echo ==================================================
echo   第13组 · 智联「新媒体运营」相对高薪分类器
echo ==================================================
echo.
echo   [1] 预测一个岗位（带示例，看它怎么判）
echo   [2] 一键复现训练 + 评测（重算全部指标）
echo   [3] 退出
echo.
set /p c=请输入 1 / 2 / 3 后按回车：

if "%c%"=="1" goto predict
if "%c%"=="2" goto eval
if "%c%"=="3" goto end
echo 输入有误，请重新选。
goto menu

:predict
echo.
echo ---------- 正在预测示例岗位 ----------
%PY% scripts/predict.py --title "新媒体运营经理" --education 本科 --exp "3-5年" --city 北京 --industry "广告/公关/营销" --size "100-299人" --jd "负责团队管理与内容策略，统筹短视频投放与增长，制定KPI与预算"
goto back

:eval
echo.
echo ---------- 正在一键复现训练与评测 ----------
%PY% scripts/run_eval.py
goto back

:back
echo.
echo ==================================================
pause
goto menu

:end
exit
