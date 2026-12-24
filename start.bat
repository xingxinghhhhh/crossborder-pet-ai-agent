@echo off
chcp 65001 >nul
echo 正在启动跨境电商 AI 智能客服与运营 Agent...
start http://127.0.0.1:8765
python run.py 8765
pause
