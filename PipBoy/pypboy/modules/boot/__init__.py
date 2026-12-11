"""Boot sequence: scrolling text, PIP-OS screen, Vault Boy animation (whole UI frame hidden)."""
from pypboy import BaseModule
from pypboy.modules.boot import boot_text
from pypboy.modules.boot import pip_os
from pypboy.modules.boot import thumbs


class Module(BaseModule):
    hidden = (True, True, True, True)

    def __init__(self, *args, **kwargs):
        self.submodules = [
            boot_text.Module(self),
            pip_os.Module(self),
            thumbs.Module(self),
        ]
        super(Module, self).__init__(*args, **kwargs)
