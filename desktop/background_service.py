"""SENZO background service: backend ko background mein chalata hai taake browser band ho
tab bhi SENZO zinda rahe. Wake word optional hai (openWakeWord ho to).
Chalao: python desktop/background_service.py   (Windows: pythonw desktop\\background_service.py)
"""
import os, subprocess, sys, threading, time, urllib.request
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def backend_alive():
    try:
        urllib.request.urlopen("http://127.0.0.1:8765/api/health", timeout=2); return True
    except Exception:
        return False

def start_backend():
    if backend_alive():
        print("SENZO backend pehle se chal raha hai."); return None
    return subprocess.Popen([sys.executable, os.path.join(BASE, "run.py")], cwd=BASE)

def wake_word_loop():
    """openWakeWord ho to 'senzo' sun kar browser/app kholo. Na ho to saaf batao, crash nahi."""
    try:
        import openwakeword  # noqa: F401
    except ImportError:
        print("Wake word OFF: openWakeWord install nahi hai. Optional: pip install openwakeword pyaudio")
        print("Tab tak UI ka Wake word button (Chrome/Edge) use karo.")
        return
    print("openWakeWord mila — custom 'senzo' model train karke SENZO_WAKE_MODEL mein path do.")
    print("Model ke baghair wake word nahi chalega; ye placeholder hai, jhoota dawa nahi.")

if __name__ == "__main__":
    proc = start_backend()
    threading.Thread(target=wake_word_loop, daemon=True).start()
    print("SENZO background mein hai: http://127.0.0.1:8765  (Ctrl+C band karne ke liye)")
    try:
        while True: time.sleep(5)
    except KeyboardInterrupt:
        if proc: proc.terminate()
