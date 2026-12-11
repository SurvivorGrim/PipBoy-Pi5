"""INV > JUNK: list of settings.JUNK (scrap and the components it breaks down into)."""
import pypboy
import settings


class Module(pypboy.ListPage):
    label = "JUNK"
    tab = "INV"
    items = settings.JUNK
    footer_sections = settings.FOOTER_JUNK
