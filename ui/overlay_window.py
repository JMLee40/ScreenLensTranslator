from __future__ import annotations
import time
import tkinter as tk
from typing import TYPE_CHECKING, Callable, Optional

if TYPE_CHECKING:
    from config import AppConfig


class OverlayWindow(tk.Toplevel):
    """
    번역 결과를 표시하는 반투명 오버레이 창.
    - ▼/▶ 버튼으로 내용 접기/펴기 (타이틀만 남김)
    - 타이틀바 드래그로 이동
    - 우하단 그립으로 크기 조절 (텍스트 있어도 항상 가능)
    - A- / A+ 버튼으로 폰트 크기 조절
    - 번역 텍스트가 길면 스크롤 가능
    - X 버튼으로 프로그램 종료
    """

    def __init__(self, parent: tk.Tk, config: "AppConfig",
                 on_settings: Optional[Callable] = None,
                 on_select_region: Optional[Callable] = None,
                 on_stop: Optional[Callable] = None,
                 on_close: Optional[Callable] = None):
        super().__init__(parent)
        self._config = config
        self._on_settings = on_settings
        self._on_select_region = on_select_region
        self._on_stop = on_stop
        self._on_close = on_close
        self._font_size = config.overlay_font_size
        self._collapsed = False
        self._saved_height = 200   # 접기 전 높이 저장

        # 드래그 이동
        self._drag_x = 0
        self._drag_y = 0
        # 리사이즈
        self._rs_x = 0
        self._rs_y = 0
        self._rs_w = 0
        self._rs_h = 0

        # 창 속성
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.attributes("-alpha", config.overlay_opacity)
        self.configure(bg=config.overlay_bg_color)

        self._build_ui(config)

        # 번역 경과 시간 타이머
        self._timer_start: float = 0.0
        self._timer_id = None

    # ── UI 구성 ───────────────────────────────────────────────────────────────

    def _build_ui(self, config: "AppConfig") -> None:
        # ── 타이틀바 (항상 표시) ─────────────────────────────────────────────
        title_bar = tk.Frame(self, bg="#0f0f23", height=28)
        title_bar.pack(fill="x", side="top")
        title_bar.pack_propagate(False)

        # 접기/펴기 버튼 (타이틀 왼쪽)
        self._collapse_btn = tk.Button(
            title_bar, text="▼", bg="#0f0f23", fg="#888888",
            bd=0, padx=5, font=("Arial", 7),
            activebackground="#333355", activeforeground="white",
            command=self._toggle_collapse,
        )
        self._collapse_btn.pack(side="left", padx=(4, 0))

        self._title_label = tk.Label(
            title_bar, text="번역 오버레이",
            bg="#0f0f23", fg="#888888",
            font=("Malgun Gothic", 9),
        )
        self._title_label.pack(side="left", padx=6)

        # 오른쪽 버튼들 (역순 pack)
        tk.Button(
            title_bar, text="✕", bg="#0f0f23", fg="#888888",
            bd=0, padx=7, font=("Arial", 10),
            activebackground="#ff4444", activeforeground="white",
            command=self._on_close if self._on_close else self.destroy,
        ).pack(side="right")

        if self._on_settings:
            tk.Button(
                title_bar, text="⚙", bg="#0f0f23", fg="#888888",
                bd=0, padx=7, font=("Arial", 11),
                activebackground="#333355", activeforeground="white",
                command=self._on_settings,
            ).pack(side="right")

        tk.Button(
            title_bar, text="A+", bg="#0f0f23", fg="#888888",
            bd=0, padx=5, font=("Arial", 8, "bold"),
            activebackground="#333355", activeforeground="white",
            command=self._font_increase,
        ).pack(side="right")

        tk.Button(
            title_bar, text="A-", bg="#0f0f23", fg="#888888",
            bd=0, padx=5, font=("Arial", 8, "bold"),
            activebackground="#333355", activeforeground="white",
            command=self._font_decrease,
        ).pack(side="right")

        if self._on_stop:
            tk.Button(
                title_bar, text="중지", bg="#0f0f23", fg="#cc6644",
                bd=0, padx=5, font=("Arial", 8, "bold"),
                activebackground="#442211", activeforeground="#ff8866",
                command=self._on_stop,
            ).pack(side="right")

        if self._on_select_region:
            tk.Button(
                title_bar, text="영역", bg="#0f0f23", fg="#6688cc",
                bd=0, padx=5, font=("Arial", 8, "bold"),
                activebackground="#112244", activeforeground="#88aaee",
                command=self._on_select_region,
            ).pack(side="right")

        # 타이틀바 드래그 이동
        for widget in (title_bar, self._title_label):
            widget.bind("<ButtonPress-1>", self._drag_start)
            widget.bind("<B1-Motion>", self._drag_move)

        # ── 리사이즈 바 (bottom에 먼저 pack) ─────────────────────────────────
        # 콘텐츠보다 먼저 bottom에 배치해야 텍스트가 길어져도 그립이 항상 보임
        self._resize_bar = tk.Frame(self, bg="#0a0a1c", height=14)
        self._resize_bar.pack(fill="x", side="bottom")
        self._resize_bar.pack_propagate(False)

        grip = tk.Label(
            self._resize_bar, text="⊡",
            bg="#0a0a1c", fg="#444466",
            cursor="size_nw_se", font=("Arial", 10),
        )
        grip.pack(side="right", padx=4)
        grip.bind("<ButtonPress-1>", self._resize_start)
        grip.bind("<B1-Motion>", self._resize_move)

        self._resize_bar.bind("<ButtonPress-1>", self._resize_start)
        self._resize_bar.bind("<B1-Motion>", self._resize_move)
        self._resize_bar.config(cursor="size_ns")

        # ── 콘텐츠 영역 (middle fill) ─────────────────────────────────────────
        self._content_frame = tk.Frame(self, bg=config.overlay_bg_color)
        self._content_frame.pack(fill="both", expand=True)

        # 구분선
        tk.Frame(self._content_frame, bg="#333355", height=1).pack(fill="x")

        # 원문 텍스트 (짧으므로 Label 유지)
        self._original_var = tk.StringVar(value="")
        self._original_label = tk.Label(
            self._content_frame,
            textvariable=self._original_var,
            bg=config.overlay_bg_color,
            fg="#666688",
            font=(config.overlay_font_family, max(self._font_size - 3, 9)),
            wraplength=480,
            justify="left",
            anchor="w",
        )
        if config.show_original_text:
            self._original_label.pack(fill="x", padx=10, pady=(6, 2))

        # 번역 텍스트 — Text 위젯 + Scrollbar
        # Label과 달리 Text는 내용이 길어져도 창 크기를 강제로 키우지 않음
        # → 리사이즈 그립이 항상 동작
        trans_frame = tk.Frame(self._content_frame, bg=config.overlay_bg_color)
        trans_frame.pack(fill="both", expand=True, padx=10, pady=(2, 4))

        self._scrollbar = tk.Scrollbar(
            trans_frame, bg="#1a1a2e", troughcolor="#0f0f23",
            activebackground="#333355", width=8,
        )
        self._scrollbar.pack(side="right", fill="y")

        self._translated_text = tk.Text(
            trans_frame,
            bg=config.overlay_bg_color,
            fg=config.overlay_text_color,
            font=(config.overlay_font_family, self._font_size),
            wrap=tk.WORD,
            state=tk.DISABLED,
            relief="flat",
            bd=0,
            highlightthickness=0,
            yscrollcommand=self._scrollbar.set,
            cursor="arrow",
            selectbackground=config.overlay_bg_color,  # 선택 강조 숨김
        )
        self._translated_text.pack(side="left", fill="both", expand=True)
        self._scrollbar.config(command=self._translated_text.yview)

        self._set_text("[ 영역 ] 버튼으로 감시할 화면 영역을 선택하세요")

    # ── Text 위젯 헬퍼 ────────────────────────────────────────────────────────

    def _set_text(self, text: str) -> None:
        """번역 Text 위젯 내용 교체 (read-only 상태 유지)."""
        self._translated_text.config(state=tk.NORMAL)
        self._translated_text.delete("1.0", tk.END)
        self._translated_text.insert("1.0", text)
        self._translated_text.config(state=tk.DISABLED)
        self._translated_text.see("1.0")

    # ── 접기/펴기 ─────────────────────────────────────────────────────────────

    def _toggle_collapse(self):
        if self._collapsed:
            self._expand()
        else:
            self._collapse()

    def _collapse(self):
        self._saved_height = self.winfo_height()
        self._collapsed = True
        self._collapse_btn.configure(text="▶")
        self._content_frame.pack_forget()
        self._resize_bar.pack_forget()
        self.geometry(f"{self.winfo_width()}x28")

    def _expand(self):
        self._collapsed = False
        self._collapse_btn.configure(text="▼")
        # 순서 중요: bottom → fill
        self._resize_bar.pack(fill="x", side="bottom")
        self._content_frame.pack(fill="both", expand=True)
        self.geometry(f"{self.winfo_width()}x{self._saved_height}")

    # ── 드래그 이동 ───────────────────────────────────────────────────────────

    def _drag_start(self, event):
        self._drag_x = event.x_root - self.winfo_x()
        self._drag_y = event.y_root - self.winfo_y()

    def _drag_move(self, event):
        x = event.x_root - self._drag_x
        y = event.y_root - self._drag_y
        self.geometry(f"+{x}+{y}")

    # ── 리사이즈 ─────────────────────────────────────────────────────────────

    def _resize_start(self, event):
        self._rs_x = event.x_root
        self._rs_y = event.y_root
        self._rs_w = self.winfo_width()
        self._rs_h = self.winfo_height()

    def _resize_move(self, event):
        dw = event.x_root - self._rs_x
        dh = event.y_root - self._rs_y
        new_w = max(300, self._rs_w + dw)
        new_h = max(60, self._rs_h + dh)
        self.geometry(f"{new_w}x{new_h}")
        # 원문 Label만 wraplength 갱신 (Text 위젯은 wrap=WORD로 자동 처리)
        self._original_label.configure(wraplength=max(new_w - 40, 200))

    # ── 폰트 크기 ─────────────────────────────────────────────────────────────

    def _font_increase(self):
        self._font_size = min(40, self._font_size + 1)
        self._apply_font()

    def _font_decrease(self):
        self._font_size = max(8, self._font_size - 1)
        self._apply_font()

    def _apply_font(self):
        self._translated_text.configure(
            font=(self._config.overlay_font_family, self._font_size)
        )
        self._original_label.configure(
            font=(self._config.overlay_font_family, max(self._font_size - 3, 9))
        )

    # ── 공개 메서드 ───────────────────────────────────────────────────────────

    def position(self, x: int, y: int, w: int) -> None:
        """선택 영역 아래쪽에 창을 배치한다."""
        self.geometry(f"+{x}+{y}")
        self._original_label.configure(wraplength=max(w - 40, 200))

    def set_status(self, msg: str) -> None:
        self._stop_timer()
        self._set_text(msg)

    def start_translating(self) -> None:
        """번역 시작 시 경과 시간 카운터 시작."""
        self._timer_start = time.monotonic()
        self._tick_timer()

    def _tick_timer(self) -> None:
        if self._timer_start == 0.0:
            return
        elapsed = int(time.monotonic() - self._timer_start)
        self._set_text(f"번역 중... ({elapsed}초)")
        self._timer_id = self.after(1000, self._tick_timer)

    def _stop_timer(self) -> None:
        self._timer_start = 0.0
        if self._timer_id:
            self.after_cancel(self._timer_id)
            self._timer_id = None

    def set_result(self, original: str, translated: str) -> None:
        self._stop_timer()
        self._original_var.set(original[:300])
        self._set_text(translated)

    def reload_config(self, config: "AppConfig") -> None:
        """설정 변경 시 즉시 반영."""
        self._config = config
        self._font_size = config.overlay_font_size
        self.attributes("-alpha", config.overlay_opacity)
        self.configure(bg=config.overlay_bg_color)
        self._content_frame.configure(bg=config.overlay_bg_color)
        self._original_label.configure(
            bg=config.overlay_bg_color,
            fg="#666688",
            font=(config.overlay_font_family, max(self._font_size - 3, 9)),
        )
        self._translated_text.configure(
            bg=config.overlay_bg_color,
            fg=config.overlay_text_color,
            font=(config.overlay_font_family, self._font_size),
        )
        if config.show_original_text:
            self._original_label.pack(fill="x", padx=10, pady=(6, 2))
        else:
            self._original_label.pack_forget()
