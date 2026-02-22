from __future__ import annotations
import tkinter as tk
from tkinter import ttk
from typing import Callable, TYPE_CHECKING

if TYPE_CHECKING:
    from config import AppConfig

LANG_OPTIONS = {
    "자동 감지": "auto",
    "영어 (English)": "en-US",
    "일본어 (日本語)": "ja-JP",
    "중국어 간체 (简体中文)": "zh-Hans-CN",
    "중국어 번체 (繁體中文)": "zh-Hant-TW",
    "한국어 (한국어)": "ko-KR",
    "프랑스어 (Français)": "fr-FR",
    "독일어 (Deutsch)": "de-DE",
    "러시아어 (Русский)": "ru-RU",
}


class ControlPanel(tk.Toplevel):
    """설정 창."""

    def __init__(self, parent: tk.Tk, config: "AppConfig", on_save: Callable[["AppConfig"], None]):
        super().__init__(parent)
        self._config = config
        self._on_save = on_save

        self.title("설정")
        self.resizable(False, False)
        self.attributes("-topmost", True)
        self.grab_set()

        frame = ttk.Frame(self, padding=16)
        frame.pack(fill="both", expand=True)

        row = 0

        # ── 원본 언어 ─────────────────────────────────────────────────────────
        ttk.Label(frame, text="원본 언어:").grid(row=row, column=0, sticky="w", pady=4)
        self._src_var = tk.StringVar()
        src_combo = ttk.Combobox(frame, textvariable=self._src_var, width=28,
                                  values=list(LANG_OPTIONS.keys()), state="readonly")
        src_combo.grid(row=row, column=1, sticky="ew", padx=(8, 0))
        # 현재 값 설정
        rev = {v: k for k, v in LANG_OPTIONS.items()}
        self._src_var.set(rev.get(config.source_lang, "자동 감지"))
        row += 1

        # ── 번역 대상 언어 ────────────────────────────────────────────────────
        ttk.Label(frame, text="번역 대상 언어:").grid(row=row, column=0, sticky="w", pady=4)
        self._tgt_var = tk.StringVar(value=config.target_lang)
        ttk.Entry(frame, textvariable=self._tgt_var, width=30).grid(
            row=row, column=1, sticky="ew", padx=(8, 0))
        row += 1

        # ── 안정화 대기 시간 ──────────────────────────────────────────────────
        ttk.Label(frame, text="텍스트 안정화 대기 (초):").grid(row=row, column=0, sticky="w", pady=4)
        self._stab_var = tk.DoubleVar(value=config.stabilization_seconds)
        stab_frame = ttk.Frame(frame)
        stab_frame.grid(row=row, column=1, sticky="ew", padx=(8, 0))
        stab_slider = ttk.Scale(stab_frame, from_=0.5, to=5.0,
                                 variable=self._stab_var, orient="horizontal", length=180)
        stab_slider.pack(side="left")
        stab_val_label = ttk.Label(stab_frame, text=f"{config.stabilization_seconds:.1f}s", width=5)
        stab_val_label.pack(side="left", padx=4)
        stab_slider.config(command=lambda v: stab_val_label.config(text=f"{float(v):.1f}s"))
        row += 1

        # ── OCR 폴링 주기 ─────────────────────────────────────────────────────
        ttk.Label(frame, text="OCR 감시 주기 (초):").grid(row=row, column=0, sticky="w", pady=4)
        self._poll_var = tk.DoubleVar(value=config.ocr_poll_interval)
        poll_frame = ttk.Frame(frame)
        poll_frame.grid(row=row, column=1, sticky="ew", padx=(8, 0))
        poll_slider = ttk.Scale(poll_frame, from_=0.5, to=5.0,
                                 variable=self._poll_var, orient="horizontal", length=180)
        poll_slider.pack(side="left")
        poll_val_label = ttk.Label(poll_frame, text=f"{config.ocr_poll_interval:.1f}s", width=5)
        poll_val_label.pack(side="left", padx=4)
        poll_slider.config(command=lambda v: poll_val_label.config(text=f"{float(v):.1f}s"))
        row += 1

        # ── 투명도 ────────────────────────────────────────────────────────────
        ttk.Label(frame, text="오버레이 투명도:").grid(row=row, column=0, sticky="w", pady=4)
        self._opacity_var = tk.DoubleVar(value=config.overlay_opacity)
        op_frame = ttk.Frame(frame)
        op_frame.grid(row=row, column=1, sticky="ew", padx=(8, 0))
        op_slider = ttk.Scale(op_frame, from_=0.3, to=1.0,
                               variable=self._opacity_var, orient="horizontal", length=180)
        op_slider.pack(side="left")
        op_val_label = ttk.Label(op_frame, text=f"{int(config.overlay_opacity*100)}%", width=5)
        op_val_label.pack(side="left", padx=4)
        op_slider.config(command=lambda v: op_val_label.config(text=f"{int(float(v)*100)}%"))
        row += 1

        # ── 폰트 크기 ─────────────────────────────────────────────────────────
        ttk.Label(frame, text="폰트 크기:").grid(row=row, column=0, sticky="w", pady=4)
        self._font_size_var = tk.IntVar(value=config.overlay_font_size)
        ttk.Spinbox(frame, from_=8, to=36, textvariable=self._font_size_var, width=8).grid(
            row=row, column=1, sticky="w", padx=(8, 0))
        row += 1

        # ── 원문 표시 ─────────────────────────────────────────────────────────
        self._show_orig_var = tk.BooleanVar(value=config.show_original_text)
        ttk.Checkbutton(frame, text="원문 텍스트 함께 표시",
                         variable=self._show_orig_var).grid(
            row=row, column=0, columnspan=2, sticky="w", pady=4)
        row += 1

        # ── 버튼 ─────────────────────────────────────────────────────────────
        btn_frame = ttk.Frame(frame)
        btn_frame.grid(row=row, column=0, columnspan=2, pady=(12, 0))
        ttk.Button(btn_frame, text="저장", command=self._save).pack(side="left", padx=4)
        ttk.Button(btn_frame, text="취소", command=self.destroy).pack(side="left", padx=4)

    def _save(self):
        src_label = self._src_var.get()
        self._config.source_lang = LANG_OPTIONS.get(src_label, "auto")
        self._config.target_lang = self._tgt_var.get().strip() or "Korean"
        self._config.stabilization_seconds = round(self._stab_var.get(), 1)
        self._config.ocr_poll_interval = round(self._poll_var.get(), 1)
        self._config.overlay_opacity = round(self._opacity_var.get(), 2)
        self._config.overlay_font_size = self._font_size_var.get()
        self._config.show_original_text = self._show_orig_var.get()
        self._config.save()
        self._on_save(self._config)
        self.destroy()
