"""INV > MODS: list of settings.MODS (weapon and armor mods)."""
import pypboy
import settings


class Module(pypboy.ListPage):
    label = "MODS"
    tab = "INV"
    items = settings.MODS
    footer_sections = settings.FOOTER_MODS
