from __future__ import annotations
import json
import os
from dataclasses import dataclass, field, asdict
from typing import List

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config.json")

@dataclass
class AppConfig:
    target_lang: str = "Korean"
    source_lang: str = "auto"               # "auto" 또는 BCP-47 (예: "en-US", "ja-JP")
    overlay_opacity: float = 0.85
    overlay_bg_color: str = "#1a1a2e"
    overlay_text_color: str = "#e0e0e0"
    overlay_font_size: int = 14
    overlay_font_family: str = "Malgun Gothic"
    cache_max_size: int = 200
    show_original_text: bool = True
    # Windows OCR 언어팩 설치 여부에 따라 작동하는 언어가 달라짐.
    # 제어판 → 시간/언어 → 언어 추가에서 원하는 언어팩을 설치하세요.
    ocr_candidate_langs: List[str] = field(
        default_factory=lambda: ["ja-JP", "ko-KR", "en-US", "zh-Hans-CN", "zh-Hant-TW"]
    )
    ocr_poll_interval: float = 1.0          # 감시 루프 OCR 주기 (초)
    stabilization_seconds: float = 1.5     # 텍스트 안정화 대기 시간 (초)

    @classmethod
    def load(cls, path: str = CONFIG_PATH) -> "AppConfig":
        if not os.path.exists(path):
            return cls()
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            defaults = asdict(cls())
            defaults.update({k: v for k, v in data.items() if k in defaults})
            return cls(**defaults)
        except Exception:
            return cls()

    def save(self, path: str = CONFIG_PATH) -> None:
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(asdict(self), f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
