"""DATA > STATS: list of settings.STATS."""
import pypboy
import settings


class Module(pypboy.ListPage):
    label = "STATS"
    tab = "DATA"
    items = settings.STATS
    footer_sections = settings.STATS_FOOTER
    box = settings.STATS_BOX
