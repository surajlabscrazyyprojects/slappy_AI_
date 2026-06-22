import os

# Base directory
BASE_DIR = os.getcwd()

def create_file(filepath, content):
    full_path = os.path.join(BASE_DIR, filepath)
    os.makedirs(os.path.dirname(full_path), exist_ok=True)
    with open(full_path, 'w', encoding='utf-8') as f:
        f.write(content)
    print(f"[✅] Created: {filepath}")

print("🚀 Generating NeoAssistant Pro Project Structure...")

# 1. requirements.txt
create_file("requirements.txt", """customtkinter>=5.2.0
keyboard>=0.13.5
pywin32>=306; sys_platform == 'win32'
playwright>=1.40.0
cryptography>=41.0.0
aiofiles>=23.2.0
pyttsx3>=2.90
""")

# 2. utils/__init__.py
create_file("utils/__init__.py", """__version__ = "1.0.0"
""")

# 3. utils/logger.py
create_file("utils/logger.py", """import logging
from logging.handlers import RotatingFileHandler
import os

def setup_logger(name: str, log_file: str = "neo_assistant.log", level=logging.INFO):
    os.makedirs("logs", exist_ok=True)
    log_path = os.path.join("logs", log_file)
    logger = logging.getLogger(name)
    logger.setLevel(level)
    if not logger.handlers:
        f_handler = RotatingFileHandler(log_path, maxBytes=5*1024*1024, backupCount=3)
        f_format = logging.Formatter('%(asctime)s | %(levelname)s | %(module)s | %(message)s')
        f_handler.setFormatter(f_format)
        c_handler = logging.StreamHandler()
        c_format = logging.Formatter('%(levelname)s: %(message)s')
        c_handler.setFormatter(c_format)
        logger.addHandler(f_handler)
        logger.addHandler(c_handler)
    return logger

logger = setup_logger("NeoAssistant")
""")

# 4. core/__init__.py
create_file("core/__init__.py", """__version__ = "1.0.0"
""")

# 5. core/vault.py
create_file("core/vault.py", """import os
import json
import base64
import logging
from cryptography.fernet import Fernet

try:
    import win32crypt
    HAS_DPAPI = True
except ImportError:
    HAS_DPAPI = False

logger = logging.getLogger("NeoAssistant")

class SecureVault:
    def __init__(self, vault_file: str = "vault.dat"):
        self.vault_file = vault_file
        self.key = self._get_or_create_key()
        self.cipher = Fernet(self.key)
        self.data = self._load()

    def _get_or_create_key(self) -> bytes:
        if HAS_DPAPI:
            try:
                dummy = b"NeoAssistantMasterKeySeed"
                encrypted_blob = win32crypt.CryptProtectData(dummy, "NeoVaultKey", None, None, None, 0)
                import hashlib
                key_seed = hashlib.sha256(encrypted_blob).digest()
                return base64.urlsafe_b64encode(key_seed)
            except Exception as e:
                logger.warning(f"DPAPI failed, falling back: {e}")
        
        key_file = "vault.key"
        if os.path.exists(key_file):
            with open(key_file, "rb") as f:
                return f.read()
        else:
            key = Fernet.generate_key()
            with open(key_file, "wb") as f:
                f.write(key)
            return key

    def _load(self) -> dict:
        if not os.path.exists(self.vault_file):
            return {}
        try:
            with open(self.vault_file, "rb") as f:
                encrypted_data = f.read()
            decrypted = self.cipher.decrypt(encrypted_data)
            return json.loads(decrypted.decode('utf-8'))
        except Exception as e:
            logger.error(f"Vault decryption failed: {e}")
            return {}

    def _save(self):
        try:
            encrypted_data = self.cipher.encrypt(json.dumps(self.data).encode('utf-8'))
            with open(self.vault_file, "wb") as f:
                f.write(encrypted_data)
        except Exception as e:
            logger.error(f"Vault save failed: {e}")

    def set(self, key: str, value: str):
        self.data[key] = value
        self._save()

    def get(self, key: str, default: str = None) -> str:
        return self.data.get(key, default)
""")

