import os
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
