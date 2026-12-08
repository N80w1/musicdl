'''initialize (lazy)'''
import importlib as _importlib
_LAZY={
    'LRTSMusicClient': 'lrts',
    'LizhiMusicClient': 'lizhi',
    'ITunesMusicClient': 'itunes',
    'XimalayaMusicClient': 'ximalaya',
    'QingtingMusicClient': 'qingting',
}
def __getattr__(name):
    if name in _LAZY:
        module=_importlib.import_module(f'.{_LAZY[name]}',__name__); value=getattr(module,name); globals()[name]=value; return value
    raise AttributeError(name)
def __dir__(): return sorted(list(globals())+list(_LAZY))