# 6. core/scheduler.py
create_file("core/scheduler.py", """import asyncio
import logging
from datetime import datetime
from typing import Callable, Dict

logger = logging.getLogger("NeoAssistant")

class TaskScheduler:
    def __init__(self, ui_update_callback: Callable):
        self.ui_update = ui_update_callback
        self.reminders: Dict[str, str] = {}
        self._running = False

    def add_reminder(self, time_str: str, task: str):
        self.reminders[time_str] = task
        logger.info(f"Reminder set: {time_str} - {task}")

    async def start(self):
        self._running = True
        logger.info("Scheduler started.")
        while self._running:
            now = datetime.now().strftime("%H:%M")
            if now in self.reminders:
                task = self.reminders.pop(now)
                logger.info(f"TRIGGERING REMINDER: {task}")
                self.ui_update(f"🔔 Reminder: {task}", color="#ef4444")
            await asyncio.sleep(30)

    def stop(self):
        self._running = False
""")

# 7. ui/__init__.py
create_file("ui/__init__.py", """__version__ = "1.0.0"
""")

# 8. ui/ui_manager.py
create_file("ui/ui_manager.py", """import customtkinter as ctk
import logging
from typing import Callable

logger = logging.getLogger("NeoAssistant")

class UIManager:
    def __init__(self, on_command: Callable, on_toggle_mute: Callable, on_toggle_hide: Callable):
        self.on_command = on_command
        self.on_toggle_mute = on_toggle_mute
        self.on_toggle_hide = on_toggle_hide
        
        self.root = ctk.CTk()
        self.root.title("Neo Assistant Pro")
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.attributes("-alpha", 0.95)
        self.root.config(bg="system")
        
        self.width, self.height = 280, 60
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.root.geometry(f"{self.width}x{self.height}+{sw-320}+{sh-160}")

        self._build_ui()
        self._is_muted = False

    def _build_ui(self):
        self.main_frame = ctk.CTkFrame(self.root, fg_color="#1e293b", corner_radius=14, border_width=1, border_color="#334155")
        self.main_frame.pack(fill="both", expand=True, padx=2, pady=2)
        
        self.main_frame.bind("<Button-1>", self._start_move)
        self.main_frame.bind("<B1-Motion>", self._do_move)
        self.root.bind("<Button-1>", self._start_move)
        self.root.bind("<B1-Motion>", self._do_move)

        self.status_var = ctk.StringVar(value="✨ Ready")
        self.status_label = ctk.CTkLabel(self.main_frame, textvariable=self.status_var, font=("Segoe UI", 11, "bold"), text_color="#f8fafc", anchor="w")
        self.status_label.place(x=16, rely=0.5, anchor="w")

        self.mute_btn = ctk.CTkButton(self.main_frame, text="🔊", width=30, height=30, font=("Segoe UI", 12), fg_color="transparent", text_color="#94a3b8", hover_color="#334155", command=self._handle_mute)
        self.mute_btn.place(x=self.width - 90, rely=0.5, anchor="center")

        self.hide_btn = ctk.CTkButton(self.main_frame, text="🕶", width=30, height=30, font=("Segoe UI", 12), fg_color="transparent", text_color="#94a3b8", hover_color="#334155", command=self._handle_hide)
        self.hide_btn.place(x=self.width - 50, rely=0.5, anchor="center")

        self.cmd_var = ctk.StringVar()
        self.cmd_entry = ctk.CTkEntry(self.main_frame, textvariable=self.cmd_var, width=180, height=30, font=("Segoe UI", 11), fg_color="#0f172a", border_width=0, placeholder_text="Type command...")
        self.cmd_entry.bind("<Return>", lambda e: self._submit_cmd())
        self.cmd_entry.bind("<Escape>", lambda e: self.cmd_entry.place_forget())
        self.cmd_entry.place_forget()
        self.main_frame.bind("<Button-1>", lambda e: self._open_cmd_entry())

    def _start_move(self, event):
        self.x = event.x
        self.y = event.y

    def _do_move(self, event):
        x = self.root.winfo_x() + (event.x - self.x)
        y = self.root.winfo_y() + (event.y - self.y)
        self.root.geometry(f"+{x}+{y}")

    def _open_cmd_entry(self):
        self.cmd_entry.place(x=16, rely=0.5, anchor="w")
        self.cmd_entry.focus()
        self.cmd_var.set("")

    def _submit_cmd(self):
        cmd = self.cmd_var.get().strip()
        if cmd:
            self.on_command(cmd)
        self.cmd_entry.place_forget()
        self.update_status("✨ Processing...")

    def _handle_mute(self):
        self._is_muted = not self._is_muted
        self.mute_btn.configure(text="🔇" if self._is_muted else "🔊")
        self.on_toggle_mute(self._is_muted)

    def _handle_hide(self):
        self.on_toggle_hide()

    def update_status(self, text: str, color: str = "#f8fafc"):
        self.status_var.set(text)
        self.status_label.configure(text_color=color)

    def run(self):
        self.root.mainloop()
""")

