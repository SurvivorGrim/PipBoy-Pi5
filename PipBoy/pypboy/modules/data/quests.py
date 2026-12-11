"""DATA > QUESTS: list of settings.QUESTS."""
import pypboy
import settings


class Module(pypboy.ListPage):
    label = "QUESTS"
    tab = "DATA"
    items = settings.QUESTS
    footer_sections = settings.FOOTER_TIME
