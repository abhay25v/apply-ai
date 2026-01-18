import logging
import re
import time
from typing import Optional

from lxml import etree

from droidrun_controller import DroidRunController
from utils import build_retry

logger = logging.getLogger(__name__)

FORM_PATTERN = re.compile(r"(forms\.gle|docs\.google\.com/forms)")


class WhatsAppListener:
    def __init__(self, controller: DroidRunController, cfg: dict):
        self.controller = controller
        self.cfg = cfg
        self.group_name = cfg.get("group_name", "")
        self.poll_interval = int(cfg.get("poll_interval_seconds", 45))
        self.last_seen: set[str] = set()
        attempts = cfg.get("timeout_attempts") or 3
        backoff = cfg.get("timeout_backoff") or 2
        self.retry = build_retry(attempts=attempts, backoff=backoff)

    def ensure_open_group(self) -> None:
        self.controller.open_app(
            package=self.cfg.get("launch_package", "com.whatsapp"),
            activity=self.cfg.get("launch_activity"),
        )
        time.sleep(2)
        if self.group_name:
            self._open_group_via_search(self.group_name)

    def _open_group_via_search(self, name: str) -> None:
        script = f"""
steps:
  - launch_app: com.whatsapp
  - tap:
      x: 660
      y: 140
  - input_text: "{name}"
  - tap:
      x: 120
      y: 260
        """
        self.controller.run_droidrun_script(script)
        time.sleep(2)

    def _extract_links(self, tree: etree._ElementTree) -> list[str]:
        links = []
        for node in tree.iter():
            text = node.attrib.get("text") or ""
            if FORM_PATTERN.search(text):
                links.append(text)
        return links

    def poll_for_form_link(self) -> Optional[str]:
        while True:
            try:
                link = self._poll_once()
                if link:
                    return link
            except Exception:  # noqa: BLE001
                logger.exception("WhatsApp poll failed; retrying")
            time.sleep(self.poll_interval)

    @build_retry(attempts=3, backoff=2)
    def _poll_once(self) -> Optional[str]:
        self.ensure_open_group()
        tree = self.controller.dump_ui()
        links = self._extract_links(tree)
        for link in links[::-1]:
            if link not in self.last_seen:
                self.last_seen.add(link)
                logger.info("New form link detected: %s", link)
                return link
        return None
