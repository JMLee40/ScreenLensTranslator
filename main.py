"""
ScreenLens - 화면 실시간 번역 오버레이
=========================================
실행: venv/Scripts/pythonw.exe main.py  (콘솔 없이 실행)
     venv/Scripts/python.exe main.py   (콘솔 포함 실행)
"""
# DPI 인식 설정 - tkinter 초기화 전 반드시 먼저 호출
import ctypes
try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass

import sys
import os
import threading
import tkinter as tk
from tkinter import font as tkfont

# 프로젝트 루트를 Python 경로에 추가
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)


# ── 스플래시(로딩) 창 ──────────────────────────────────────────────────────────

class SplashWindow(tk.Toplevel):
    """모델 로딩 중에 표시되는 로딩 창."""

    def __init__(self, root: tk.Tk, on_ready, on_error):
        super().__init__(root)
        self._on_ready = on_ready
        self._on_error = on_error
        self._dot_count = 0

        # 창 스타일
        self.overrideredirect(True)
        self.configure(bg="#1a1a2e")
        self.attributes("-topmost", True)

        # 화면 중앙 배치
        w, h = 420, 200
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        self.geometry(f"{w}x{h}+{(sw-w)//2}+{(sh-h)//2}")

        # 타이틀
        tk.Label(self, text="ScreenLens", bg="#1a1a2e", fg="#7eb8f7",
                 font=("Malgun Gothic", 22, "bold")).pack(pady=(30, 4))
        tk.Label(self, text="화면 실시간 번역 오버레이", bg="#1a1a2e", fg="#555577",
                 font=("Malgun Gothic", 10)).pack()

        tk.Frame(self, bg="#333355", height=1).pack(fill="x", padx=30, pady=16)

        # 상태 레이블 (애니메이션 점)
        self._status_var = tk.StringVar(value="모델 로딩 중")
        tk.Label(self, textvariable=self._status_var, bg="#1a1a2e", fg="#aaaacc",
                 font=("Malgun Gothic", 11)).pack()

        tk.Label(self, text="첫 실행 시 30~60초 소요됩니다",
                 bg="#1a1a2e", fg="#444466",
                 font=("Malgun Gothic", 9)).pack(pady=(6, 0))

        self._animate()
        self._start_loading()

    def _animate(self):
        self._dot_count = (self._dot_count + 1) % 4
        self._status_var.set("모델 로딩 중" + "." * self._dot_count)
        self.after(500, self._animate)

    def _start_loading(self):
        threading.Thread(target=self._load_model, daemon=True).start()

    def _load_model(self):
        try:
            import translate as _translate
            self.after(0, lambda: self._on_ready(_translate))
        except Exception as e:
            self.after(0, lambda: self._on_error(e))


# ── 메인 앱 ───────────────────────────────────────────────────────────────────

