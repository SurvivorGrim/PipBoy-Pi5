"""Live information about the Pi itself (temperature, load, memory, network...), read in a background thread
every couple of seconds so the UI never waits on it. Everything is read from /proc and /sys (Linux only);
anything that isn't available comes back as None.

    import pypboy.sysinfo as sysinfo
    sysinfo.start()
    info = sysinfo.get()      # latest snapshot (dict)
"""
import glob
import os
import socket
import subprocess
import threading
import time

REFRESH = 2.0           # seconds between readings

_info = {}
_lock = threading.Lock()
_started = False


def start():
    """Start the background reader (safe to call more than once)."""
    global _started
    if not _started:
        _started = True
        threading.Thread(target=_run, daemon=True).start()


def get():
    """The latest readings (an empty dict until the first one is in)."""
    with _lock:
        return dict(_info)


def _run():
    prev_cpu = None
    while True:
        info = {}
        for name, reader in _READERS:
            try:
                info[name] = reader()
            except Exception:          # a missing file / tool just means "not available here"
                info[name] = None
        # CPU load needs two samples
        try:
            cpu = _cpu_times()
            if prev_cpu:
                busy = (cpu[0] - prev_cpu[0])
                total = (cpu[1] - prev_cpu[1]) or 1
                info["cpu_load"] = round(100.0 * busy / total)
            prev_cpu = cpu
        except Exception:
            info["cpu_load"] = None
        with _lock:
            _info.clear()
            _info.update(info)
        time.sleep(REFRESH)


def _read(path):
    with open(path) as f:
        return f.read().strip()


def cpu_temp():
    """CPU temperature in degrees C. The Pi's is thermal_zone0 (cpu-thermal); PCs use a hwmon sensor."""
    for zone in sorted(glob.glob("/sys/class/thermal/thermal_zone*")):
        kind = _read(zone + "/type").lower()
        if "cpu" in kind or "soc" in kind or "x86_pkg" in kind:
            return round(int(_read(zone + "/temp")) / 1000)
    for hwmon in sorted(glob.glob("/sys/class/hwmon/hwmon*")):
        if _read(hwmon + "/name") in ("cpu_thermal", "k10temp", "coretemp", "zenpower"):
            return round(int(_read(hwmon + "/temp1_input")) / 1000)
    return None


def _cpu_times():
    """(busy, total) jiffies from /proc/stat."""
    fields = [int(v) for v in _read("/proc/stat").splitlines()[0].split()[1:]]
    idle = fields[3] + (fields[4] if len(fields) > 4 else 0)
    return sum(fields) - idle, sum(fields)


def memory():
    """(used MB, total MB)."""
    values = {}
    for line in _read("/proc/meminfo").splitlines():
        key, value = line.split(":", 1)
        values[key] = int(value.split()[0])
    total = values["MemTotal"] // 1024
    return total - values["MemAvailable"] // 1024, total


def storage():
    """(used GB, total GB) of the SD card / root filesystem."""
    st = os.statvfs("/")
    total = st.f_blocks * st.f_frsize / 1e9
    return round(total - st.f_bavail * st.f_frsize / 1e9, 1), round(total, 1)


def uptime():
    """Seconds since boot."""
    return int(float(_read("/proc/uptime").split()[0]))


def ip_address():
    """This machine's address on the local network, or None when offline. (Nothing is actually sent:
    connecting a UDP socket only picks the outgoing interface.)"""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return None
    finally:
        s.close()


def wifi_name():
    """Name of the Wi-Fi network, or None."""
    name = subprocess.run(["iwgetid", "-r"], capture_output=True, text=True, timeout=1).stdout.strip()
    return name or None


def wifi_signal():
    """Wi-Fi link quality 0-100, or None."""
    lines = _read("/proc/net/wireless").splitlines()[2:]
    if not lines:
        return None
    quality = float(lines[0].split()[2].rstrip("."))
    return min(100, round(quality * 100 / 70))


def battery():
    """Battery percentage, or None. Only a system battery counts (a UPS HAT, a laptop) - not the batteries of
    a wireless mouse or keyboard, which Linux lists too (scope "Device")."""
    for supply in sorted(glob.glob("/sys/class/power_supply/*")):
        if _read(supply + "/type") != "Battery":
            continue
        if os.path.exists(supply + "/scope") and _read(supply + "/scope") == "Device":
            continue
        return int(_read(supply + "/capacity"))
    return None


def model():
    """e.g. "Raspberry Pi 5 Model B Rev 1.0", or None on a PC."""
    return _read("/sys/firmware/devicetree/base/model").rstrip("\x00")


_READERS = (
    ("cpu_temp", cpu_temp),
    ("memory", memory),
    ("storage", storage),
    ("uptime", uptime),
    ("ip", ip_address),
    ("wifi", wifi_name),
    ("signal", wifi_signal),
    ("battery", battery),
    ("model", model),
    ("hostname", socket.gethostname),
)
