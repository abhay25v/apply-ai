import logging
import time
import os

from drive_uploader import DriveUploader
from droidrun_controller import DroidRunController
from form_agent import GoogleFormAgent
from llm_engine import LLMEngine
from utils import load_json, load_yaml, setup_logging
from whatsapp_listener import WhatsAppListener
from telegram_listener import TelegramListener
from dotenv import load_dotenv


logger = logging.getLogger(__name__)


def send_confirmation(controller: DroidRunController, cfg: dict, link: str) -> None:
    message = f"Form submitted successfully for {link}"
    controller.open_app(
        package=cfg.get("launch_package", "org.telegram.messenger"),
        activity=cfg.get("launch_activity"),
    )
    time.sleep(2)
    controller.input_text(message)
    controller.keyevent(66)


def main() -> None:
    # Load .env first so api keys are available
    load_dotenv()
    cfg = load_yaml("config.yaml")
    setup_logging(level=cfg.get("logging", {}).get("level", "INFO"), logfile=cfg.get("logging", {}).get("logfile"))
    logger.info("Agent starting")

    device_cfg = cfg.get("device", {})
    telegram_cfg = cfg.get("telegram", {})
    llm_cfg = cfg.get("llm", {})
    chrome_cfg = cfg.get("chrome", {})
    timeouts_cfg = cfg.get("timeouts", {})

    profile = load_json(cfg.get("paths", {}).get("user_profile", "user_profile.json"))

    controller = DroidRunController(device_cfg)
    controller.connect()
    # Optional: enable MobileRun API for DroidRun scripts
    mobilerun_cfg = cfg.get("mobilerun", {})
    controller.set_mobilerun_config(mobilerun_cfg)

    llm = LLMEngine(llm_cfg)
    uploader = DriveUploader(controller, timeouts_cfg)
    form_agent = GoogleFormAgent(controller, llm, uploader, {**chrome_cfg, **timeouts_cfg})
    listener = TelegramListener(controller, telegram_cfg)

    while True:
        try:
            link = listener.poll_for_form_link()
            if not link:
                continue
            logger.info("Processing link: %s", link)
            success = form_agent.fill_form(link, profile)
            if success:
                send_confirmation(controller, telegram_cfg, link)
        except KeyboardInterrupt:
            logger.info("Interrupted by user")
            break
        except Exception:  # noqa: BLE001
            logger.exception("Top-level loop error; waiting before retry")
            time.sleep(5)


if __name__ == "__main__":
    main()
