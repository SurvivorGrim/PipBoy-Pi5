"""STAT > SPECIAL: list of settings.SPECIAL."""
import pypboy
import settings


class Module(pypboy.ListPage):
    label = "SPECIAL"
    tab = "STAT"
    items = settings.SPECIAL
    footer_sections = settings.STATUS_FOOTER
