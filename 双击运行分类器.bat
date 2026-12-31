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
echo   [1] 预测一条真实岗位（看它怎么判）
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
echo ---------- 真实岗位示例（来自智联实测数据） ----------
echo 岗位：新媒体运营经理 | 广州 | 本科 | 3-5年 | 广播/电视/影视 | 100-299人
echo 真实薪资：1.5-2.5万（属相对高薪档，真实标签=1）
echo ----------------------------------------------------
%PY% scripts/predict.py --title "新媒体运营经理" --education 本科 --exp "3-5年" --city 广州 --industry "广播/电视/影视" --size "100-299人" --property 民营 --skills "短视频平台|图文平台|小红书|抖音|快手|微信视频号|教育类|短视频运营|内容运营|产品运营" --jd "岗位职责：负责自有图书品牌抖店、视频小店、小红书店铺的运营管理；店铺及账号数据优化，包括商品卡、短视频、图文、直播间等；团队工作安排、考核、培训等。任职要求：本科及以上学历，有抖店独立运营经验，及两年以上团队管理经验；熟悉抖音、视频号、小红书等平台的运营规则；学习能力强，思路清晰。"
echo.
echo 对照：真实薪资 1.5-2.5万 属高薪档，模型判为相对高薪档 = 判对！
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
