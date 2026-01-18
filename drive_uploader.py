import logging
from typing import Any

from droidrun_controller import DroidRunController
from utils import build_retry

logger = logging.getLogger(__name__)


class DriveUploader:
    def __init__(self, controller: DroidRunController, cfg: dict):
        self.controller = controller
        self.cfg = cfg
        attempts = cfg.get("timeout_attempts") or 3
        backoff = cfg.get("timeout_backoff") or 2
        self.retry = build_retry(attempts=attempts, backoff=backoff)

    @build_retry(attempts=3, backoff=2)
    def upload_resume(self, drive_path: str) -> None:
        file_name = drive_path.split("/")[-1]
        script = f"""
steps:
  - tap:
      x: 360
      y: 320
  - input_text: "{file_name}"
  - tap:
      x: 640
      y: 360
  - tap:
      x: 200
      y: 520
        """
        # taps: focus search, enter filename, submit, pick first result
        logger.info("Attempting Drive picker selection for %s", file_name)
        self.controller.run_droidrun_script(script)
