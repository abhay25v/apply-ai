# Android Form Agent (Telegram + MobileRun + ADB)

This project automates Google Form filling on an Android device from a Telegram channel, using ADB for device actions and MobileRun API for remote task execution. DroidRun CLI is optional (only used if you disable MobileRun).

## Prerequisites
- Windows 10/11
- Python 3.10+
- Samsung F12 (Android 12) with USB debugging enabled
- OpenAI API key (GPT-4o)

## Install SDK to D:\
1. Create folders:
```powershell
New-Item -ItemType Directory -Force D:\android-sdk\platform-tools | Out-Null
```
2. Download platform-tools zip:
```powershell
$zip = "D:\android-sdk\platform-tools\platform-tools-latest-windows.zip"
Invoke-WebRequest -Uri "https://dl.google.com/android/repository/platform-tools-latest-windows.zip" -OutFile $zip
```
3. Extract:
```powershell
Expand-Archive -Path $zip -DestinationPath "D:\android-sdk\platform-tools" -Force
```
4. Add to PATH (user-level):
- Win+R → `rundll32 sysdm.cpl,EditEnvironmentVariables`
- Edit your `Path` → Add `D:\android-sdk\platform-tools\platform-tools`
5. Verify:
```powershell
D:\android-sdk\platform-tools\platform-tools\adb.exe devices
```

## Project Setup (D:\apply-ai)
```powershell
cd D:\apply-ai
python -m venv .venv
.\.venv\Scripts\activate
pip install -r requirements.txt
```

## DroidRun CLI (local)
```powershell
pip install droidrun-cli
# If not activating venv each time, optionally add venv Scripts to PATH
# [User PATH add] D:\apply-ai\.venv\Scripts
```

Set paths in `config.yaml`:
- `device.adb_path: "D:/android-sdk/platform-tools/platform-tools/adb.exe"`
- `device.droidrun_cli: "D:/apply-ai/.venv/Scripts/droidrun.exe"` (or `droidrun` with venv active)
- `device.serial: "<serial from adb devices>"`

## MobileRun API (default path)
- Put API key in `.env` as `MOBILERUN_API_KEY=...` (or adjust `mobilerun.api_key_env`).
- Set `mobilerun.enabled: true` and `mobilerun.api_base: "https://api.mobilerun.ai"` (no trailing slash). If your account requires a device, set `mobilerun.device_id`.
- `mobilerun.llm_model` defaults to `openai/gpt-5.1`; change if needed.
- The app sends tasks via `POST {api_base}/v1/tasks`.

## Configure Keys and Profile
- `.env`:
```dotenv
OPENAI_API_KEY=sk-...
MOBILERUN_API_KEY=mr-...
```
- Update `config.yaml`: Telegram channel (`telegram.channel_name`), device serial/path, MobileRun section, resume path.
- Update `user_profile.json` with real data and correct Drive path.

## Run the agent (Telegram)
```powershell
cd D:\apply-ai
.\.venv\Scripts\activate
python main.py
```

## Optional: disable MobileRun and use local DroidRun CLI
- Set `mobilerun.enabled: false` in `config.yaml` and ensure `droidrun_cli` path is correct. The controller will run YAML locally instead of via cloud.

## Calibration tips
- If taps miss targets, adjust coordinates in `telegram_listener.py` search taps and `drive_uploader.py` picker taps.
- Use `controller.get_device_resolution()` to confirm resolution and ensure `device.coordinate_scale_anchor` matches (default 720x1600).

## Notes on MobileRun endpoints
- Current client posts to `POST {api_base}/v1/tasks` with `{ task, llmModel, deviceId? }`.
- If your deployment uses a different path, adjust `mobilerun_client.py` and `mobilerun.api_base`.