# 9. automation/__init__.py
create_file("automation/__init__.py", """__version__ = "1.0.0"
""")

# 10. automation/web_automator.py
create_file("automation/web_automator.py", """import asyncio
import logging
from playwright.async_api import async_playwright, Browser, BrowserContext, Page

logger = logging.getLogger("NeoAssistant")

class WebAutomator:
    def __init__(self):
        self.playwright = None
        self.browser: Browser = None
        self.context: BrowserContext = None
        self.page: Page = None
        self._is_initialized = False

    async def start(self):
        if self._is_initialized:
            return
        logger.info("Initializing Playwright...")
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(
            channel="chrome",  
            headless=True, 
            args=["--disable-blink-features=AutomationControlled", "--no-sandbox"]
        )
        self.context = await self.browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        )
        self._is_initialized = True
        logger.info("Playwright ready.")

    async def stop(self):
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
        self._is_initialized = False

    async def search_youtube(self, query: str) -> str:
        if not self._is_initialized:
            await self.start()
        self.page = await self.context.new_page()
        try:
            url = f"https://www.youtube.com/results?search_query={query.replace(' ', '+')}"
            await self.page.goto(url, wait_until="networkidle")
            selectors = ["ytd-video-renderer #video-title", "a#video-title", "h3 a"]
            title = "No results found"
            for selector in selectors:
                try:
                    element = await self.page.wait_for_selector(selector, timeout=3000)
                    if element:
                        title = await element.inner_text()
                        break
                except Exception:
                    continue
            await self.page.close()
            return title.strip()
        except Exception as e:
            logger.error(f"YouTube scrape failed: {e}")
            if self.page:
                await self.page.close()
            return "Error fetching YouTube results."

    async def get_wikipedia_summary(self, topic: str) -> str:
        if not self._is_initialized:
            await self.start()
        self.page = await self.context.new_page()
        try:
            url = f"https://en.wikipedia.org/wiki/{topic.replace(' ', '_')}"
            await self.page.goto(url, wait_until="networkidle")
            paragraph = await self.page.eval_on_selector("p", "el => el.textContent")
            await self.page.close()
            return paragraph.strip()
        except Exception as e:
            logger.error(f"Wikipedia scrape failed: {e}")
            if self.page:
                await self.page.close()
            return "Could not find Wikipedia summary."
""")

