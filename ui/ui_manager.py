import math
import threading
import time
import tkinter as tk
from tkinter import font as tkfont
from typing import Callable, Optional

import customtkinter as ctk


TRANSPARENT = "#010101"
ISLAND_BG = "#050506"
ISLAND_BG_2 = "#0b0b0c"
ISLAND_BORDER = "#1f1f22"
TEXT_PRIMARY = "#ffffff"
TEXT_SECONDARY = "#9b9ba1"
ACCENT = "#0a84ff"
SUCCESS = "#32d74b"

FONT_FAMILY = "Segoe UI Variable Display"
FALLBACK_FONT = "Segoe UI"

IDLE_SIZE = (164, 40)
HOVER_SIZE = (238, 42)
LISTEN_SIZE = (270, 48)
COMMAND_SIZE = (430, 56)
EXPANDED_WIDTH = 460
EXPANDED_MIN_HEIGHT = 144
EXPANDED_MAX_HEIGHT = 480

FRAME_MS = 16
HOVER_MS = 150
TYPE_START_DELAY_MS = 90
CURSOR_BLINK_MS = 480


def _ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1 - pow(1 - t, 3)


def _blend_channel(a: int, b: int, t: float) -> int:
    return int(a + (b - a) * t)


def _hex_to_rgb(value: str) -> tuple[int, int, int]:
    value = value.strip("#")
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def _rgb_to_hex(rgb: tuple[int, int, int]) -> str:
    return "#{:02x}{:02x}{:02x}".format(*rgb)


def _blend(a: str, b: str, t: float) -> str:
    ar, ag, ab = _hex_to_rgb(a)
    br, bg, bb = _hex_to_rgb(b)
    return _rgb_to_hex(
        (
            _blend_channel(ar, br, t),
            _blend_channel(ag, bg, t),
            _blend_channel(ab, bb, t),
        )
    )


class SiriWaveform:
    def __init__(self) -> None:
        self.phase = 0.0

    def tick(self) -> None:
        self.phase += 0.22

    def draw(self, canvas: tk.Canvas, x: int, y: int) -> None:
        for index in range(8):
            height = 8 + abs(math.sin(self.phase + index * 0.62)) * 13
            px = x + index * 8
            canvas.create_line(
                px,
                y - height,
                px,
                y + height,
                fill=_blend(ACCENT, "#64d2ff", index / 8),
                width=3,
                capstyle="round",
            )


