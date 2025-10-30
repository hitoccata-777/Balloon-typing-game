@echo off
echo 正在打包游戏...
echo.

REM 检查是否安装了 pyinstaller
python -m pip install pyinstaller

REM 打包游戏为单个exe文件
pyinstaller --onefile --windowed --name "气球打字大作战" --icon=NONE main.py

echo.
echo 打包完成！exe文件位于 dist 文件夹中
echo.
pause