# 11. automation/system_controller.py
create_file("automation/system_controller.py", """import keyboard
import pyautogui
import subprocess
import ctypes
import webbrowser
import os
import re
import logging

logger = logging.getLogger("NeoAssistant")

class SystemController:
    def __init__(self, tts_callback, ui_callback):
        self.tts = tts_callback
        self.ui = ui_callback
        self.apps = {
            "chrome": "C:\\\\Program Files\\\\Google\\\\Chrome\\\\Application\\\\chrome.exe",
            "notepad": "notepad",
            "excel": "excel",
            "powerpoint": "powerpnt",
            "word": "winword",
            "blender": "C:\\\\Program Files\\\\Blender Foundation\\\\Blender 4.2\\\\blender-launcher.exe",
            "calculator": "calc",
            "discord": "discord",
            "vs code": "code",
            "file": "explorer.exe",
            "project": "D:\\\\CODING\\\\HTML",
            "paint": "mspaint",
            "store": "wsreset.exe",
            "outlook": "outlook.exe",
            "camera": "start microsoft.windows.camera:",
            "photos": "start ms-photos:",
        }

    def handle(self, cmd: str) -> bool:
        cmd_lower = cmd.lower()
        if "volume" in cmd_lower:
            return self._adjust_volume(cmd_lower)
        if "brightness" in cmd_lower:
            return self._adjust_brightness(cmd_lower)
        if any(x in cmd_lower for x in ["play", "pause", "stop"]):
            pyautogui.press("playpause")
            self.tts("Done.")
            return True
        if "lock" in cmd_lower:
            ctypes.windll.user32.LockWorkStation()
            self.tts("PC lock kar diya.")
            return True
        if any(x in cmd_lower for x in ["sab close", "sare window close", "close all"]):
            return self._close_all_windows()
        if self._handle_web_shortcuts(cmd_lower):
            return True
        for key, path in self.apps.items():
            if key in cmd_lower:
                self.tts(f"Opening {key}.")
                self.ui(f"🚀 Opening {key}...", "#22c55e")
                try:
                    subprocess.Popen(path, shell=True)
                except Exception as e:
                    logger.error(f"Failed to open {key}: {e}")
                return True
        if "refresh" in cmd_lower or "fresh" in cmd_lower:
            keyboard.press_and_release('f5')
            return True
        if any(x in cmd_lower for x in ["minimise", "desktop", "show desktop"]):
            keyboard.press_and_release('win+d')
            return True
        if "close" in cmd_lower and "all" not in cmd_lower:
            keyboard.press_and_release('alt+f4')
            return True
        if "copy" in cmd_lower:
            keyboard.press_and_release('ctrl+c')
            self.tts("Copy ho gaya.")
            return True
        if "paste" in cmd_lower or "pest" in cmd_lower:
            keyboard.press_and_release('ctrl+v')
            self.tts("Paste kar diya!")
            return True
        return False

    def _adjust_volume(self, cmd: str) -> bool:
        try:
            if "max" in cmd or "full" in cmd:
                for _ in range(50): keyboard.press_and_release('volume up')
                self.tts("Volume full kar diya.")
            elif "min" in cmd or "mute" in cmd or "zero" in cmd:
                for _ in range(50): keyboard.press_and_release('volume down')
                self.tts("Volume zero kar diya.")
            elif "percent" in cmd or "%" in cmd or any(i.isdigit() for i in cmd):
                nums = re.findall(r'\\d+', cmd)
                if nums:
                    target = int(nums[0])
                    self.tts(f"Volume {target} percent kar rahi hoon.")
                    for _ in range(50): keyboard.press_and_release('volume down')
                    for _ in range(target // 2): keyboard.press_and_release('volume up')
            elif "kam" in cmd or "down" in cmd or "low" in cmd:
                for _ in range(10): keyboard.press_and_release('volume down')
                self.tts("Volume kam kar diya.")
            elif "jyada" in cmd or "badhao" in cmd or "up" in cmd or "high" in cmd:
                for _ in range(10): keyboard.press_and_release('volume up')
                self.tts("Volume badha diya.")
            return True
        except Exception as e:
            logger.error(f"Volume control failed: {e}")
            return False

    def _adjust_brightness(self, cmd: str) -> bool:
        try:
            nums = re.findall(r'\\d+', cmd)
            target = int(nums[0]) if nums else 50
            if "kam" in cmd or "low" in cmd: target = 20
            if "jyada" in cmd or "max" in cmd or "high" in cmd: target = 100
            self.tts(f"Brightness {target} percent.")
            ps_cmd = f"(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods).WmiSetBrightness(1,{target})"
            subprocess.run(f"powershell {ps_cmd}", shell=True, capture_output=True)
            return True
        except Exception as e:
            logger.error(f"Brightness control failed: {e}")
            return False

    def _handle_web_shortcuts(self, cmd: str) -> bool:
        links = {
            "whatsapp": ("Opening WhatsApp Web... 🟢", "https://web.whatsapp.com"),
            "youtube": ("Opening YouTube... 🔴", "https://www.youtube.com"),
            "discord": ("Opening Discord... 👾", "https://www.discord.com"),
            "gemini": ("Opening Gemini... 👾", "https://gemini.google.com"),
            "gmail": ("Opening Gmail... 📧", "https://mail.google.com/mail/u/0/#inbox"),
            "study": ("Opening study channel... 📚", "https://www.youtube.com/@LearnandShareeducation"),
            "spotify": ("Opening Spotify... 🎶", "https://open.spotify.com/"),
        }
        if "ja raha hun" in cmd or "shutdown" in cmd:
            self.ui("Bye-bye! Shutting down... 💤", "#ef4444")
            self.tts("Shutting down PC.")
            os.system("shutdown /s /t 10")
            return True
        if "maths" in cmd and "chapter" in cmd or "papa" in cmd:
            self.ui("Opening maths chapter two... 📐", "#3b82f6")
            webbrowser.open("https://www.youtube.com/watch?v=qF5HleNOjRA")
            return True
        if any(x in cmd for x in ["song", "music", "gana", "sunflower", "cool song", "spider man"]):
            self.ui("Spotify opening... 🎶", "#22c55e")
            webbrowser.open("https://open.spotify.com/search/sunflower")
            return True
        for key, (msg, url) in links.items():
            if key in cmd:
                self.ui(msg, "#3b82f6")
                webbrowser.open(url)
                return True
        return False

    def _close_all_windows(self) -> bool:
        try:
            self.tts("Sab kuch band kar rahi hoon.")
            self.ui("Closing all windows... 🧹", "#ef4444")
            my_pid = os.getpid()
            ps_script = f'Get-Process | Where-Object {{ $_.Id -ne {my_pid} -and $_.MainWindowTitle -ne \\'\\' }} | Stop-Process -Force'
            subprocess.run(f'powershell "{ps_script}"', shell=True, capture_output=True)
            self.tts("Done! Sirf main bachi hoon.")
            return True
        except Exception as e:
            logger.error(f"Close all failed: {e}")
            return False
""")

