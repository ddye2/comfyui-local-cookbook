@echo off
cd /d C:\ddye-work\F-ddye\ComfyUI
call C:\Users\Administrator\anaconda3\Scripts\activate.bat comfyui-qwen21
python main.py --listen 127.0.0.1 --port 8188
