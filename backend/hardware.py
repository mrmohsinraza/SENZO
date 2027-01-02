"""Hardware detection + adaptive mode (stdlib only)."""
import ctypes, os, platform, shutil, subprocess

class _MemoryStatusEx(ctypes.Structure):
    _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

def _windows_ram_gb():
    try:
        status = _MemoryStatusEx()
        status.dwLength = ctypes.sizeof(_MemoryStatusEx)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return round(status.ullTotalPhys / 1e9, 1)
    except Exception:
        pass
    return None

def _ram_gb():
    if platform.system() == "Windows":
        return _windows_ram_gb()
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                if line.startswith("MemTotal:"):
                    return round(int(line.split()[1]) / 1024 / 1024, 1)
    except Exception:
        pass
    try:
        return round(os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES") / 1e9, 1)
    except Exception:
        return None

def _gpu():
    exe = shutil.which("nvidia-smi")
    if not exe:
        return {"name": None, "vram_gb": None, "detected": False}
    try:
        out = subprocess.run([exe, "--query-gpu=name,memory.total",
                              "--format=csv,noheader,nounits"],
                             capture_output=True, text=True, timeout=5)
        lines = out.stdout.strip().splitlines()
        if not lines:
            return {"name": None, "vram_gb": None, "detected": False}
        name, mem = lines[0].rsplit(",", 1)
        return {"name": name.strip(), "vram_gb": round(int(mem) / 1024, 1), "detected": True}
    except Exception:
        return {"name": None, "vram_gb": None, "detected": False}

def detect():
    ram, gpu = _ram_gb(), _gpu()
    vram = gpu["vram_gb"] or 0
    if (ram or 0) >= 16 or vram >= 8:
        mode, rec = "high", "Complex models + multi-agent loops OK. Local 7-9B model chal sakta hai."
    elif (ram or 0) >= 8:
        mode, rec = "medium", "Lightweight/local model (Ollama/LM Studio chhota model) ya cloud free quota best hai. Resource optimization ON."
    else:
        mode, rec = "low", "Cloud provider use karo (Groq/Gemini free quota). Local bara model slow hoga. Resource optimization ON."
    return {"os": platform.system(), "os_release": platform.release(),
            "cpu_cores": os.cpu_count() or 1, "cpu": platform.processor() or platform.machine(),
            "ram_gb": ram, "gpu": gpu, "adaptive_mode": mode,
            "resource_optimization": mode != "high", "recommendation": rec}