# 12. install_dependencies.py
create_file("install_dependencies.py", """import os
import sys
import zipfile
import urllib.request
import subprocess

def download_ffmpeg():
    print("[*] Checking FFmpeg...")
    bin_dir = os.path.join(os.getcwd(), "bin", "ffmpeg")
    exe_path = os.path.join(bin_dir, "ffmpeg.exe")
    if os.path.exists(exe_path):
        print("[+] FFmpeg already installed.")
        return
    print("[*] Downloading portable FFmpeg...")
    os.makedirs(bin_dir, exist_ok=True)
    url = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip"
    zip_path = os.path.join(bin_dir, "ffmpeg.zip")
    try:
        urllib.request.urlretrieve(url, zip_path)
        with zipfile.ZipFile(zip_path, 'r') as zip_ref:
            for file in zip_ref.namelist():
                if file.startswith("ffmpeg-master-latest-win64-gpl/bin/"):
                    zip_ref.extract(file, bin_dir)
        src_bin = os.path.join(bin_dir, "ffmpeg-master-latest-win64-gpl", "bin")
        for item in os.listdir(src_bin):
            os.rename(os.path.join(src_bin, item), os.path.join(bin_dir, item))
        os.remove(zip_path)
        import shutil
        shutil.rmtree(os.path.join(bin_dir, "ffmpeg-master-latest-win64-gpl"))
        print("[+] FFmpeg installed successfully.")
    except Exception as e:
        print(f"[-] FFmpeg download failed: {e}")

def setup_playwright():
    print("[*] Installing Playwright browsers...")
    try:
        subprocess.check_call([sys.executable, "-m", "playwright", "install", "chromium"])
        print("[+] Playwright browsers installed.")
    except Exception as e:
        print(f"[-] Playwright installation failed: {e}")

if __name__ == "__main__":
    print("=== NeoAssistant Pro: Dependency Installer ===")
    download_ffmpeg()
    setup_playwright()
    print("=== Setup Complete ===")
""")

