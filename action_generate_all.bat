@echo off
setlocal
pushd "%~dp0" || exit /b 1
python -B action_make_all.py %*
set "result=%errorlevel%"
popd
exit /b %result%
