#!/usr/bin/env python3
"""
🍅 番茄钟 (Pomodoro Timer)
A lightweight desktop Pomodoro timer built with Python + tkinter.
"""

import tkinter as tk
from tkinter import messagebox
import math
import os
import platform
import threading


class PomodoroTimer:
    """A desktop Pomodoro timer application."""

    # ── Colors (dark theme) ──────────────────────────────────────────
    BG = "#1a1a2e"
    SURFACE = "#16213e"
    PRIMARY = "#e94560"       # work color (red)
    SECONDARY = "#0f3460"     # break color (blue)
    ACCENT = "#533483"        # accent purple
    TEXT = "#eaeaea"
    TEXT_DIM = "#8a8a9a"
    RING_BG = "#2a2a4a"

    # ── Timer durations (seconds) ───────────────────────────────────
    WORK_DURATION = 25 * 60
    BREAK_DURATION = 5 * 60

    # ── Ring geometry ────────────────────────────────────────────────
    RING_SIZE = 280
    RING_WIDTH = 12
    RING_PAD = 20

    def __init__(self):
        self.root = tk.Tk()
        self.root.title("🍅 番茄钟")
        self.root.configure(bg=self.BG)
        self.root.resizable(False, False)

        # State
        self.is_running = False
        self.is_work_mode = True
        self.total_seconds = self.WORK_DURATION
        self.remaining_seconds = self.WORK_DURATION
        self.completed_pomodoros = 0
        self._timer_id = None

        self._build_ui()
        self._update_display()
        self._center_window()

    # ── UI Construction ──────────────────────────────────────────────

    def _build_ui(self):
        main = tk.Frame(self.root, bg=self.BG, padx=30, pady=20)
        main.pack()

        # ── Mode label ───────────────────────────────────────────
        self.mode_label = tk.Label(
            main, text="🍅 工作中", font=("Helvetica", 18, "bold"),
            fg=self.PRIMARY, bg=self.BG
        )
        self.mode_label.pack(pady=(0, 10))

        # ── Canvas for ring + timer ──────────────────────────────
        size = self.RING_SIZE + self.RING_PAD * 2
        self.canvas = tk.Canvas(
            main, width=size, height=size,
            bg=self.BG, highlightthickness=0
        )
        self.canvas.pack(pady=10)

        # Draw background ring
        pad = self.RING_PAD
        self.canvas.create_oval(
            pad, pad, pad + self.RING_SIZE, pad + self.RING_SIZE,
            outline=self.RING_BG, width=self.RING_WIDTH
        )

        # Progress arc (id stored for updates)
        self._arc_id = self.canvas.create_arc(
            pad, pad, pad + self.RING_SIZE, pad + self.RING_SIZE,
            start=90, extent=-360,
            outline=self.PRIMARY, width=self.RING_WIDTH,
            style="arc"
        )

        # Timer text centered on canvas
        cx = cy = size // 2
        self.timer_text = self.canvas.create_text(
            cx, cy - 10, text="25:00",
            font=("Helvetica", 52, "bold"), fill=self.TEXT
        )
        # Sub-label on canvas
        self.sub_text = self.canvas.create_text(
            cx, cy + 35, text="",
            font=("Helvetica", 13), fill=self.TEXT_DIM
        )

        # ── Pomodoro counter ─────────────────────────────────────
        self.counter_label = tk.Label(
            main, text="🍅 × 0", font=("Helvetica", 16),
            fg=self.TEXT_DIM, bg=self.BG
        )
        self.counter_label.pack(pady=(5, 15))

        # ── Buttons ──────────────────────────────────────────────
        btn_frame = tk.Frame(main, bg=self.BG)
        btn_frame.pack(pady=(0, 5))

        btn_cfg = dict(
            font=("Helvetica", 14, "bold"),
            bd=0, cursor="hand2", activeforeground="#fff",
            relief="flat", padx=18, pady=10
        )

        self.start_btn = tk.Button(
            btn_frame, text="▶  开始", bg=self.PRIMARY, fg="#fff",
            command=self.toggle_timer, **btn_cfg
        )
        self.start_btn.pack(side="left", padx=8)

        self.reset_btn = tk.Button(
            btn_frame, text="↺  重置", bg=self.ACCENT, fg="#fff",
            command=self.reset_timer, **btn_cfg
        )
        self.reset_btn.pack(side="left", padx=8)

        self.skip_btn = tk.Button(
            btn_frame, text="⏭  跳过", bg=self.SECONDARY, fg="#fff",
            command=self.skip_phase, **btn_cfg
        )
        self.skip_btn.pack(side="left", padx=8)

    def _center_window(self):
        self.root.update_idletasks()
        w = self.root.winfo_width()
        h = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() // 2) - (w // 2)
        y = (self.root.winfo_screenheight() // 2) - (h // 2)
        self.root.geometry(f"+{x}+{y}")

    # ── Display Updates ──────────────────────────────────────────────

    def _update_display(self):
        # Timer text
        mins, secs = divmod(self.remaining_seconds, 60)
        self.canvas.itemconfig(self.timer_text, text=f"{mins:02d}:{secs:02d}")

        # Progress ring
        elapsed = self.total_seconds - self.remaining_seconds
        fraction = elapsed / self.total_seconds if self.total_seconds > 0 else 0
        extent = -360 * fraction
        self.canvas.itemconfig(self._arc_id, extent=extent)

        # Sub-label
        if self.is_running:
            label = "专注中…" if self.is_work_mode else "休息中…"
        else:
            label = "已暂停" if self.remaining_seconds < self.total_seconds else "准备开始"
        self.canvas.itemconfig(self.sub_text, text=label)

        # Mode label & colors
        if self.is_work_mode:
            self.mode_label.config(text="🍅 工作中", fg=self.PRIMARY)
            self.canvas.itemconfig(self._arc_id, outline=self.PRIMARY)
            self.start_btn.config(bg=self.PRIMARY)
        else:
            self.mode_label.config(text="☕ 休息中", fg="#4fc3f7")
            self.canvas.itemconfig(self._arc_id, outline="#4fc3f7")
            self.start_btn.config(bg="#0f3460")

        # Counter
        self.counter_label.config(text=f"🍅 × {self.completed_pomodoros}")

        # Window title
        time_str = f"{mins:02d}:{secs:02d}"
        mode_str = "工作" if self.is_work_mode else "休息"
        status = "▶" if self.is_running else "⏸"
        self.root.title(f"{status} {time_str} - {mode_str} | 🍅 番茄钟")

    # ── Timer Logic ──────────────────────────────────────────────────

    def toggle_timer(self):
        if self.is_running:
            self.pause()
        else:
            self.start()

    def start(self):
        self.is_running = True
        self.start_btn.config(text="⏸  暂停")
        self._tick()

    def pause(self):
        self.is_running = False
        self.start_btn.config(text="▶  继续")
        if self._timer_id:
            self.root.after_cancel(self._timer_id)
            self._timer_id = None
        self._update_display()

    def reset_timer(self):
        self.is_running = False
        if self._timer_id:
            self.root.after_cancel(self._timer_id)
            self._timer_id = None
        self.total_seconds = self.WORK_DURATION if self.is_work_mode else self.BREAK_DURATION
        self.remaining_seconds = self.total_seconds
        self.start_btn.config(text="▶  开始")
        self._update_display()

    def skip_phase(self):
        """Skip current phase and switch to the other mode."""
        if self._timer_id:
            self.root.after_cancel(self._timer_id)
            self._timer_id = None
        self.is_running = False
        self._switch_mode()

    def _switch_mode(self):
        if self.is_work_mode:
            self.completed_pomodoros += 1
            self.is_work_mode = False
            self.total_seconds = self.BREAK_DURATION
        else:
            self.is_work_mode = True
            self.total_seconds = self.WORK_DURATION
        self.remaining_seconds = self.total_seconds
        self.start_btn.config(text="▶  开始")
        self._update_display()

    def _tick(self):
        if not self.is_running:
            return
        if self.remaining_seconds <= 0:
            self._phase_complete()
            return
        self.remaining_seconds -= 1
        self._update_display()
        self._timer_id = self.root.after(1000, self._tick)

    def _phase_complete(self):
        self.is_running = False
        if self._timer_id:
            self.root.after_cancel(self._timer_id)
            self._timer_id = None

        if self.is_work_mode:
            self._play_sound()
            self.completed_pomodoros += 1
            self._update_display()
            # Bring window to front
            self.root.attributes("-topmost", True)
            self.root.focus_force()
            resp = messagebox.askyesno(
                "🍅 番茄完成！",
                f"太棒了！你已完成第 {self.completed_pomodoros} 个番茄！\n\n要开始休息吗？",
                parent=self.root
            )
            self.root.attributes("-topmost", False)
            if resp:
                self.is_work_mode = False
                self.total_seconds = self.BREAK_DURATION
                self.remaining_seconds = self.BREAK_DURATION
                self._update_display()
                self.start()
        else:
            self._play_sound()
            self.root.attributes("-topmost", True)
            self.root.focus_force()
            resp = messagebox.askyesno(
                "☕ 休息结束！",
                "休息好了吗？\n\n要开始下一个番茄吗？",
                parent=self.root
            )
            self.root.attributes("-topmost", False)
            if resp:
                self.is_work_mode = True
                self.total_seconds = self.WORK_DURATION
                self.remaining_seconds = self.WORK_DURATION
                self._update_display()
                self.start()
            else:
                self._switch_mode()

    # ── Sound ────────────────────────────────────────────────────────

    def _play_sound(self):
        """Play a notification sound in a background thread."""
        def _play():
            try:
                system = platform.system()
                if system == "Darwin":
                    os.system("afplay /System/Library/Sounds/Glass.aiff &")
                elif system == "Linux":
                    os.system("paplay /usr/share/sounds/freedesktop/stereo/complete.oga 2>/dev/null &")
                else:
                    # Windows: use winsound
                    import winsound
                    winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
            except Exception:
                # Fallback: terminal bell
                print("\a", end="", flush=True)

        threading.Thread(target=_play, daemon=True).start()

    # ── Run ──────────────────────────────────────────────────────────

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    app = PomodoroTimer()
    app.run()
