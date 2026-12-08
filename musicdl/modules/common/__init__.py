'''initialize (lazy)'''
import importlib as _importlib
_LAZY={
    'JBSouMusicClient': 'jbsou',
    'XiaoBaiMusicClient': 'xiaobai',
    'TuneHubMusicClient': 'tunehub',
    'MP3JuiceMusicClient': 'mp3juice',
    'GDStudioMusicClient': 'gdstudio',
    'MyFreeMP3MusicClient': 'myfreemp3',
}
def __getattr__(name):
    if name in _LAZY:
        module=_importlib.import_module(f'.{_LAZY[name]}',__name__); value=getattr(module,name); globals()[name]=value; return value
    raise AttributeError(name)
def __dir__(): return sorted(list(globals())+list(_LAZY))
