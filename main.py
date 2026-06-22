import asyncio
import ctypes
import json
import logging
import os
import queue
import re
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import webbrowser
from datetime import datetime
from pathlib import Path
from urllib.parse import quote_plus

try:
    from dotenv import load_dotenv
except Exception:
    def load_dotenv(*_args, **_kwargs):
        return False

from core.ai_assistant import AIAssistant
from core.scheduler import TaskScheduler
from core.screen_capture import ScreenCapture
from core.voice_listener import VoiceListener
from ui.ui_manager import UIManager
from utils.logger import logger


PROJECT_ROOT = Path(__file__).resolve().parent
load_dotenv(PROJECT_ROOT / ".env")
load_dotenv()

WAKE_WORDS = {
    "slappy",
    "slapy",
    "sleepy",
    "slippy",
    "sloppy",
    "slapped",
    "swappy",
    "flappy",
    "lappy",
    "shlappy",
}


class PCControls:
    def __init__(self, speak_callback, ui_callback) -> None:
        self.speak = speak_callback
        self.ui = ui_callback
        self.apps = self._load_apps()

    def _load_apps(self) -> dict[str, str]:
        apps = {
            "chrome": "chrome",
            "edge": "msedge",
            "notepad": "notepad",
            "calculator": "calc",
            "paint": "mspaint",
            "explorer": "explorer",
            "file explorer": "explorer",
            "word": "winword",
            "excel": "excel",
            "powerpoint": "powerpnt",
            "outlook": "outlook",
            "spotify": "spotify",
            "vlc": "vlc",
            "discord": "discord",
            "telegram": "telegram",
            "zoom": "zoom",
            "teams": "ms-teams:",
            "camera": "microsoft.windows.camera:",
            "photos": "ms-photos:",
            "figma": "figma",
            "vs code": "code",
            "visual studio code": "code",
            "obs": "obs64",
        }
        raw = os.getenv("APP_PATHS_JSON", "").strip()
        if raw:
            try:
                custom = json.loads(raw)
                if isinstance(custom, dict):
                    apps.update({str(k).lower(): str(v) for k, v in custom.items()})
            except json.JSONDecodeError as exc:
                logger.warning("APP_PATHS_JSON is invalid: %s", exc)
        return apps

    def handle(self, command: str) -> bool:
        cmd = command.lower().strip()
        if not cmd:
            return False
        return (
            self._handle_clipboard(cmd)
            or self._handle_media_and_system(cmd)
            or self._handle_web(cmd)
            or self._handle_app_launch(cmd)
        )

    def _handle_clipboard(self, cmd: str) -> bool:
        shortcuts = [
            (("select all",), "ctrl+a", "Selected all."),
            (("cut",), "ctrl+x", "Cut."),
            (("copy",), "ctrl+c", "Copied."),
            (("paste", "pest"), "ctrl+v", "Pasted."),
            (("undo",), "ctrl+z", "Undo."),
            (("redo",), "ctrl+y", "Redo."),
            (("save",), "ctrl+s", "Saved."),
            (("print",), "ctrl+p", "Opening print dialog."),
            (("find",), "ctrl+f", "Find opened."),
            (("new tab",), "ctrl+t", "New tab."),
            (("close tab",), "ctrl+w", "Tab closed."),
            (("reopen tab",), "ctrl+shift+t", "Reopened last tab."),
            (("refresh", "reload"), "f5", "Refreshed."),
            (("desktop", "show desktop", "minimize all", "minimise all"), "win+d", "Desktop."),
        ]
        for phrases, hotkey, response in shortcuts:
            if any(phrase in cmd for phrase in phrases):
                self._press_hotkey(hotkey)
                self.speak(response)
                return True
        if "close" in cmd and "tab" not in cmd and "all" not in cmd:
            self._press_hotkey("alt+f4")
            self.speak("Window closed.")
            return True
        return False

    def _handle_media_and_system(self, cmd: str) -> bool:
        if "volume" in cmd:
            self._volume(cmd)
            return True
        if "brightness" in cmd:
            self._brightness(cmd)
            return True
        if any(word in cmd for word in ("play", "pause", "next", "previous", "prev")):
            if "next" in cmd:
                self._press_key("nexttrack")
            elif "previous" in cmd or "prev" in cmd:
                self._press_key("prevtrack")
            else:
                self._press_key("playpause")
            self.speak("Done.")
            return True
        if "lock" in cmd:
            ctypes.windll.user32.LockWorkStation()
            self.speak("PC locked.")
            return True
        if "close all" in cmd or "all windows close" in cmd:
            self._close_visible_windows()
            return True
        if "shutdown" in cmd:
            self.ui("Shutting down...", "#ff453a")
            self.speak("Shutting down PC.")
            subprocess.Popen("shutdown /s /t 10", shell=True)
            return True
        return False

    def _handle_web(self, cmd: str) -> bool:
        search_platforms = {
            "youtube": ("YouTube", "https://www.youtube.com/results?search_query={query}"),
            "yt": ("YouTube", "https://www.youtube.com/results?search_query={query}"),
            "google": ("Google", "https://www.google.com/search?q={query}"),
            "wikipedia": ("Wikipedia", "https://en.wikipedia.org/wiki/Special:Search?search={query}"),
            "wiki": ("Wikipedia", "https://en.wikipedia.org/wiki/Special:Search?search={query}"),
            "spotify": ("Spotify", "https://open.spotify.com/search/{query}"),
            "reddit": ("Reddit", "https://www.reddit.com/search/?q={query}"),
            "github": ("GitHub", "https://github.com/search?q={query}"),
            "amazon": ("Amazon", "https://www.amazon.com/s?k={query}"),
            "flipkart": ("Flipkart", "https://www.flipkart.com/search?q={query}"),
            "maps": ("Maps", "https://www.google.com/maps/search/{query}"),
            "instagram": ("Instagram", "https://www.instagram.com/explore/tags/{query}/"),
            "x": ("X", "https://twitter.com/search?q={query}"),
            "twitter": ("X", "https://twitter.com/search?q={query}"),
            "stackoverflow": ("Stack Overflow", "https://stackoverflow.com/search?q={query}"),
            "linkedin": ("LinkedIn", "https://www.linkedin.com/search/results/all/?keywords={query}"),
            "netflix": ("Netflix", "https://www.netflix.com/search?q={query}"),
        }
        if "search" in cmd:
            query = cmd.replace("search", "", 1).strip()
            for key, (name, template) in sorted(search_platforms.items(), key=lambda item: len(item[0]), reverse=True):
                markers = (f" on {key}", f" {key}")
                if any(marker in f" {query}" for marker in markers):
                    query = query.replace(f"on {key}", "").replace(key, "").strip()
                    if query:
                        self._open_url(template.format(query=quote_plus(query)))
                        self.ui(f"{name} search", "#0a84ff")
                        self.speak(f"Searching {name} for {query}.")
                        return True
            if query:
                self._open_url(f"https://www.google.com/search?q={quote_plus(query)}")
                self.ui("Google search", "#0a84ff")
                self.speak(f"Searching Google for {query}.")
                return True

        shortcuts = {
            "whatsapp": "https://web.whatsapp.com",
            "youtube": "https://www.youtube.com",
            "spotify": "https://open.spotify.com",
            "gmail": "https://mail.google.com",
            "mail": "https://mail.google.com",
            "email": "https://mail.google.com",
            "discord": "https://discord.com/app",
            "gemini": "https://gemini.google.com",
            "github": "https://github.com",
            "chatgpt": "https://chatgpt.com",
        }
        for key, url in shortcuts.items():
            if key in cmd and any(trigger in cmd for trigger in ("open", "start", "launch", key)):
                self._open_url(url)
                self.ui(f"Opening {key}", "#0a84ff")
                self.speak(f"Opening {key}.")
                return True
        if any(word in cmd for word in ("song", "music", "gana", "sunflower")):
            self._open_url("https://open.spotify.com/search/sunflower")
            self.ui("Opening Spotify", "#32d74b")
            self.speak("Opening music.")
            return True
        return False

    def _handle_app_launch(self, cmd: str) -> bool:
        for name, target in sorted(self.apps.items(), key=lambda item: len(item[0]), reverse=True):
            if name in cmd and any(trigger in cmd for trigger in ("open", "start", "launch", name)):
                self._launch(target)
                self.ui(f"Opening {name}", "#32d74b")
                self.speak(f"Opening {name}.")
                return True
        if any(trigger in cmd for trigger in ("open", "start", "launch")):
            target = re.sub(r"\b(open|start|launch)\b", "", cmd).strip()
            if len(target) > 2:
                self._open_with_start_menu(target)
                self.ui(f"Launching {target}", "#0a84ff")
                self.speak(f"Searching for {target}.")
                return True
        return False

    def execute_action(self, action_type: str, value: str) -> None:
        action = action_type.upper().strip()
        value = (value or "").strip()
        if action == "KEY":
            self._press_hotkey(value)
        elif action == "TYPE":
            self._type_text(value)
        elif action == "DELAY":
            time.sleep(max(0, int(value or "500")) / 1000.0)
        elif action == "APP":
            self._launch(self.apps.get(value.lower(), value))
        elif action == "SEARCH":
            self._open_url(f"https://www.google.com/search?q={quote_plus(value)}")
        elif action == "OPEN":
            self._open_url(value)
        elif action == "VOLUME":
            self._volume(f"volume {value}")
        elif action == "BRIGHTNESS":
            self._brightness(f"brightness {value}")
        elif action == "LOCK":
            ctypes.windll.user32.LockWorkStation()
        elif action == "PLAY":
            self._press_key("playpause")
        elif action == "NEXT":
            self._press_key("nexttrack")
        elif action == "PREV":
            self._press_key("prevtrack")
        elif action == "CLICK":
            self._mouse("click")
        elif action == "RIGHT_CLICK":
            self._mouse("right")
        elif action == "DOUBLE_CLICK":
            self._mouse("double")
        elif action == "MOVE":
            self._move_mouse(value)
        elif action == "SCROLL":
            self._scroll(value)

    def _press_hotkey(self, hotkey: str) -> None:
        try:
            import keyboard

            keyboard.press_and_release(hotkey)
        except Exception:
            import pyautogui

            keys = [key.strip() for key in hotkey.split("+") if key.strip()]
            pyautogui.hotkey(*keys)

    def _press_key(self, key: str) -> None:
        import pyautogui

        pyautogui.press(key)

    def _type_text(self, text: str) -> None:
        import pyautogui

        pyautogui.write(text, interval=0.025)

    def _mouse(self, mode: str) -> None:
        import pyautogui

        if mode == "right":
            pyautogui.rightClick()
        elif mode == "double":
            pyautogui.doubleClick()
        else:
            pyautogui.click()

    def _move_mouse(self, value: str) -> None:
        import pyautogui

        coords = [int(part.strip()) for part in value.split(",")]
        if len(coords) == 2:
            pyautogui.moveTo(coords[0], coords[1], duration=0.2)

    def _scroll(self, value: str) -> None:
        import pyautogui

        pyautogui.scroll(int(value))

    def _volume(self, cmd: str) -> None:
        if any(word in cmd for word in ("mute", "min", "zero", "0")):
            for _ in range(50):
                self._press_key("volumedown")
            self.speak("Volume zero.")
            return
        if any(word in cmd for word in ("max", "full", "100")):
            for _ in range(50):
                self._press_key("volumeup")
            self.speak("Volume full.")
            return
        number = re.search(r"\d+", cmd)
        if number:
            target = max(0, min(100, int(number.group(0))))
            for _ in range(50):
                self._press_key("volumedown")
            for _ in range(target // 2):
                self._press_key("volumeup")
            self.speak(f"Volume {target} percent.")
            return
        steps = 10
        if any(word in cmd for word in ("down", "low", "kam")):
            for _ in range(steps):
                self._press_key("volumedown")
            self.speak("Volume down.")
        else:
            for _ in range(steps):
                self._press_key("volumeup")
            self.speak("Volume up.")

    def _brightness(self, cmd: str) -> None:
        number = re.search(r"\d+", cmd)
        target = int(number.group(0)) if number else 50
        if any(word in cmd for word in ("low", "kam")):
            target = 20
        if any(word in cmd for word in ("high", "max", "jyada")):
            target = 100
        target = max(0, min(100, target))
        ps = f"(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1,{target})"
        subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True)
        self.speak(f"Brightness {target} percent.")

    def _launch(self, target: str) -> None:
        if target.endswith(":"):
            subprocess.Popen(["cmd", "/c", "start", "", target], shell=False)
        else:
            subprocess.Popen(target, shell=True)

    def _open_with_start_menu(self, target: str) -> None:
        import pyautogui

        pyautogui.press("win")
        time.sleep(0.4)
        pyautogui.write(target, interval=0.04)
        time.sleep(0.3)
        pyautogui.press("enter")

    def _open_url(self, url: str) -> None:
        webbrowser.open(url)

    def _close_visible_windows(self) -> None:
        my_pid = os.getpid()
        script = (
            "Get-Process | "
            f"Where-Object {{ $_.Id -ne {my_pid} -and $_.MainWindowTitle -ne '' }} | "
            "Stop-Process -Force"
        )
        subprocess.run(["powershell", "-NoProfile", "-Command", script], capture_output=True, text=True)
        self.speak("All visible windows closed.")