class App:
    def __init__(self):
        from config import AppConfig
        self.config = AppConfig.load()

        # tkinter 루트 (숨김 상태로 시작)
        self.root = tk.Tk()
        self.root.withdraw()
        self.root.title("ScreenLens")

        self.overlay = None
        self._tray = None
        self.region_indicator = None

        # 스플래시 창 표시 → 모델 로딩 완료 시 _on_model_ready 호출
        self._splash = SplashWindow(
            self.root,
            on_ready=self._on_model_ready,
            on_error=self._on_model_error,
        )

    def _on_model_ready(self, translate_module):
        """모델 로딩 완료 후 나머지 컴포넌트를 초기화한다."""
        self._splash.destroy()

        from ocr.windows_ocr import WindowsOCR
        from core.cache import TranslationCache
        from core.translation_worker import TranslationWorker
        from core.pipeline import TranslationPipeline
        from ui.tray_icon import TrayIcon
        from ui.overlay_window import OverlayWindow

        self.cache = TranslationCache(max_size=self.config.cache_max_size)
        self.ocr = WindowsOCR(candidate_langs=self.config.ocr_candidate_langs)
        self.worker = TranslationWorker(cache=self.cache, tk_root=self.root)
        self.pipeline = TranslationPipeline(
            config=self.config,
            cache=self.cache,
            ocr=self.ocr,
            worker=self.worker,
            tk_root=self.root,
        )
        self.pipeline.on_status = self._on_status
        self.pipeline.on_result = self._on_result
        self.pipeline.on_translating = self._on_translating

        # 앱 시작과 함께 오버레이를 바로 표시 (트레이 클릭 불필요)
        self.overlay = OverlayWindow(
            self.root, self.config,
            on_settings=self._open_settings,
            on_select_region=self._open_region_selector,
            on_stop=self._stop_monitoring,
            on_close=self._quit,
        )
        # 화면 중앙에 초기 배치
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        ow, oh = 500, 200
        self.overlay.geometry(f"{ow}x{oh}+{(sw - ow) // 2}+{(sh - oh) // 2}")

        self._tray = TrayIcon(
            tk_root=self.root,
            on_select_region=self._open_region_selector,
            on_stop=self._stop_monitoring,
            on_settings=self._open_settings,
            on_quit=self._quit,
        )

    def _on_model_error(self, error):
        import tkinter.messagebox as mb
        mb.showerror("모델 로딩 실패",
                     f"모델을 불러오지 못했습니다.\n\n{error}\n\n"
                     "GPU 드라이버 및 CUDA 환경을 확인하세요.")
        self.root.quit()

    # ── 영역 선택 ────────────────────────────────────────────────────────────
    def _open_region_selector(self):
        from ui.region_selector import RegionSelector
        self.root.deiconify()
        RegionSelector(self.root, on_select=self._on_region_selected)
        self.root.withdraw()

    def _on_region_selected(self, x: int, y: int, w: int, h: int):
        from ui.overlay_window import OverlayWindow
        from ui.region_indicator import RegionIndicator

        # 인디케이터는 항상 새 위치로 갱신
        if self.region_indicator and self.region_indicator.winfo_exists():
            self.region_indicator.destroy()
        self.region_indicator = RegionIndicator(self.root, x, y, w, h)

        # 오버레이: 없거나 닫혔으면 새로 만들고, 있으면 위치만 업데이트 (내용 유지)
        if not (self.overlay and self.overlay.winfo_exists()):
            self.overlay = OverlayWindow(
                self.root, self.config,
                on_settings=self._open_settings,
                on_select_region=self._open_region_selector,
                on_stop=self._stop_monitoring,
                on_close=self._quit,
            )
        self.overlay.position(x, y + h + 4, w)
        self.overlay.set_status("감시 시작 중...")

        self.pipeline.start_monitoring(x, y, w, h)
        self._tray.set_monitoring(True)
        self._tray.set_tooltip("ScreenLens - 감시 중")

    # ── 감시 중지 ────────────────────────────────────────────────────────────
    def _stop_monitoring(self):
        self.pipeline.stop_monitoring()
        self._tray.set_monitoring(False)
        self._tray.set_tooltip("ScreenLens")
        if self.region_indicator and self.region_indicator.winfo_exists():
            self.region_indicator.destroy()
        self.region_indicator = None
        if self.overlay and self.overlay.winfo_exists():
            self.overlay.set_status("감시 중지됨")

    # ── pipeline 콜백 ────────────────────────────────────────────────────────
    def _on_status(self, msg: str):
        if self.overlay and self.overlay.winfo_exists():
            self.overlay.set_status(msg)
        if self._tray:
            self._tray.set_tooltip(f"ScreenLens - {msg}")

    def _on_translating(self):
        if self.overlay and self.overlay.winfo_exists():
            self.overlay.start_translating()
        if self._tray:
            self._tray.set_tooltip("ScreenLens - 번역 중...")

    def _on_result(self, original: str, translated: str):
        if self.overlay and self.overlay.winfo_exists():
            self.overlay.set_result(original, translated)
        if self._tray:
            self._tray.set_tooltip("ScreenLens - 번역 완료")

    # ── 설정 ─────────────────────────────────────────────────────────────────
    def _open_settings(self):
        from ui.control_panel import ControlPanel
        self.root.deiconify()
        ControlPanel(self.root, self.config, on_save=self._on_config_saved)
        self.root.withdraw()

    def _on_config_saved(self, new_config):
        self.config = new_config
        self.pipeline._config = new_config
        if self.overlay and self.overlay.winfo_exists():
            self.overlay.reload_config(new_config)

    # ── 종료 ─────────────────────────────────────────────────────────────────
    def _quit(self):
        if hasattr(self, "pipeline"):
            self.pipeline.stop_monitoring()
        if hasattr(self, "worker"):
            self.worker.shutdown()
        if self.region_indicator and self.region_indicator.winfo_exists():
            self.region_indicator.destroy()
        if self._tray:
            self._tray.stop()
        self.root.quit()

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    app = App()
    app.run()
