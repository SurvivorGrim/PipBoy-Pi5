"""STAT > SPECIAL: list of settings.SPECIAL."""
import pypboy
import pypboy.player
import settings


class Module(pypboy.ListPage):
    label = "SPECIAL"
    tab = "STAT"
    items = settings.SPECIAL
    footer_sections = staticmethod(pypboy.player.status_footer)
