"""STAT tab."""
from pypboy import BaseModule
from pypboy.modules.stats import status
from pypboy.modules.stats import special
from pypboy.modules.stats import perks


class Module(BaseModule):
    def __init__(self, *args, **kwargs):
        self.submodules = [
            status.Module(self),
            special.Module(self),
            perks.Module(self),
        ]
        super(Module, self).__init__(*args, **kwargs)
