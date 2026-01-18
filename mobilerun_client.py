import logging
from typing import Any, Dict, Optional

import requests

from utils import ensure_env

logger = logging.getLogger(__name__)


class MobileRunClient:
    """Thin client for MobileRun v1 tasks API.

    The API example shared:
      curl -X POST https://api.mobilerun.ai/v1/tasks \
        -H "Authorization: Bearer <API_KEY>" \
        -H "Content-Type: application/json" \
        -d '{"task": "Open Settings app", "llmModel": "google/gemini-2.5-flash"}'
    """

    def __init__(self, api_base: str, api_key_env: str = "MOBILERUN_API_KEY") -> None:
        self.api_base = api_base.rstrip("/")
        self.api_key = ensure_env(api_key_env)
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            }
        )

    def run_task(self, task: str, llm_model: Optional[str] = None, device_id: Optional[str] = None) -> Dict[str, Any]:
        payload: Dict[str, Any] = {"task": task}
        if llm_model:
            payload["llmModel"] = llm_model
        if device_id:
            payload["deviceId"] = device_id

        # Use POST /v1/tasks (some backends reject /tasks/run with 405)
        if self.api_base.rstrip("/").endswith("/v1"):
            url = f"{self.api_base.rstrip('/')}/tasks"
        else:
            url = f"{self.api_base.rstrip('/')}/v1/tasks"

        logger.info("Submitting MobileRun task to %s", url)
        resp = self.session.post(url, json=payload, timeout=30)
        resp.raise_for_status()
        return resp.json()
