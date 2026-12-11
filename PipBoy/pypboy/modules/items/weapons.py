"""INV > WEAPONS: list of settings.WEAPONS."""
import pypboy
import settings


class Module(pypboy.ListPage):
    label = "WEAPONS"
    tab = "INV"
    items = settings.WEAPONS
    footer_sections = settings.FOOTER_WEAPONS
