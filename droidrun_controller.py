import logging
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, Optional

from lxml import etree

from utils import scaled_coordinates

logger = logging.getLogger(__name__)


class DroidRunController:
    def __init__(self, cfg: Dict[str, Any]):
        self.serial = cfg.get("serial", "")
        self.adb_path = cfg.get("adb_path", "adb")
        self.droidrun_cli = cfg.get("droidrun_cli", "droidrun")
        self.screen_width = int(cfg.get("screen_width", 720))
        self.screen_height = int(cfg.get("screen_height", 1600))
        anchor = cfg.get("coordinate_scale_anchor", "720x1600")
        ax, ay = anchor.split("x")
        self.anchor_width = int(ax)
        self.anchor_height = int(ay)
        self.mobilerun_cfg: Dict[str, Any] = {}

    def _base_cmd(self) -> list[str]:
        cmd = [self.adb_path]
        if self.serial:
            cmd.extend(["-s", self.serial])
        return cmd

    def run_adb(self, args: list[str], check: bool = True, capture: bool = False) -> subprocess.CompletedProcess:
        cmd = self._base_cmd() + args
        logger.debug("ADB: %s", " ".join(cmd))
        return subprocess.run(
            cmd,
            check=check,
            text=True,
            capture_output=capture,
        )

    def connect(self) -> None:
        proc = subprocess.run([self.adb_path, "devices"], text=True, capture_output=True)
        if proc.returncode != 0:
            raise RuntimeError(f"ADB not available: {proc.stderr}")
        if self.serial and self.serial not in proc.stdout:
            raise RuntimeError(f"Device {self.serial} not found. Attach device and enable USB debugging.")
        logger.info("ADB connected")

    def tap(self, x: int, y: int) -> None:
        sx, sy = scaled_coordinates(x, y, (self.screen_width, self.screen_height), (self.anchor_width, self.anchor_height))
        self.run_adb(["shell", "input", "tap", str(sx), str(sy)])

    def swipe(self, x1: int, y1: int, x2: int, y2: int, duration_ms: int = 300) -> None:
        sx1, sy1 = scaled_coordinates(x1, y1, (self.screen_width, self.screen_height), (self.anchor_width, self.anchor_height))
        sx2, sy2 = scaled_coordinates(x2, y2, (self.screen_width, self.screen_height), (self.anchor_width, self.anchor_height))
        self.run_adb([
            "shell",
            "input",
            "swipe",
            str(sx1),
            str(sy1),
            str(sx2),
            str(sy2),
            str(duration_ms),
        ])

    def input_text(self, text: str) -> None:
        safe = text.replace(" ", "%s")
        self.run_adb(["shell", "input", "text", safe])

    def keyevent(self, code: int) -> None:
        self.run_adb(["shell", "input", "keyevent", str(code)])

    def open_app(self, package: str, activity: Optional[str] = None) -> None:
        if activity:
            comp = f"{package}/{activity}"
            self.run_adb(["shell", "am", "start", "-n", comp])
        else:
            self.run_adb(["shell", "monkey", "-p", package, "-c", "android.intent.category.LAUNCHER", "1"])

    def open_url_in_chrome(self, url: str, package: str) -> None:
        self.run_adb([
            "shell",
            "am",
            "start",
            "-a",
            "android.intent.action.VIEW",
            "-d",
            url,
            package,
        ])

    def run_droidrun_script(self, script: str) -> None:
        # If MobileRun API is enabled, use remote execution via tasks.run
        enabled = self.mobilerun_cfg.get("enabled")
        if enabled:
            from mobilerun_client import MobileRunClient  # lazy import
            api_base = self.mobilerun_cfg.get("api_base")
            api_key_env = self.mobilerun_cfg.get("api_key_env", "MOBILERUN_API_KEY")
            llm_model = self.mobilerun_cfg.get("llm_model")
            device_id = self.mobilerun_cfg.get("device_id") or None
            client = MobileRunClient(api_base=api_base, api_key_env=api_key_env)
            # Send the script as the task instruction
            client.run_task(script, llm_model=llm_model, device_id=device_id)
            return
        # Else run locally via CLI
        with tempfile.NamedTemporaryFile(delete=False, suffix=".yaml") as tmp:
            tmp.write(script.encode("utf-8"))
            tmp_path = tmp.name
        try:
            cmd = [self.droidrun_cli, "run", tmp_path]
            if self.serial:
                cmd.extend(["--serial", self.serial])
            logger.debug("DroidRun script: %s", tmp_path)
            subprocess.run(cmd, check=True)
        finally:
            os.unlink(tmp_path)

    def dump_ui(self) -> etree._ElementTree:
        tmp_xml = Path(tempfile.gettempdir()) / "ui_dump.xml"
        self.run_adb(["shell", "uiautomator", "dump", "/sdcard/ui_dump.xml"])
        self.run_adb(["pull", "/sdcard/ui_dump.xml", str(tmp_xml)])
        with open(tmp_xml, "rb") as f:
            xml_data = f.read()
        try:
            tree = etree.fromstring(xml_data)
        except etree.XMLSyntaxError:
            logger.warning("Failed to parse UI dump")
            return etree.ElementTree()
        return etree.ElementTree(tree)

    def get_device_resolution(self) -> tuple[int, int]:
        proc = self.run_adb(["shell", "wm", "size"], capture=True)
        line = proc.stdout.strip().split(" ")[-1]
        w, h = line.split("x")
        return int(w), int(h)

    def set_mobilerun_config(self, cfg: Dict[str, Any]) -> None:
        self.mobilerun_cfg = cfg or {}
