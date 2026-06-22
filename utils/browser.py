import subprocess
import webbrowser
import logging

logger = logging.getLogger("NeoAssistant")

def open_url(url: str):
    logger.info(f"Opening URL robustly: {url}")
    url = url.strip()
    if not url.startswith("http://") and not url.startswith("https://"):
        url = "https://" + url
    
    # Try Windows Shell 'start' first
    try:
        # start "" "url" is the safest way to open URLs on Windows cmd/powershell
        subprocess.Popen(f'start "" "{url}"', shell=True)
        logger.info("Opened URL via Windows Shell successfully.")
        return True
    except Exception as e:
        logger.warning(f"Windows Shell start failed: {e}. Trying webbrowser fallback...")
        
    try:
        webbrowser.open(url)
        logger.info("Opened URL via webbrowser module successfully.")
        return True
    except Exception as e:
        logger.error(f"Webbrowser module also failed: {e}")
        return False
