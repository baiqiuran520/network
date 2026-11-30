@echo off
chcp 65001 >nul
setlocal EnableExtensions
rem =====================================================================
rem  H3C Skill 内置便携启动器（随 skill 目录移动，不写死安装路径）
rem  用法：双击本文件 -> 启动本地 Web UI -> 自动开浏览器
rem  参数：可透传给 hcl_launcher_ui.py，例如 --port 18766 --no-browser
rem  设备开机仍需用户在 HCL 里手工完成，脚本不做任何自动开机。
rem =====================================================================
set "HERE=%~dp0"
set "PYCMD="

rem 1) 优先用 PATH 里的 python
where python >nul 2>nul
if not errorlevel 1 set "PYCMD=python"

rem 2) 其次用 Windows 的 py 启动器
if not defined PYCMD (
  where py >nul 2>nul
  if not errorlevel 1 set "PYCMD=py -3"
)

rem 3) 再回落到常见安装位置（不写死某个用户名）
if not defined PYCMD (
  for /d %%D in ("%LOCALAPPDATA%\Programs\Python\Python3*") do (
    if exist "%%~fD\python.exe" set "PYCMD="%%~fD\python.exe""
  )
)
if not defined PYCMD (
  for /d %%D in ("%ProgramFiles%\Python3*") do (
    if exist "%%~fD\python.exe" set "PYCMD="%%~fD\python.exe""
  )
)

if not defined PYCMD (
  echo [ERROR] 未找到 Python 3，请先安装 Python 3.8+ 并加入 PATH。
  echo         下载：https://www.python.org/downloads/
  pause
  exit /b 1
)

if not exist "%HERE%hcl_launcher_ui.py" (
  echo [ERROR] 缺少 hcl_launcher_ui.py，skill 文件不完整，请重新解压整包。
  pause
  exit /b 2
)

cd /d "%HERE%"
%PYCMD% "%HERE%hcl_launcher_ui.py" %*
if errorlevel 1 pause
endlocal
