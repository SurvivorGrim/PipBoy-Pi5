"""INV > AID: list of settings.AID."""
import pypboy
import settings


class Module(pypboy.ListPage):
    label = "AID"
    tab = "INV"
    items = settings.AID
    footer_sections = settings.FOOTER_AID
