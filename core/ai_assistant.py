import base64
import ctypes
import datetime as dt
import json
import logging
import os
import re
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Iterable

try:
    from dotenv import load_dotenv
except Exception:  # Keeps the app bootable until python-dotenv is installed.
    def load_dotenv(*_args, **_kwargs):
        return False


logger = logging.getLogger("NeoAssistant")

PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MEMORY_FILE = PROJECT_ROOT / "logs" / "slappy_memory.json"

ACTION_TAG_PATTERN = re.compile(
    r"\[(KEY|TYPE|APP|SEARCH|OPEN|VOLUME|BRIGHTNESS|LOCK|PLAY|NEXT|PREV|DELAY|CLICK|RIGHT_CLICK|DOUBLE_CLICK|MOVE|SCROLL)(?::\s*(.*?))?\]",
    re.IGNORECASE,
)


class SYSTEM_POWER_STATUS(ctypes.Structure):
    _fields_ = [
        ("ACLineStatus", ctypes.c_byte),
        ("BatteryFlag", ctypes.c_byte),
        ("BatteryLifePercent", ctypes.c_byte),
        ("Reserved1", ctypes.c_byte),
        ("BatteryLifeTime", ctypes.c_ulong),
        ("BatteryFullLifeTime", ctypes.c_ulong),
    ]


def _env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def get_battery_info() -> str:
    try:
        status = SYSTEM_POWER_STATUS()
        if ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(status)):
            percent = int(status.BatteryLifePercent)
            if percent == 255 or percent < 0:
                return "Unknown"
            charging = status.ACLineStatus == 1
            return f"{percent}% ({'Charging' if charging else 'Discharging'})"
    except Exception as exc:
        logger.debug("Battery lookup failed: %s", exc)
    return "Unknown"


def get_active_window_title() -> str:
    try:
        hwnd = ctypes.windll.user32.GetForegroundWindow()
        length = ctypes.windll.user32.GetWindowTextLengthW(hwnd)
        if length <= 0:
            return "Desktop"
        buffer = ctypes.create_unicode_buffer(length + 1)
        ctypes.windll.user32.GetWindowTextW(hwnd, buffer, length + 1)
        return buffer.value or "Desktop"
    except Exception as exc:
        logger.debug("Active window lookup failed: %s", exc)
    return "Unknown"


