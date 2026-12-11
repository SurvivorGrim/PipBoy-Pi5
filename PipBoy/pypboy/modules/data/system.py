"""DATA > SYSTEM: live readings from the Pi itself (temperature, load, memory, network...), updated every 2 s."""
import game
import pypboy
import pypboy.sysinfo as sysinfo
import settings
from pypboy.modules.map.world_map import saved_place


def _uptime(seconds):
    days, rest = divmod(seconds, 86400)
    hours, rest = divmod(rest, 3600)
    return ("%dd %dh %dm" % (days, hours, rest // 60)) if days else ("%dh %dm" % (hours, rest // 60))


def _or(value, text, fallback="N/A"):
    """text % value, or the fallback when the value isn't available."""
    return fallback if value is None else text % value


class Module(pypboy.ListPage):
    label = "SYSTEM"
    tab = "DATA"
    footer_sections = settings.STATS_FOOTER
    box = settings.STATS_BOX

    def __init__(self, *args, **kwargs):
        # Two entries whose stat rows are filled in from sysinfo
        self.items = [["Pip-Boy", "", "", "", []], ["Network", "", "", "", []]]
        sysinfo.start()
        super(Module, self).__init__(*args, **kwargs)
        self.add(game.Ticker(self.update, sysinfo.REFRESH))

    def refresh(self):
        """Rebuild the stat rows from the latest readings."""
        info = sysinfo.get()
        memory, disk = info.get("memory"), info.get("storage")
        self.items[0][4][:] = [
            ["Model", (info.get("model") or "Unknown").replace(" Model B", "")],
            ["CPU Temperature", _or(info.get("cpu_temp"), "%d°C")],
            ["CPU Load", _or(info.get("cpu_load"), "%d%%")],
            ["Memory", "N/A" if memory is None else "%.1f / %.1f GB" % (memory[0] / 1024, memory[1] / 1024)],
            ["Storage", "N/A" if disk is None else "%.1f / %.1f GB" % disk],
            ["Uptime", "N/A" if info.get("uptime") is None else _uptime(info["uptime"])],
            ["Battery", _or(info.get("battery"), "%d%%", "EXTERNAL")],
        ]
        self.items[1][4][:] = [
            ["Hostname", info.get("hostname") or "N/A"],
            ["IP Address", info.get("ip") or "OFFLINE"],
            ["Wi-Fi", info.get("wifi") or "NOT CONNECTED"],
            ["Signal", _or(info.get("signal"), "%d%%")],
            ["Location", (saved_place().get("city") or "UNKNOWN").upper()],
        ]

    def update(self):
        """Every 2 s while this page is showing: new readings, redraw the list."""
        self.refresh()
        self.menu.redraw()
