"""STAT > PERKS: list of settings.PERKS."""
import pypboy
import pypboy.player
import settings


class Module(pypboy.ListPage):
    label = "PERKS"
    tab = "STAT"
    items = settings.PERKS
    footer_sections = staticmethod(pypboy.player.status_footer)
