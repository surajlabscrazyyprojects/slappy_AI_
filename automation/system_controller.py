import keyboard
import pyautogui
import subprocess
import ctypes
import webbrowser
import os
import re
import logging
import shutil
import glob

logger = logging.getLogger("NeoAssistant")

class SystemController:
    def __init__(self, tts_callback, ui_callback):
        self.tts = tts_callback
        self.ui = ui_callback
        
        # --- Common app dictionary. Custom paths belong in APP_PATHS_JSON inside .env. ---
        self.apps = {
            "chrome": "chrome",
            "notepad": "notepad",
            "excel": "excel",
            "powerpoint": "powerpnt",
            "word": "winword",
            "blender": "blender",
            "calculator": "calc",
            "discord": "discord",
            "vs code": "code",
            "file": "explorer.exe",
            "paint": "mspaint",
            "sound recorder": "SoundRecorder",
            "store": "wsreset.exe",
            "outlook": "outlook.exe",
            "camera": "start microsoft.windows.camera:",
            "photos": "start ms-photos:",
            # Added common apps
            "spotify": "spotify",
            "steam": "steam",
            "epic games": "EpicGamesLauncher",
            "telegram": "telegram",
            "zoom": "zoom",
            "teams": "ms-teams",
            "vlc": "vlc",
            "obs": "obs64",
            "photoshop": "photoshop",
            "premiere": "premiere pro",
            "after effects": "after effects",
            "figma": "figma",
            "minecraft": "minecraft",
        }

    def handle(self, cmd: str) -> bool:
        cmd_lower = cmd.lower()

        # --- 1. TEXT & EDITOR CONTROLS ---
        if "select all" in cmd_lower:
            keyboard.press_and_release('ctrl+a'); self.tts("Selected all."); return True
        if "cut" in cmd_lower:
            keyboard.press_and_release('ctrl+x'); self.tts("Cut."); return True
        if "copy" in cmd_lower:
            keyboard.press_and_release('ctrl+c'); self.tts("Copy ho gaya."); return True
        if "paste" in cmd_lower or "pest" in cmd_lower:
            keyboard.press_and_release('ctrl+v'); self.tts("Paste kar diya!"); return True
        if "undo" in cmd_lower:
            keyboard.press_and_release('ctrl+z'); self.tts("Undo."); return True
        if "redo" in cmd_lower:
            keyboard.press_and_release('ctrl+y'); self.tts("Redo."); return True
        if "save" in cmd_lower:
            keyboard.press_and_release('ctrl+s'); self.tts("Saved."); return True
        if "print" in cmd_lower:
            keyboard.press_and_release('ctrl+p'); self.tts("Opening print dialog."); return True
        if "find" in cmd_lower:
            keyboard.press_and_release('ctrl+f'); self.tts("Find opened."); return True
        if "new tab" in cmd_lower:
            keyboard.press_and_release('ctrl+t'); self.tts("New tab."); return True
        if "close tab" in cmd_lower:
            keyboard.press_and_release('ctrl+w'); self.tts("Tab closed."); return True
        if "reopen tab" in cmd_lower:
            keyboard.press_and_release('ctrl+shift+t'); self.tts("Reopened last tab."); return True

        # --- 2. SMART FILE MANAGEMENT ---
        if any(x in cmd_lower for x in ["move", "copy", "delete"]):
            return self._handle_file_management(cmd_lower)

        # --- 3. SYSTEM HARDWARE CONTROLS ---
        if "volume" in cmd_lower:
            return self._adjust_volume(cmd_lower)
        if "brightness" in cmd_lower:
            return self._adjust_brightness(cmd_lower)
        if any(x in cmd_lower for x in ["play", "pause", "stop", "next", "previous"]):
            if "next" in cmd_lower: pyautogui.press('nexttrack')
            elif "previous" in cmd_lower: pyautogui.press('prevtrack')
            else: pyautogui.press('playpause')
            self.tts("Done.")
            return True
        if "lock" in cmd_lower:
            ctypes.windll.user32.LockWorkStation()
            self.tts("PC lock kar diya.")
            return True
        if any(x in cmd_lower for x in ["sab close", "sare window close", "close all"]):
            return self._close_all_windows()
        if "refresh" in cmd_lower or "fresh" in cmd_lower or "reload" in cmd_lower:
            keyboard.press_and_release('f5')
            self.tts("Refreshed.")
            return True
        if any(x in cmd_lower for x in ["minimise", "desktop", "show desktop"]):
            keyboard.press_and_release('win+d')
            self.tts("Desktop.")
            return True
        if "close" in cmd_lower and "all" not in cmd_lower and "tab" not in cmd_lower:
            keyboard.press_and_release('alt+f4')
            self.tts("Window closed.")
            return True

        # --- 4. WEB SHORTCUTS & SPECIFIC TRIGGERS ---
        if self._handle_web_shortcuts(cmd_lower):
            return True

        # --- 5. SPECIFIC APP LAUNCHER ---
        for key, path in self.apps.items():
            if key in cmd_lower:
                self.tts(f"Opening {key}.")
                self.ui(f"🚀 Opening {key}...", "#22c55e")
                try:
                    subprocess.Popen(path, shell=True)
                except Exception as e:
                    logger.error(f"Failed to open {key}: {e}")
                    self.tts(f"{key} open nahi ho raha.")
                return True

        # --- 6. UNIVERSAL APP LAUNCHER (The "Open Anything" Fallback) ---
        if "open" in cmd_lower or "start" in cmd_lower or "launch" in cmd_lower:
            # Extract what to open (remove trigger words)
            target = cmd_lower.replace("open", "").replace("start", "").replace("launch", "").strip()
            if target and len(target) > 2:
                self.tts(f"Searching for {target}...")
                self.ui(f"🔍 Launching: {target}", "#3b82f6")
                try:
                    pyautogui.press('win')
                    pyautogui.sleep(0.5)
                    pyautogui.write(target, interval=0.05)
                    pyautogui.sleep(0.5)
                    pyautogui.press('enter')
                    return True
                except Exception as e:
                    logger.error(f"Universal launch failed: {e}")
                    self.tts("Could not find that app.")
                    return True

        # If nothing matched, return False so main.py can handle it (e.g., reminders, time, AI)
        return False

    def _handle_file_management(self, cmd: str) -> bool:
        try:
            # Extract filename and destination
            dest_match = re.search(r'(to|in)\s+(desktop|documents|downloads|pictures)', cmd)
            if not dest_match:
                return False
            
            destination = dest_match.group(2)
            # Remove the action and destination to get the filename
            filename = cmd.replace("move", "").replace("copy", "").replace("delete", "").replace(f"to {destination}", "").replace(f"in {destination}", "").strip()
            
            if not filename:
                self.tts("Please specify the file name.")
                return True

            # Define search directories
            user_dir = os.path.expanduser("~")
            search_dirs = [
                os.path.join(user_dir, "Downloads"),
                os.path.join(user_dir, "Desktop"),
                os.path.join(user_dir, "Documents"),
                os.path.join(user_dir, "Pictures"),
            ]
            
            dest_dir = os.path.join(user_dir, destination.capitalize() if destination != "downloads" else "Downloads")
            
            found_file = None
            for directory in search_dirs:
                # Search for the file (case-insensitive, partial match)
                matches = glob.glob(os.path.join(directory, f"*{filename}*"), recursive=False)
                if matches:
                    found_file = matches[0]
                    break
            
            if not found_file:
                self.tts(f"Sorry, I could not find {filename} in your common folders.")
                return True

            if "delete" in cmd:
                os.remove(found_file)
                self.tts(f"Deleted {os.path.basename(found_file)}.")
                self.ui(f"🗑️ Deleted: {os.path.basename(found_file)}", "#ef4444")
            elif "move" in cmd:
                shutil.move(found_file, dest_dir)
                self.tts(f"Moved {os.path.basename(found_file)} to {destination}.")
                self.ui(f"📁 Moved to {destination}", "#22c55e")
            elif "copy" in cmd:
                shutil.copy(found_file, dest_dir)
                self.tts(f"Copied {os.path.basename(found_file)} to {destination}.")
                self.ui(f"📋 Copied to {destination}", "#3b82f6")
                
            return True
        except Exception as e:
            logger.error(f"File management failed: {e}")
            self.tts("File operation failed. Check the name.")
            return True

    def _adjust_volume(self, cmd: str) -> bool:
        try:
            if "max" in cmd or "full" in cmd:
                for _ in range(50): keyboard.press_and_release('volume up')
                self.tts("Volume full kar diya.")
            elif "min" in cmd or "mute" in cmd or "zero" in cmd:
                for _ in range(50): keyboard.press_and_release('volume down')
                self.tts("Volume zero kar diya.")
            elif "percent" in cmd or "%" in cmd or any(i.isdigit() for i in cmd):
                nums = re.findall(r'\d+', cmd)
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
            nums = re.findall(r'\d+', cmd)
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
        # --- MULTI-PLATFORM SMART SEARCH ---
        if "search" in cmd:
            cmd_clean = cmd.replace("search", "").strip()
            platforms = {
                "youtube": ("YouTube", "https://www.youtube.com/results?search_query=", "Searching YouTube for"),
                "yt": ("YouTube", "https://www.youtube.com/results?search_query=", "Searching YouTube for"),
                "wikipedia": ("Wikipedia", "https://en.wikipedia.org/wiki/Special:Search?search=", "Searching Wikipedia for"),
                "wiki": ("Wikipedia", "https://en.wikipedia.org/wiki/Special:Search?search=", "Searching Wikipedia for"),
                "twitter": ("Twitter", "https://twitter.com/search?q=", "Searching Twitter for"),
                "x": ("X", "https://twitter.com/search?q=", "Searching X for"),
                "instagram": ("Instagram", "https://www.instagram.com/explore/tags/", "Searching Instagram for"),
                "insta": ("Instagram", "https://www.instagram.com/explore/tags/", "Searching Instagram for"),
                "reddit": ("Reddit", "https://www.reddit.com/search/?q=", "Searching Reddit for"),
                "github": ("GitHub", "https://github.com/search?q=", "Searching GitHub for"),
                "amazon": ("Amazon", "https://www.amazon.com/s?k=", "Searching Amazon for"),
                "flipkart": ("Flipkart", "https://www.flipkart.com/search?q=", "Searching Flipkart for"),
                "spotify": ("Spotify", "https://open.spotify.com/search/", "Searching Spotify for"),
                "maps": ("Google Maps", "https://www.google.com/maps/search/", "Searching Maps for"),
                "google": ("Google", "https://www.google.com/search?q=", "Searching Google for"),
                "duckduckgo": ("DuckDuckGo", "https://duckduckgo.com/?q=", "Searching DuckDuckGo for"),
                "stackoverflow": ("Stack Overflow", "https://stackoverflow.com/search?q=", "Searching Stack Overflow for"),
                "pinterest": ("Pinterest", "https://www.pinterest.com/search/pins/?q=", "Searching Pinterest for"),
                "linkedin": ("LinkedIn", "https://www.linkedin.com/search/results/all/?keywords=", "Searching LinkedIn for"),
                "quora": ("Quora", "https://www.quora.com/search?q=", "Searching Quora for"),
                "netflix": ("Netflix", "https://www.netflix.com/search?q=", "Searching Netflix for"),
            }
            
            detected_platform = None
            for platform_key in sorted(platforms.keys(), key=len, reverse=True):
                if f"on {platform_key}" in cmd_clean or f" {platform_key}" in cmd_clean:
                    detected_platform = platform_key
                    break
            
            if detected_platform:
                p_name, p_url, p_speak = platforms[detected_platform]
                query = cmd_clean.replace(f"on {detected_platform}", "").replace(f" {detected_platform}", "").replace("search", "").strip()
                if query:
                    webbrowser.open(f"{p_url}{query.replace(' ', '+')}")
                    self.ui(f"🔍 {p_name} Search...", "#3b82f6")
                    self.tts(f"{p_speak} {query}")
                    return True
            else:
                # Default Google Search
                query = cmd_clean.replace("search", "").strip()
                if query:
                    webbrowser.open(f"https://www.google.com/search?q={query.replace(' ', '+')}")
                    self.ui("🔍 Google Search...", "#3b82f6")
                    self.tts(f"Searching Google for {query}")
                    return True

        # --- YOUR SPECIFIC WEB TRIGGERS ---
        links = {
            "whatsapp": ("Opening WhatsApp Web... 🟢", "https://web.whatsapp.com"),
            "youtube": ("Opening YouTube... 🔴", "https://www.youtube.com"),
            "discord": ("Opening Discord... 👾", "https://www.discord.com"),
            "gemini": ("Opening Gemini... 👾", "https://gemini.google.com"),
            "gmail": ("Opening Gmail... 📧", "https://mail.google.com/mail/u/0/#inbox"),
            "mail": ("Opening Gmail... 📧", "https://mail.google.com/mail/u/0/#inbox"),
            "email": ("Opening Gmail... 📧", "https://mail.google.com/mail/u/0/#inbox"),
            "study": ("Opening study channel... 📚", "https://www.youtube.com/@LearnandShareeducation"),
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
            ps_script = f'Get-Process | Where-Object {{ $_.Id -ne {my_pid} -and $_.MainWindowTitle -ne \'\' }} | Stop-Process -Force'
            subprocess.run(f'powershell "{ps_script}"', shell=True, capture_output=True)
            self.tts("Done! Sirf main bachi hoon.")
            return True
        except Exception as e:
            logger.error(f"Close all failed: {e}")
            return False
