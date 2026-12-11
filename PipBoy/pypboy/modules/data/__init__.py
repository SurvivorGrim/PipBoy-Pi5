"""DATA tab."""
from pypboy import BaseModule
from pypboy.modules.data import quests
from pypboy.modules.data import workshops
from pypboy.modules.data import stats
from pypboy.modules.data import system


class Module(BaseModule):
    def __init__(self, *args, **kwargs):
        self.submodules = [
            quests.Module(self),
            workshops.Module(self),
            stats.Module(self),
            system.Module(self),
        ]
        super(Module, self).__init__(*args, **kwargs)