class AIAssistant:
    def __init__(self, memory_file: str | os.PathLike[str] | None = None, model_name: str | None = None) -> None:
        load_dotenv(PROJECT_ROOT / ".env")
        load_dotenv()

        self.memory_file = Path(memory_file) if memory_file else Path(os.getenv("SLAPPY_MEMORY_FILE", DEFAULT_MEMORY_FILE))
        if not self.memory_file.is_absolute():
            self.memory_file = PROJECT_ROOT / self.memory_file

        self.groq_api_key = os.getenv("GROQ_API_KEY", "").strip()
        self.groq_api_url = os.getenv("GROQ_API_URL", "https://api.groq.com/openai/v1/chat/completions").strip()
        self.groq_text_model = model_name or os.getenv("GROQ_TEXT_MODEL", "llama-3.3-70b-versatile").strip()
        self.groq_vision_model = os.getenv("GROQ_VISION_MODEL", "meta-llama/llama-4-scout-17b-16e-instruct").strip()

        self.ollama_url = os.getenv("OLLAMA_URL", "http://localhost:11434/api/chat").strip()
        self.ollama_model = os.getenv("OLLAMA_MODEL", "llama3.1").strip()
        self.prefer_ollama = _env_bool("PREFER_OLLAMA", False)

        self.max_history = int(os.getenv("SLAPPY_MAX_HISTORY", "15"))
        self.screen_capture = None

        self.system_prompt = (
            "You are Slappy, a secure Windows voice assistant. Be warm, fast, and concise. "
            "Reply in one or two short spoken sentences unless the user asks for detail.\n\n"
            "Wake-word policy: the host app only sends you requests after the wake word or during an active follow-up window.\n\n"
            "You can control the PC only by emitting command tags. Keep user-facing text separate from tags.\n"
            "Supported tags:\n"
            "[KEY: ctrl+c], [TYPE: text], [DELAY: 1000], [APP: notepad], [SEARCH: query], [OPEN: https://example.com], "
            "[VOLUME: 50], [BRIGHTNESS: 70], [LOCK], [PLAY], [NEXT], [PREV], [CLICK], [RIGHT_CLICK], "
            "[DOUBLE_CLICK], [MOVE: x, y], [SCROLL: amount]\n\n"
            "Rules:\n"
            "1. If asked to do a desktop action, include the right tags.\n"
            "2. Use [DELAY] between multi-step actions that need UI time to load.\n"
            "3. Do not invent secret paths, keys, passwords, or private data.\n"
            "4. Screen images are provided only when the user explicitly asks you to inspect the screen.\n"
            "5. Keep the spoken part clean, friendly, and short."
        )

    def _load_history(self) -> list[dict[str, Any]]:
        if not self.memory_file.exists():
            return []
        try:
            data = json.loads(self.memory_file.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except Exception as exc:
            logger.warning("Could not load AI memory: %s", exc)
            return []

    def _save_history(self, history: list[dict[str, Any]]) -> None:
        try:
            self.memory_file.parent.mkdir(parents=True, exist_ok=True)
            self.memory_file.write_text(json.dumps(history[-self.max_history :], indent=2, ensure_ascii=False), encoding="utf-8")
        except Exception as exc:
            logger.warning("Could not save AI memory: %s", exc)

    def _real_time_context(self) -> str:
        now = dt.datetime.now()
        return (
            "\n\n[REAL-TIME SYSTEM CONTEXT]\n"
            f"- Time: {now.strftime('%I:%M %p')}\n"
            f"- Date: {now.strftime('%A, %B %d, %Y')}\n"
            f"- Battery: {get_battery_info()}\n"
            f"- Active window: {get_active_window_title()}\n"
            "[END CONTEXT]"
        )

    def _needs_vision(self, user_text: str) -> bool:
        text = user_text.lower()
        keywords = (
            "look at my screen",
            "look at screen",
            "look at this",
            "see my screen",
            "what do you see",
            "what's on my screen",
            "what is on my screen",
            "check my screen",
            "check the screen",
            "analyze my screen",
            "analyse my screen",
            "read my screen",
            "read this",
            "screenshot",
            "screen",
            "inspect this",
            "what app is this",
            "what website is this",
        )
        return any(keyword in text for keyword in keywords)

    def _resize_screenshot(self, screenshot_base64: str, max_size: int = 1024) -> str:
        try:
            from PIL import Image
            import io

            image_bytes = base64.b64decode(screenshot_base64)
            image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
            width, height = image.size
            if width <= max_size and height <= max_size:
                return screenshot_base64
            ratio = min(max_size / width, max_size / height)
            new_size = (max(1, int(width * ratio)), max(1, int(height * ratio)))
            image = image.resize(new_size, Image.LANCZOS)
            output = io.BytesIO()
            image.save(output, format="JPEG", quality=85, optimize=True)
            return base64.b64encode(output.getvalue()).decode("utf-8")
        except Exception as exc:
            logger.debug("Screenshot resize failed: %s", exc)
            return screenshot_base64

    def query(self, user_text: str, screenshot_base64: str | None = None) -> tuple[str, list[tuple[str, str]]]:
        user_text = (user_text or "").strip()
        if not user_text:
            return "I am listening.", []

        history = self._load_history()
        system_content = self.system_prompt + self._real_time_context()
        messages = self._build_messages(system_content, history, user_text, screenshot_base64)

        if self.prefer_ollama:
            assistant_text = self._query_ollama(messages)
            if assistant_text is None:
                assistant_text = self._query_groq(messages, bool(screenshot_base64))
        else:
            assistant_text = self._query_groq(messages, bool(screenshot_base64))
            if assistant_text is None:
                assistant_text = self._query_ollama(messages)

        if assistant_text is None:
            return "I could not reach Groq or local Ollama. Check your .env and make sure Ollama is running if you want fallback.", []

        clean_text, actions = self._parse_response(assistant_text)
        history.append({"role": "user", "content": user_text})
        history.append({"role": "assistant", "content": clean_text})
        self._save_history(history)
        return clean_text or "Done.", actions

    def _build_messages(
        self,
        system_content: str,
        history: list[dict[str, Any]],
        user_text: str,
        screenshot_base64: str | None,
    ) -> list[dict[str, Any]]:
        messages: list[dict[str, Any]] = [{"role": "system", "content": system_content}]
        messages.extend(history[-self.max_history :])
        if screenshot_base64:
            image = self._resize_screenshot(screenshot_base64)
            messages.append(
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": user_text},
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image}"}},
                    ],
                }
            )
        else:
            messages.append({"role": "user", "content": user_text})
        return messages

    def _query_groq(self, messages: list[dict[str, Any]], using_vision: bool) -> str | None:
        if not self.groq_api_key:
            logger.info("GROQ_API_KEY is not set; skipping Groq.")
            return None

        payload = {
            "model": self.groq_vision_model if using_vision else self.groq_text_model,
            "messages": messages,
            "temperature": 0.6,
            "max_tokens": 900,
        }
        headers = {
            "Authorization": f"Bearer {self.groq_api_key}",
            "Content-Type": "application/json",
            "User-Agent": "NeoAssistant-Pro/1.0",
        }
        try:
            request = urllib.request.Request(
                self.groq_api_url,
                data=json.dumps(payload).encode("utf-8"),
                headers=headers,
                method="POST",
            )
            with urllib.request.urlopen(request, timeout=60) as response:
                data = json.loads(response.read().decode("utf-8"))
            return data["choices"][0]["message"]["content"].strip()
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace") if exc.fp else ""
            logger.warning("Groq HTTP %s: %s", exc.code, body[:500])
            if using_vision:
                text_only = self._messages_without_images(messages)
                return self._query_groq(text_only, False)
        except Exception as exc:
            logger.warning("Groq request failed: %s", exc)
        return None

    def _query_ollama(self, messages: list[dict[str, Any]]) -> str | None:
        ollama_messages = self._messages_without_images(messages)
        payload = {"model": self.ollama_model, "messages": ollama_messages, "stream": False}
        try:
            request = urllib.request.Request(
                self.ollama_url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(request, timeout=90) as response:
                data = json.loads(response.read().decode("utf-8"))
            return data.get("message", {}).get("content", "").strip() or None
        except Exception as exc:
            logger.info("Ollama fallback unavailable: %s", exc)
            return None

    def _messages_without_images(self, messages: Iterable[dict[str, Any]]) -> list[dict[str, str]]:
        normalized: list[dict[str, str]] = []
        for message in messages:
            content = message.get("content", "")
            if isinstance(content, list):
                text_parts = [item.get("text", "") for item in content if item.get("type") == "text"]
                content = "\n".join(part for part in text_parts if part)
            normalized.append({"role": message.get("role", "user"), "content": str(content)})
        return normalized

    def _parse_response(self, assistant_text: str) -> tuple[str, list[tuple[str, str]]]:
        actions = [(name.upper(), (value or "").strip()) for name, value in ACTION_TAG_PATTERN.findall(assistant_text)]
        clean_text = ACTION_TAG_PATTERN.sub("", assistant_text)
        clean_text = re.sub(r"\s+", " ", clean_text).strip()
        return clean_text, actions
