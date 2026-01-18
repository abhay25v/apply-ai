import os
import time
from utils import load_yaml
from droidrun_controller import DroidRunController

SAMPLE_SCRIPT = (
        "Open Telegram. Open the channel named 'Phone to Laptop'. "
        "Find the latest Google Form link in that channel. Open the form in Chrome. "
        "Fill all fields using the provided user profile data (name, email, phone, address, education, experience, skills, links). "
        "If a resume upload is required, choose the file at drive path Job_Agent/ABHAY_IITP_Resume.pdf. "
        "Submit the form and confirm completion."
)


def main():
    cfg = load_yaml("config.yaml")
    device_cfg = cfg.get("device", {})
    mobilerun_cfg = cfg.get("mobilerun", {})
    controller = DroidRunController(device_cfg)
    controller.set_mobilerun_config(mobilerun_cfg)
    # If testing local CLI, ensure device connected
    try:
        controller.connect()
    except Exception as e:
        print("Warning: ADB connect failed (local run tests will fail):", e)
    controller.run_droidrun_script(SAMPLE_SCRIPT)
    print("Script submitted. If MobileRun is enabled, it will run remotely.")


if __name__ == "__main__":
    main()
