import logging
import re
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from lxml import etree

from drive_uploader import DriveUploader
from droidrun_controller import DroidRunController
from llm_engine import LLMEngine
from utils import build_retry

logger = logging.getLogger(__name__)


@dataclass
class FormField:
    question: str
    field_type: str
    center: tuple[int, int]


BOUNDS_RE = re.compile(r"\[(\d+),(\d+)\]\[(\d+),(\d+)\]")


def _center_from_bounds(bounds: str) -> Optional[tuple[int, int]]:
    match = BOUNDS_RE.match(bounds or "")
    if not match:
        return None
    x1, y1, x2, y2 = map(int, match.groups())
    return (x1 + x2) // 2, (y1 + y2) // 2


class GoogleFormAgent:
    def __init__(
        self,
        controller: DroidRunController,
        llm: LLMEngine,
        uploader: DriveUploader,
        cfg: Dict[str, Any],
    ) -> None:
        self.controller = controller
        self.llm = llm
        self.uploader = uploader
        self.cfg = cfg
        attempts = cfg.get("retry_attempts") or 3
        backoff = cfg.get("retry_backoff") or 2
        self.retry = build_retry(attempts=attempts, backoff=backoff)

    def open_form(self, url: str, package: str) -> None:
        self.controller.open_url_in_chrome(url, package=package)
        time.sleep(4)

    @build_retry(attempts=3, backoff=2)
    def fill_form(self, url: str, profile: Dict[str, Any]) -> bool:
        self.open_form(url, package=self.cfg.get("package", "com.android.chrome"))
        filled_any = False
        for _ in range(3):
            tree = self.controller.dump_ui()
            fields = self._parse_fields(tree)
            if not fields:
                logger.warning("No form fields detected; retrying UI dump")
                time.sleep(2)
                continue
            for field in fields:
                self._fill_field(field, profile)
                filled_any = True
            break
        self._submit_form()
        return filled_any

    def _parse_fields(self, tree: etree._ElementTree) -> List[FormField]:
        fields: List[FormField] = []
        for node in tree.iter():
            cls = node.attrib.get("class", "")
            bounds = node.attrib.get("bounds", "")
            center = _center_from_bounds(bounds)
            if not center:
                continue
            text = node.attrib.get("text", "").strip()
            question = text or node.attrib.get("content-desc", "")
            if "EditText" in cls:
                fields.append(FormField(question=question, field_type="text", center=center))
            elif "RadioButton" in cls:
                fields.append(FormField(question=question, field_type="mcq", center=center))
            elif "Spinner" in cls:
                fields.append(FormField(question=question, field_type="dropdown", center=center))
            elif "Button" in cls and "Add file" in text:
                fields.append(FormField(question=question, field_type="file", center=center))
        logger.info("Parsed %d fields", len(fields))
        return fields

    def _fill_field(self, field: FormField, profile: Dict[str, Any]) -> None:
        logger.info("Handling field '%s' (%s)", field.question, field.field_type)
        if field.field_type == "text":
            self.controller.tap(*field.center)
            answer = self.llm.answer(field.question, profile, field_type="text")
            if answer:
                self.controller.input_text(answer)
            self.controller.keyevent(66)  # ENTER to close keyboard
        elif field.field_type in {"mcq", "dropdown"}:
            self.controller.tap(*field.center)
            choice = self.llm.answer(field.question, profile, field_type=field.field_type)
            if choice:
                time.sleep(0.8)
                self.controller.input_text(choice)
                time.sleep(0.6)
                self.controller.keyevent(66)
        elif field.field_type == "file":
            self.controller.tap(*field.center)
            time.sleep(1)
            drive_path = profile.get("drive_resume_path") or self.cfg.get("resume_path")
            if drive_path:
                self.uploader.upload_resume(drive_path)
        else:
            logger.debug("Unhandled field type: %s", field.field_type)

    def _submit_form(self) -> None:
        tree = self.controller.dump_ui()
        submit_btn = None
        for node in tree.iter():
            text = node.attrib.get("text", "").lower()
            if "submit" in text:
                center = _center_from_bounds(node.attrib.get("bounds", ""))
                if center:
                    submit_btn = center
                    break
        if submit_btn:
            logger.info("Submitting form")
            self.controller.tap(*submit_btn)
            time.sleep(2)
        else:
            logger.warning("Submit button not found in UI dump")
