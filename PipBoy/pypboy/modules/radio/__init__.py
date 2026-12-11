"""RADIO tab (no submenu bar)."""
from pypboy import BaseModule
from pypboy.modules.radio import live_radio


class Module(BaseModule):
    hidden = (False, True, False, False)

    def __init__(self, *args, **kwargs):
        self.submodules = [
            live_radio.Module(self),
        ]
        super(Module, self).__init__(*args, **kwargs)
