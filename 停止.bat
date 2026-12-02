@echo off
chcp 65001 >nul
setlocal

netstat -ano | findstr ":8501" > "%TEMP%\port8501.txt" 2>nul
findstr "LISTENING" "%TEMP%\port8501.txt" >nul 2>nul
if errorlevel 1 (
  echo 当前没有本地服务在运行。
  timeout /t 3 >nul
  exit /b 0
)

for /f "tokens=5" %%p in ('findstr "LISTENING" "%TEMP%\port8501.txt"') do taskkill /PID %%p /T /F >nul 2>nul
echo 已停止本地服务，端口 8501 已释放。
timeout /t 2 >nul
