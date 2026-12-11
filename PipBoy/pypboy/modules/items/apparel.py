"""INV > APPAREL: list of settings.ARMOR."""
import pypboy
import settings


class Module(pypboy.ListPage):
    label = "APPAREL"
    tab = "INV"
    items = settings.ARMOR
    footer_sections = settings.FOOTER_ARMOR
