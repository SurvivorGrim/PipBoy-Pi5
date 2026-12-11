"""DATA > WORKSHOPS: list of settings.WORKSHOPS (your settlements and their numbers)."""
import pypboy
import settings


class Module(pypboy.ListPage):
    label = "WORKSHOPS"
    tab = "DATA"
    items = settings.WORKSHOPS
    footer_sections = settings.FOOTER_TIME
