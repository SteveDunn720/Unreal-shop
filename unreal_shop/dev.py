"""######## reload unreal_shop ###########

import sys
import importlib

sys.path.insert(0, r"H:\Desktop\unreal_pipe_repo\Unreal-shop")

# Clear previously imported Unreal-shop modules.
for name in list(sys.modules):
    if name == "unreal_shop" or name.startswith("unreal_shop."):
        del sys.modules[name]

importlib.invalidate_caches()

import unreal_shop




######## connect to dev build ############

import sys

sys.path.insert(0, r"H:\Desktop\unreal_pipe_repo\Unreal-shop")"""