class UIManager:
    def __init__(
        self,
        on_command: Callable[[str], None],
        on_toggle_mute: Callable[[bool], None],
        on_toggle_hide: Callable[[], None],
    ) -> None:
        self.on_command = on_command
        self.on_toggle_mute = on_toggle_mute
        self.on_toggle_hide = on_toggle_hide

        ctk.set_appearance_mode("dark")
        self.root = ctk.CTk()
        self.root.withdraw()
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.configure(bg=TRANSPARENT)
        self.root.wm_attributes("-transparentcolor", TRANSPARENT)

        self._tk_thread_id = threading.get_ident()
        self._screen_width = self.root.winfo_screenwidth()

        self.state = "idle"
        self.status_text = "Ready"
        self.reply_text = ""
        self.is_muted = False
        self.is_hidden = False
        self._visible = True

        self.width, self.height = IDLE_SIZE
        self._anim_from = IDLE_SIZE
        self._anim_to = IDLE_SIZE
        self._anim_started = 0.0
        self._anim_duration = 0.26
        self._animation_job: Optional[str] = None
        self._hover_job: Optional[str] = None
        self._typing_job: Optional[str] = None
        self._cursor_job: Optional[str] = None
        self._auto_close_job: Optional[str] = None
        self._command_place_job: Optional[str] = None

        self._typing_full = ""
        self._typing_index = 0
        self._cursor_visible = False
        self._text_item: Optional[int] = None
        self._close_item: Optional[int] = None

        self.waveform = SiriWaveform()
        self._font_family = self._resolve_font()
        self._reply_font = tkfont.Font(family=self._font_family, size=11, weight="normal")

        self._build_ui()
        self._install_bindings()
        self._set_geometry(*IDLE_SIZE)
        self.root.deiconify()

    def _resolve_font(self) -> str:
        available = {name.lower() for name in tkfont.families(self.root)}
        if FONT_FAMILY.lower() in available:
            return FONT_FAMILY
        return FALLBACK_FONT

    def _build_ui(self) -> None:
        self.canvas = tk.Canvas(
            self.root,
            bg=TRANSPARENT,
            bd=0,
            highlightthickness=0,
            insertbackground=TEXT_PRIMARY,
        )
        self.canvas.pack(fill="both", expand=True)

        self.command_var = tk.StringVar()
        self.command_entry = ctk.CTkEntry(
            self.root,
            textvariable=self.command_var,
            fg_color="#111114",
            border_width=0,
            corner_radius=18,
            text_color=TEXT_PRIMARY,
            placeholder_text="Ask Slappy...",
            placeholder_text_color="#67676d",
            font=(self._font_family, 13, "normal"),
        )
        self.command_entry.bind("<Return>", lambda _event: self._submit_command())
        self.command_entry.bind("<Escape>", lambda _event: self.close_command())
        self.command_entry.place_forget()

    def _install_bindings(self) -> None:
        self.canvas.bind("<Button-1>", self._handle_click)
        self.canvas.bind("<B1-Motion>", self._drag_window)
        self.canvas.bind("<ButtonPress-1>", self._begin_drag)
        self.root.bind("<Control-space>", lambda _event: self.open_command())
        self.root.bind("<Escape>", lambda _event: self.collapse_island())

    def _on_main_thread(self) -> bool:
        return threading.get_ident() == self._tk_thread_id

    def _call_on_main(self, callback: Callable, *args) -> None:
        if self._on_main_thread():
            callback(*args)
        else:
            self.root.after(0, lambda: callback(*args))

    def _set_geometry(self, width: int, height: int) -> None:
        self.width, self.height = max(1, int(width)), max(1, int(height))
        x = max(0, (self._screen_width - self.width) // 2)
        self.root.geometry(f"{self.width}x{self.height}+{x}+8")
        self.canvas.configure(width=self.width, height=self.height)

    def _rounded_rect(
        self,
        x1: int,
        y1: int,
        x2: int,
        y2: int,
        radius: int,
        fill: str,
        outline: str = "",
        width: int = 1,
        tags: str = "",
    ) -> int:
        radius = max(1, min(radius, (x2 - x1) // 2, (y2 - y1) // 2))
        points = [
            x1 + radius,
            y1,
            x2 - radius,
            y1,
            x2,
            y1,
            x2,
            y1 + radius,
            x2,
            y2 - radius,
            x2,
            y2,
            x2 - radius,
            y2,
            x1 + radius,
            y2,
            x1,
            y2,
            x1,
            y2 - radius,
            x1,
            y1 + radius,
            x1,
            y1,
        ]
        return self.canvas.create_polygon(
            points,
            smooth=True,
            fill=fill,
            outline=outline,
            width=width,
            tags=tags,
        )

    def _draw(self) -> None:
        self.canvas.delete("all")
        w, h = self.width, self.height
        radius = h // 2

        self._rounded_rect(5, 7, w - 5, h - 2, radius, "#000000")
        self._rounded_rect(4, 4, w - 4, h - 4, radius, ISLAND_BG, ISLAND_BORDER)
        self._rounded_rect(8, 7, w - 8, max(8, h // 2), radius, ISLAND_BG_2)

        if self.state == "expanded":
            self._draw_expanded()
            return

        dot_color = SUCCESS
        if self.state == "processing":
            dot_color = "#ffd60a"
        elif self.state == "sleeping":
            dot_color = "#8e8e93"
        elif self.state == "error":
            dot_color = "#ff453a"

        self.canvas.create_oval(18, h // 2 - 4, 26, h // 2 + 4, fill=dot_color, outline="")
        self.canvas.create_text(
            38,
            h // 2,
            anchor="w",
            text=self.status_text,
            fill=TEXT_PRIMARY,
            font=(self._font_family, 11, "bold"),
        )

        if self.state == "listening":
            self.waveform.draw(self.canvas, w - 92, h // 2)
        elif self.state in {"idle", "hover"} and w >= HOVER_SIZE[0] - 8:
            self.canvas.create_text(
                w - 30,
                h // 2,
                text="+",
                fill=TEXT_SECONDARY,
                font=(self._font_family, 17, "normal"),
                tags="command_hotspot",
            )

    def _draw_expanded(self) -> None:
        w, h = self.width, self.height
        self.canvas.create_text(
            22,
            22,
            anchor="w",
            text="Slappy",
            fill=TEXT_PRIMARY,
            font=(self._font_family, 12, "bold"),
        )
        self.canvas.create_text(
            w - 56,
            22,
            anchor="e",
            text="AI",
            fill=TEXT_SECONDARY,
            font=(self._font_family, 10, "bold"),
        )
        self._close_item = self.canvas.create_text(
            w - 25,
            22,
            text="x",
            fill=TEXT_SECONDARY,
            font=(self._font_family, 13, "bold"),
            tags="close_btn",
        )
        self.canvas.tag_bind("close_btn", "<Button-1>", lambda _event: self.collapse_island())
        self.canvas.create_line(20, 43, w - 20, 43, fill="#202024")
        self._text_item = self.canvas.create_text(
            22,
            58,
            anchor="nw",
            width=max(120, w - 44),
            text=self._visible_typing_text(),
            fill=TEXT_PRIMARY,
            font=(self._font_family, 11, "normal"),
        )

    def _visible_typing_text(self) -> str:
        if not self._typing_full:
            return self.reply_text
        text = self._typing_full[: self._typing_index]
        if self._cursor_visible and self._typing_index < len(self._typing_full):
            return text + "|"
        return text

    def _animate_to(self, target: tuple[int, int], duration: float = 0.26) -> None:
        if self._animation_job:
            self.root.after_cancel(self._animation_job)
            self._animation_job = None
        self._anim_from = (self.width, self.height)
        self._anim_to = target
        self._anim_started = time.perf_counter()
        self._anim_duration = max(0.08, duration)
        self._animation_step()

    def _animation_step(self) -> None:
        elapsed = time.perf_counter() - self._anim_started
        t = _ease_out_cubic(elapsed / self._anim_duration)
        start_w, start_h = self._anim_from
        end_w, end_h = self._anim_to
        self._set_geometry(start_w + (end_w - start_w) * t, start_h + (end_h - start_h) * t)
        if self.state == "listening":
            self.waveform.tick()
        self._draw()
        if t < 1:
            self._animation_job = self.root.after(FRAME_MS, self._animation_step)
        else:
            self._animation_job = None
            self._set_geometry(*self._anim_to)
            self._draw()

    def _start_live_loop(self) -> None:
        if self._animation_job is None:
            self._animation_job = self.root.after(FRAME_MS, self._live_step)

    def _live_step(self) -> None:
        self._animation_job = None
        if self.state == "listening":
            self.waveform.tick()
            self._draw()
            self._animation_job = self.root.after(FRAME_MS, self._live_step)

    def _start_hover_loop(self) -> None:
        if self._hover_job:
            self.root.after_cancel(self._hover_job)
        self._hover_job = self.root.after(HOVER_MS, self._hover_loop)

    def _hover_loop(self) -> None:
        self._hover_job = None
        if self.state in {"idle", "hover"} and self._visible:
            try:
                mx, my = self.root.winfo_pointerxy()
                wx, wy = self.root.winfo_rootx(), self.root.winfo_rooty()
                hovering = wx - 8 <= mx <= wx + self.width + 8 and wy - 4 <= my <= wy + self.height + 10
                if hovering and self.state != "hover":
                    self.state = "hover"
                    self._animate_to(HOVER_SIZE, 0.18)
                elif not hovering and self.state == "hover":
                    self.state = "idle"
                    self._animate_to(IDLE_SIZE, 0.20)
            except tk.TclError:
                return
        self._hover_job = self.root.after(HOVER_MS, self._hover_loop)

    def _cancel_job(self, job_id: Optional[str]) -> None:
        if job_id:
            try:
                self.root.after_cancel(job_id)
            except tk.TclError:
                pass

    def _cancel_timers(self) -> None:
        for job in (self._typing_job, self._cursor_job, self._auto_close_job, self._command_place_job):
            self._cancel_job(job)
        self._typing_job = None
        self._cursor_job = None
        self._auto_close_job = None
        self._command_place_job = None

    def _cancel_all_loops(self) -> None:
        self._cancel_timers()
        self._cancel_job(self._animation_job)
        self._cancel_job(self._hover_job)
        self._animation_job = None
        self._hover_job = None

    def _reset_typing(self) -> None:
        self._cancel_timers()
        self._typing_full = ""
        self._typing_index = 0
        self._cursor_visible = False

    def initialize(self) -> None:
        self._call_on_main(self._initialize)

    def _initialize(self) -> None:
        self.set_idle()
        self._start_hover_loop()

    def set_idle(self) -> None:
        self._call_on_main(self._set_idle)

    def _set_idle(self) -> None:
        self._reset_typing()
        self.command_entry.place_forget()
        self.state = "idle"
        self.status_text = "Ready"
        self.reply_text = ""
        self._animate_to(IDLE_SIZE, 0.24)

    def set_listening(self, is_listening: bool = True, active_mode: bool = False) -> None:
        self._call_on_main(self._set_listening, is_listening, active_mode)

    def _set_listening(self, is_listening: bool = True, active_mode: bool = False) -> None:
        self._reset_typing()
        self.command_entry.place_forget()
        if is_listening:
            self.state = "listening"
            self.status_text = "Follow-up" if active_mode else "Listening"
            self._animate_to(LISTEN_SIZE, 0.22)
            self._start_live_loop()
        else:
            self._set_idle()

    def set_processing(self) -> None:
        self._call_on_main(self._set_processing)

    def _set_processing(self) -> None:
        self._reset_typing()
        self.command_entry.place_forget()
        self.state = "processing"
        self.status_text = "Thinking"
        self._animate_to(LISTEN_SIZE, 0.22)

    def set_sleeping(self) -> None:
        self._call_on_main(self._set_sleeping)

    def _set_sleeping(self) -> None:
        self._reset_typing()
        self.state = "sleeping"
        self.status_text = "Sleeping"
        self._animate_to(IDLE_SIZE, 0.24)

    def update_status(self, text: str, color: str = TEXT_PRIMARY) -> None:
        self._call_on_main(self._update_status, text)

    def _update_status(self, text: str) -> None:
        self.status_text = text.replace("\n", " ")[:34] or "Ready"
        if self.state not in {"expanded", "command"}:
            self._draw()

    def open_command(self) -> None:
        self._call_on_main(self._open_command)

    def _open_command(self) -> None:
        self._reset_typing()
        self.state = "command"
        self.status_text = ""
        self._animate_to(COMMAND_SIZE, 0.22)

        def place_entry() -> None:
            if self.state != "command":
                return
            self.command_entry.place(relx=0.5, rely=0.5, anchor="center", width=344, height=36)
            self.command_entry.focus_set()

        self._command_place_job = self.root.after(130, place_entry)

    def close_command(self) -> None:
        self._call_on_main(self._close_command)

    def _close_command(self) -> None:
        self.command_entry.place_forget()
        self._set_idle()

    def _submit_command(self) -> None:
        text = self.command_var.get().strip()
        if not text:
            return
        self.command_var.set("")
        self._close_command()
        self._set_processing()
        self.on_command(text)

    def display_reply(self, text: str) -> None:
        self._call_on_main(self._display_reply, text)

    def _display_reply(self, text: str) -> None:
        text = (text or "Done.").strip()
        self._reset_typing()
        self.command_entry.place_forget()
        self.state = "expanded"
        self.reply_text = text
        self._typing_full = text
        self._typing_index = 0
        self._cursor_visible = True

        height = self._measure_expanded_height(text)
        self._animate_to((EXPANDED_WIDTH, height), 0.30)
        self._typing_job = self.root.after(TYPE_START_DELAY_MS, self._typing_step)
        self._cursor_job = self.root.after(CURSOR_BLINK_MS, self._cursor_step)

    def _measure_expanded_height(self, text: str) -> int:
        max_width = EXPANDED_WIDTH - 44
        words = text.split()
        if not words:
            return EXPANDED_MIN_HEIGHT
        lines = []
        current = ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if self._reply_font.measure(candidate) <= max_width:
                current = candidate
            else:
                if current:
                    lines.append(current)
                current = word
        if current:
            lines.append(current)
        line_height = max(18, self._reply_font.metrics("linespace") + 3)
        return max(EXPANDED_MIN_HEIGHT, min(EXPANDED_MAX_HEIGHT, 74 + len(lines) * line_height + 30))

    def _typing_step(self) -> None:
        self._typing_job = None
        if self.state != "expanded":
            return
        if self._typing_index >= len(self._typing_full):
            self._finish_typing()
            return
        char = self._typing_full[self._typing_index]
        self._typing_index += 1
        self._draw()
        delay = 10 if len(self._typing_full) > 90 else 16
        if char in ".!?":
            delay += 110
        elif char in ",;:":
            delay += 45
        self._typing_job = self.root.after(delay, self._typing_step)

    def _cursor_step(self) -> None:
        self._cursor_job = None
        if self.state != "expanded" or self._typing_index >= len(self._typing_full):
            return
        self._cursor_visible = not self._cursor_visible
        self._draw()
        self._cursor_job = self.root.after(CURSOR_BLINK_MS, self._cursor_step)

    def _finish_typing(self) -> None:
        self._cancel_job(self._typing_job)
        self._cancel_job(self._cursor_job)
        self._typing_job = None
        self._cursor_job = None
        self._typing_index = len(self._typing_full)
        self._cursor_visible = False
        self._draw()
        visible_ms = max(5000, min(20000, len(self.reply_text) * 75))
        self._auto_close_job = self.root.after(visible_ms, self.collapse_island)

    def collapse_island(self) -> None:
        self._call_on_main(self._collapse_island)

    def _collapse_island(self) -> None:
        self._reset_typing()
        self.state = "idle"
        self.reply_text = ""
        self.status_text = "Ready"
        self.command_entry.place_forget()
        self._animate_to(IDLE_SIZE, 0.26)

    def set_listening_state(self, listening: bool = True) -> None:
        self.set_listening(listening)

    def _toggle_mute(self) -> None:
        self.is_muted = not self.is_muted
        self.on_toggle_mute(self.is_muted)
        self.status_text = "Muted" if self.is_muted else "Ready"
        self._draw()

    def _toggle_hide(self) -> None:
        self.is_hidden = not self.is_hidden
        self._visible = not self.is_hidden
        self.on_toggle_hide()
        self.root.attributes("-alpha", 0.08 if self.is_hidden else 1.0)

    def _begin_drag(self, event) -> None:
        self._drag_start = (event.x_root, event.y_root, self.root.winfo_x(), self.root.winfo_y())

    def _drag_window(self, event) -> None:
        if not hasattr(self, "_drag_start"):
            return
        sx, sy, wx, wy = self._drag_start
        self.root.geometry(f"+{wx + event.x_root - sx}+{wy + event.y_root - sy}")

    def _handle_click(self, event) -> None:
        if self.state == "expanded":
            return
        if self.state in {"idle", "hover"} and event.x > self.width - 58:
            self.open_command()
        elif self.state in {"idle", "hover"}:
            self.open_command()

    def run(self) -> None:
        self.initialize()
        self.root.mainloop()

    def cleanup(self) -> None:
        self._call_on_main(self._cleanup)

    def _cleanup(self) -> None:
        self._cancel_all_loops()
        try:
            self.root.destroy()
        except tk.TclError:
            pass