# 13. main.py
create_file("main.py", """import asyncio
import threading
import queue
import logging
import re
import webbrowser
import sys
import traceback
from datetime import datetime

print("[✅ STEP 1] Base imports successful")

try:
    from utils.logger import logger
    from core.vault import SecureVault
    from core.scheduler import TaskScheduler
    from ui.ui_manager import UIManager
    from automation.web_automator import WebAutomator
    from automation.system_controller import SystemController
    print("[✅ STEP 2] Custom modules imported successfully")
except Exception as e:
    print(f"[❌ CRITICAL IMPORT ERROR]: {e}")
    traceback.print_exc()
    input("Press Enter to exit...")
    sys.exit(1)

class NeoAssistantPro:
    def __init__(self):
        print("[✅ STEP 3] Initializing Core Systems...")
        logger.info("Initializing NeoAssistant Pro...")
        self.vault = SecureVault()
        self.web = WebAutomator()
        self.system = SystemController(tts_callback=self._speak, ui_callback=self._queue_ui_update)
        self.tts_queue = queue.Queue()
        self.ui_queue = queue.Queue()
        self.scheduler = TaskScheduler(ui_update_callback=self._queue_ui_update)
        print("[✅ STEP 4] Initializing UI...")
        self.ui = UIManager(
            on_command=self._handle_text_command,
            on_toggle_mute=self._handle_mute,
            on_toggle_hide=self._handle_hide
        )
        self.is_muted = False
        self.is_sleeping = False

    def _queue_ui_update(self, text: str, color: str = "#f8fafc"):
        self.ui_queue.put((text, color))

    def _process_ui_queue(self):
        try:
            while True:
                text, color = self.ui_queue.get_nowait()
                self.ui.update_status(text, color)
        except queue.Empty:
            pass
        self.ui.root.after(100, self._process_ui_queue)

    def _handle_mute(self, is_muted: bool):
        self.is_muted = is_muted
        logger.info(f"Mute toggled: {self.is_muted}")

    def _handle_hide(self):
        current_alpha = self.ui.root.attributes("-alpha")
        new_alpha = 0.1 if current_alpha > 0.5 else 0.95
        self.ui.root.attributes("-alpha", new_alpha)

    def _speak(self, text: str):
        if self.is_muted or self.is_sleeping:
            return
        self.tts_queue.put(text)

    def _tts_worker(self):
        try:
            import pyttsx3
            engine = pyttsx3.init()
            voices = engine.getProperty('voices')
            for voice in voices:
                if "Mark" in voice.name or "David" in voice.name or "Zira" in voice.name:
                    engine.setProperty('voice', voice.id)
                    break
            engine.setProperty('rate', 195)
            while True:
                try:
                    text = self.tts_queue.get(timeout=0.5)
                    if text:
                        logger.info(f"TTS: {text}")
                        engine.say(text)
                        engine.runAndWait()
                except queue.Empty:
                    continue
        except Exception as e:
            logger.error(f"TTS Engine failed to start: {e}")

    def _handle_text_command(self, cmd: str):
        cmd_lower = cmd.lower()
        logger.info(f"Command received: {cmd}")
        if any(x in cmd_lower for x in ["sleep", "so ja", "chup", "mat suno", "so jao"]):
            self.is_sleeping = True
            self._queue_ui_update("😴 Sleeping", "#94a3b8")
            self._speak("Theek hai, sleep mode on.")
            return
        if self.is_sleeping:
            if any(x in cmd_lower for x in ["wake", "utho", "hello", "ab suno", "start"]):
                self.is_sleeping = False
                self._queue_ui_update("✨ Awake", "#3b82f6")
                self._speak("Wapas aa gayi hoon.")
            return
        if self.system.handle(cmd):
            return  
        if "time" in cmd_lower or "samay" in cmd_lower or "kitne baje" in cmd_lower:
            now = datetime.now().strftime("%I:%M %p")
            self._speak(f"Abhi {now} ho rahe hain.")
            return
        if "reminder" in cmd_lower or "yaad dilana" in cmd_lower:
            time_match = re.search(r'(\\d{1,2})[: ]?(\\d{2})?\\s*(pm|am|baje)?', cmd_lower)
            if time_match:
                h, m = int(time_match.group(1)), int(time_match.group(2) or 0)
                meridiem = time_match.group(3)
                if meridiem in ['pm', 'baje'] and h < 12: h += 12
                time_str = f"{h:02d}:{m:02d}"
                task = cmd_lower.replace("reminder", "").replace("yaad dilana", "").replace(time_str, "").strip()
                self.scheduler.add_reminder(time_str, task or "Kaam karne ka samay")
                self._speak(f"Reminder set for {time_str}.")
            else:
                self._speak("Please specify a time, like '5 pm'.")
            return
        if "youtube" in cmd_lower and "search" in cmd_lower:
            query = cmd_lower.replace("youtube", "").replace("search", "").strip()
            self._queue_ui_update("🔍 Searching YouTube...", "#ef4444")
            asyncio.run_coroutine_threadsafe(self._scrape_youtube(query), self.async_loop)
            return
        if "wikipedia" in cmd_lower or "wiki" in cmd_lower:
            topic = cmd_lower.replace("wikipedia", "").replace("wiki", "").replace("search", "").strip()
            self._queue_ui_update("📚 Fetching Wikipedia...", "#3b82f6")
            asyncio.run_coroutine_threadsafe(self._scrape_wiki(topic), self.async_loop)
            return
        if "search" in cmd_lower or "google" in cmd_lower:
            query = cmd_lower.replace("search", "").replace("google", "").strip()
            if query:
                self._queue_ui_update("🔍 Searching Google...", "#3b82f6")
                webbrowser.open(f"https://www.google.com/search?q={query.replace(' ', '+')}")
                self._speak(f"Searching Google for {query}.")
                return
        self._queue_ui_update(f"❓ Heard: {cmd[:20]}...", "#f59e0b")
        self._speak("Command recognized, but no specific action mapped yet.")

    async def _scrape_youtube(self, query: str):
        result = await self.web.search_youtube(query)
        self._queue_ui_update(f"▶️ {result[:30]}...", "#ef4444")
        self._speak(f"Top result is {result}")

    async def _scrape_wiki(self, topic: str):
        result = await self.web.get_wikipedia_summary(topic)
        summary = result[:100] + "..." if len(result) > 100 else result
        self._queue_ui_update("📚 Wiki Ready", "#3b82f6")
        self._speak(f"Wikipedia says: {summary}")

    def _asyncio_thread(self):
        self.async_loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.async_loop)
        self.async_loop.create_task(self.scheduler.start())
        logger.info("Asyncio loop started.")
        self.async_loop.run_forever()

    def run(self):
        print("[✅ STEP 5] Starting background threads...")
        threading.Thread(target=self._tts_worker, daemon=True).start()
        threading.Thread(target=self._asyncio_thread, daemon=True).start()
        self.ui.root.after(100, self._process_ui_queue)
        self._queue_ui_update("✨ Neo Pro Online", "#22c55e")
        self._speak("Suraj, Neo Assistant Pro is ready.")
        print("[✅ STEP 6] UI Mainloop starting. Window should be visible now!")
        try:
            self.ui.run()
        except KeyboardInterrupt:
            logger.info("Shutting down...")
        finally:
            if hasattr(self, 'async_loop'):
                self.async_loop.call_soon_threadsafe(self.async_loop.stop)
            logger.info("NeoAssistant Pro terminated gracefully.")

if __name__ == "__main__":
    print("🚀 LAUNCHING NEO ASSISTANT PRO...")
    try:
        app = NeoAssistantPro()
        app.run()
    except Exception as e:
        print(f"\\n[💥 CRITICAL LAUNCH ERROR]: {e}")
        traceback.print_exc()
    finally:
        input("\\n✅ Process finished. Press Enter to close terminal...")
""")

print("\n🎉 PROJECT GENERATED SUCCESSFULLY!")
print("Next steps:")
print("1. Run: pip install -r requirements.txt")
print("2. Run: python install_dependencies.py")
print("3. Run: python main.py")