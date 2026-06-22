"""Screen capture module - captures the display for Slappy's vision capabilities."""

import os
import time
import base64
import io
import logging
from datetime import datetime

logger = logging.getLogger("NeoAssistant")

try:
    import pyautogui
    PYATOGUI_AVAILABLE = True
except ImportError:
    PYATOGUI_AVAILABLE = False
    logger.warning("pyautogui not installed - screen capture will use fallback")

try:
    from PIL import Image
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False
    logger.warning("Pillow not installed - screen capture will be limited")


class ScreenCapture:
    """Captures and encodes screenshots for Slappy's vision."""

    def __init__(self):
        self.last_capture_time = 0
        self.min_capture_interval = 0.5  # Don't capture more often than every 500ms

    def capture_screen(self) -> bytes:
        """Capture the current screen as PNG bytes.
        
        Returns:
            PNG image bytes, or None if capture failed.
        """
        now = time.time()
        if now - self.last_capture_time < self.min_capture_interval:
            time.sleep(0.05)  # Brief pause to avoid overwhelming

        self.last_capture_time = time.time()

        if not PYATOGUI_AVAILABLE:
            logger.error("pyautogui not available for screen capture")
            return None

        try:
            screenshot = pyautogui.screenshot()
            if not PIL_AVAILABLE:
                logger.error("Pillow not available for image encoding")
                return None

            # Convert to PNG bytes
            img_bytes = io.BytesIO()
            screenshot.save(img_bytes, format='PNG', optimize=True)
            img_bytes.seek(0)
            return img_bytes.read()

        except Exception as e:
            logger.error(f"Screen capture failed: {e}")
            return None

    def capture_as_base64(self) -> str:
        """Capture screen and return as base64-encoded PNG.
        
        Returns:
            Base64 string of the PNG image, or None if failed.
        """
        png_bytes = self.capture_screen()
        if png_bytes is None:
            return None
        return base64.b64encode(png_bytes).decode('utf-8')

    def get_screen_info(self) -> dict:
        """Get basic info about the current screen state.
        
        Returns:
            Dict with screen dimensions, active window info, etc.
        """
        info = {
            "timestamp": datetime.now().isoformat(),
        }

        if PYATOGUI_AVAILABLE:
            try:
                sw, sh = pyautogui.size()
                info["screen_size"] = f"{sw}x{sh}"
                mx, my = pyautogui.position()
                info["mouse_position"] = f"({mx}, {my})"
            except Exception:
                pass

        return info