class NeoAssistantPro:
    def __init__(self) -> None:
        logger.info("Starting NeoAssistant Pro")
        self.tts_queue: queue.Queue[str] = queue.Queue()
        self.ui_queue: queue.Queue[tuple[str, str]] = queue.Queue()
        self.is_muted = False
        self.is_sleeping = False
        self.active_session_active = False
        self.session_expiry_time = 0.0
        self._collapse_timer = None
        self.async_loop = None

        self.ui = UIManager(
            on_command=self._handle_text_command,
            on_toggle_mute=self._handle_mute,
            on_toggle_hide=self._handle_hide,
        )
        self.scheduler = TaskScheduler(ui_update_callback=self._queue_ui_update)
        self.controls = PCControls(self._speak, self._queue_ui_update)
        self.ai = AIAssistant()
        self.screen_capture = ScreenCapture()
        self.ai.screen_capture = self.screen_capture
        self.voice_listener = VoiceListener(
            on_command_callback=self._handle_text_command,
            on_listening_state_change=self._handle_listening_state_change,
        )

    def _queue_ui_update(self, text: str, color: str = "#ffffff") -> None:
        self.ui_queue.put((text, color))

    def _process_ui_queue(self) -> None:
        try:
            while True:
                text, color = self.ui_queue.get_nowait()
                self.ui.update_status(text, color)
        except queue.Empty:
            pass
        self.ui.root.after(100, self._process_ui_queue)

    def _handle_mute(self, is_muted: bool) -> None:
        self.is_muted = is_muted

    def _handle_hide(self) -> None:
        pass

    def _speak(self, text: str) -> None:
        if text and not self.is_muted and not self.is_sleeping:
            self.tts_queue.put(text)

    def _tts_worker(self) -> None:
        voice = os.getenv("EDGE_TTS_VOICE", "en-US-JennyNeural")
        fallback_engine = None
        try:
            import pyttsx3

            fallback_engine = pyttsx3.init()
            fallback_engine.setProperty("rate", 190)
        except Exception as exc:
            logger.info("pyttsx3 fallback unavailable: %s", exc)

        while True:
            try:
                text = self.tts_queue.get(timeout=0.5)
            except queue.Empty:
                continue
            try:
                self._speak_with_edge(text, voice)
            except Exception as exc:
                logger.warning("Edge TTS failed: %s", exc)
                if fallback_engine:
                    try:
                        fallback_engine.say(text)
                        fallback_engine.runAndWait()
                    except Exception as fallback_exc:
                        logger.warning("pyttsx3 failed: %s", fallback_exc)
            finally:
                if not self.is_sleeping:
                    self.ui.root.after(0, self._enable_conversational_followup)

    def _speak_with_edge(self, text: str, voice: str) -> None:
        import edge_tts

        temp_path = Path(tempfile.gettempdir()) / f"slappy_tts_{int(time.time() * 1000)}.mp3"

        async def save_speech() -> None:
            communicate = edge_tts.Communicate(text, voice)
            await communicate.save(str(temp_path))

        asyncio.run(save_speech())
        self._play_mp3(str(temp_path))
        try:
            temp_path.unlink(missing_ok=True)
        except Exception:
            pass

    def _play_mp3(self, path: str) -> None:
        winmm = ctypes.windll.winmm

        def send(command: str) -> int:
            return winmm.mciSendStringW(command, None, 0, None)

        alias = f"speech_{int(time.time() * 1000)}"
        send(f"open \"{path}\" type mpegvideo alias {alias}")
        send(f"play {alias} wait")
        send(f"close {alias}")

    def _handle_listening_state_change(self, is_listening: bool) -> None:
        if self.active_session_active:
            self.ui.set_listening(True, active_mode=True)
        else:
            self.ui.set_listening(is_listening)

    def _cancel_collapse_timer(self) -> None:
        if self._collapse_timer:
            try:
                self.ui.root.after_cancel(self._collapse_timer)
            except Exception:
                pass
            self._collapse_timer = None

    def _enable_conversational_followup(self) -> None:
        self._cancel_collapse_timer()
        self.active_session_active = True
        self.session_expiry_time = time.time() + 5.0
        self.ui.set_listening(True, active_mode=True)
        self._collapse_timer = self.ui.root.after(5000, self._disable_conversational_followup)

    def _disable_conversational_followup(self) -> None:
        self.active_session_active = False
        self.session_expiry_time = 0.0
        self._collapse_timer = None
        if self.ui.state != "expanded":
            self.ui.set_listening(False)

    def _cancel_followup_mode(self) -> None:
        self._cancel_collapse_timer()
        self.active_session_active = False
        self.session_expiry_time = 0.0

    def _handle_text_command(self, command: str) -> None:
        command = (command or "").strip()
        if not command:
            return
        logger.info("Command: %s", command)
        cmd_lower = command.lower()

        if any(phrase in cmd_lower for phrase in ("sleep", "so ja", "so jao", "chup", "mat suno")):
            self._cancel_followup_mode()
            self.ui.set_sleeping()
            self.tts_queue.put("Sleep mode on.")
            self.is_sleeping = True
            return

        if self.is_sleeping:
            if any(phrase in cmd_lower for phrase in ("wake", "utho", "hello", "ab suno", "start", "slappy")):
                self.is_sleeping = False
                self.ui.set_idle()
                self._speak("I am awake.")
            return

        in_followup = self.active_session_active and time.time() < self.session_expiry_time
        wake_word, prompt = self._extract_wake_word(command)

        if wake_word or in_followup:
            self._cancel_followup_mode()
            if not prompt:
                self.ui.set_listening(True, active_mode=True)
                self._speak("Yes, I am listening.")
                return
            self.ui.set_processing()
            threading.Thread(target=self._process_ai_command, args=(prompt,), daemon=True).start()
            return

        if self._handle_offline_shortcuts(command):
            return

    def _extract_wake_word(self, command: str) -> tuple[bool, str]:
        words = command.strip().split()
        if not words:
            return False, ""
        first = words[0].lower().strip(" ,.!?:;")
        if first in WAKE_WORDS:
            return True, " ".join(words[1:]).strip()
        return False, command.strip()

    def _handle_offline_shortcuts(self, command: str) -> bool:
        cmd = command.lower()
        if any(phrase in cmd for phrase in ("stop alarm", "dismiss alarm", "alarm stop", "stop sound")):
            self.scheduler.stop_alarm()
            self._speak("Alarm stopped.")
            return True

        if "alarm" in cmd:
            parsed = self._extract_time(cmd)
            if parsed:
                time_str, label = parsed
                self.scheduler.add_alarm(time_str, label or "Alarm")
                self._speak(f"Alarm set for {time_str}.")
                return True

        if "reminder" in cmd or "yaad dilana" in cmd:
            parsed = self._extract_time(cmd)
            if parsed:
                time_str, label = parsed
                label = label.replace("reminder", "").replace("yaad dilana", "").strip() or "Reminder"
                self.scheduler.add_reminder(time_str, label)
                self._speak(f"Reminder set for {time_str}.")
            else:
                self._speak("Please say a time, like 5 pm.")
            return True

        if any(phrase in cmd for phrase in ("time", "samay", "kitne baje")):
            self._speak(f"It is {datetime.now().strftime('%I:%M %p')}.")
            return True

        return self.controls.handle(command)

    def _extract_time(self, text: str) -> tuple[str, str] | None:
        match = re.search(r"(\d{1,2})(?:[: ](\d{2}))?\s*(am|pm|a\.m\.|p\.m\.|baje)?", text)
        if not match:
            return None
        hour = int(match.group(1))
        minute = int(match.group(2) or 0)
        meridiem = (match.group(3) or "").replace(".", "")
        if meridiem in {"pm", "baje"} and hour < 12:
            hour += 12
        if meridiem == "am" and hour == 12:
            hour = 0
        hour %= 24
        minute = max(0, min(59, minute))
        label = text.replace(match.group(0), "").strip(" -:,")
        return f"{hour:02d}:{minute:02d}", label

    def _process_ai_command(self, prompt: str) -> None:
        screenshot_b64 = None
        if self.ai._needs_vision(prompt):
            self._queue_ui_update("Looking at screen", "#0a84ff")
            try:
                screenshot_b64 = self.screen_capture.capture_as_base64()
            except Exception as exc:
                logger.warning("Screen capture failed: %s", exc)
        self._queue_ui_update("Thinking", "#0a84ff")
        response_text, actions = self.ai.query(prompt, screenshot_b64)
        self.ui.display_reply(response_text)
        self._speak(response_text)
        if actions:
            threading.Thread(target=self._execute_actions, args=(actions,), daemon=True).start()

    def _execute_actions(self, actions: list[tuple[str, str]]) -> None:
        for action_type, value in actions:
            try:
                self.controls.execute_action(action_type, value)
                time.sleep(0.25)
            except Exception as exc:
                logger.warning("Action failed [%s:%s]: %s", action_type, value, exc)

    def _asyncio_thread(self) -> None:
        self.async_loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.async_loop)
        self.async_loop.create_task(self.scheduler.start())
        self.async_loop.run_forever()

    def run(self) -> None:
        threading.Thread(target=self._tts_worker, daemon=True).start()
        threading.Thread(target=self._asyncio_thread, daemon=True).start()
        self.voice_listener.start_listening()
        self.ui.root.after(100, self._process_ui_queue)
        self._queue_ui_update("Slappy Pro Online", "#32d74b")
        self._speak(os.getenv("STARTUP_GREETING", "Slappy Assistant Pro is ready."))
        try:
            self.ui.run()
        finally:
            self.scheduler.stop()
            if self.async_loop:
                self.async_loop.call_soon_threadsafe(self.async_loop.stop)
            self.ui.cleanup()


if __name__ == "__main__":
    try:
        NeoAssistantPro().run()
    except Exception as exc:
        print(f"Critical launch error: {exc}", file=sys.stderr)
        traceback.print_exc()
        input("Press Enter to close...")
