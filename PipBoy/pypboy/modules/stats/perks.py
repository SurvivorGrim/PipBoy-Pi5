"""STAT > PERKS: list of settings.PERKS."""
import pypboy
import settings


class Module(pypboy.ListPage):
    label = "PERKS"
    tab = "STAT"
    items = settings.PERKS
    footer_sections = settings.STATUS_FOOTER
