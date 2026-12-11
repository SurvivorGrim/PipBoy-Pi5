"""INV > AMMO: list of settings.AMMO."""
import pypboy
import settings


class Module(pypboy.ListPage):
    label = "AMMO"
    tab = "INV"
    items = settings.AMMO
    footer_sections = settings.FOOTER_MISC
