'''initialize (lazy)'''
import importlib as _importlib
_SOURCES = {'MusicClientBuilder', 'BaseMusicClient', 'BuildMusicClient'}
def __getattr__(name):
    if name in _SOURCES:
        module = _importlib.import_module('.sources', __name__)
    else:
        module = _importlib.import_module('.utils', __name__)
    value = getattr(module, name); globals()[name] = value; return value
def __dir__():
    utils = _importlib.import_module('.utils', __name__)
    return sorted(list(globals()) + list(_SOURCES) + dir(utils))
