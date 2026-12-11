"""INV > MISC: list of settings.MISC."""
import pypboy
import settings


class Module(pypboy.ListPage):
    label = "MISC"
    tab = "INV"
    items = settings.MISC
    footer_sections = settings.FOOTER_MISC
