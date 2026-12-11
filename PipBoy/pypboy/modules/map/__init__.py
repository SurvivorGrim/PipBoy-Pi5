"""MAP tab."""
from pypboy import BaseModule
from pypboy.modules.map import world_map


class Module(BaseModule):
    def __init__(self, *args, **kwargs):
        self.submodules = [
            world_map.WorldMap(self),
            world_map.LocalMap(self),
        ]
        super(Module, self).__init__(*args, **kwargs)
