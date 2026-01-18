import logging
from typing import Any, Dict, Optional

from openai import OpenAI

from utils import ensure_env

logger = logging.getLogger(__name__)


class LLMEngine:
    def __init__(self, cfg: Dict[str, Any]):
        api_key = ensure_env(cfg.get("api_key_env", "OPENAI_API_KEY"))
        self.client = OpenAI(api_key=api_key)
        self.model = cfg.get("model", "gpt-4o")
        self.max_tokens = int(cfg.get("max_tokens", 1024))
        self.temperature = float(cfg.get("temperature", 0.2))

    def answer(self, question: str, profile: Dict[str, Any], field_type: str = "text") -> str:
        profile_text = self._profile_to_text(profile)
        prompt = (
            "You are filling a Google Form on behalf of the user using their stored profile. "
            "Answer concisely and factually. If the question asks for a choice, return only the choice text. "
            "Avoid placeholders."
        )
        user_content = (
            f"Question: {question}\n"
            f"Field type: {field_type}\n"
            f"User profile:\n{profile_text}"
        )
        try:
            resp = self.client.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": prompt},
                    {"role": "user", "content": user_content},
                ],
                max_tokens=self.max_tokens,
                temperature=self.temperature,
            )
            return resp.choices[0].message.content.strip()
        except Exception:  # noqa: BLE001
            logger.exception("LLM completion failed")
            return ""

    @staticmethod
    def _profile_to_text(profile: Dict[str, Any]) -> str:
        lines = []
        for k, v in profile.items():
            if isinstance(v, (list, tuple)):
                lines.append(f"{k}: {', '.join(str(x) for x in v)}")
            elif isinstance(v, dict):
                inner = '; '.join(f"{ik}={iv}" for ik, iv in v.items())
                lines.append(f"{k}: {inner}")
            else:
                lines.append(f"{k}: {v}")
        return "\n".join(lines)
