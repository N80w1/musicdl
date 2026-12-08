'''initialize (lazy)'''
import importlib as _importlib
_LAZY={
    'MituMusicClient': 'mitu',
    'KKWSMusicClient': 'kkws',
    'HTQYYMusicClient': 'htqyy',
    'MGMP3MusicClient': 'mgmp3',
    'SgogoMusicClient': 'sgogo',
    'XMFWAVMusicClient': 'xmfwav',
    'TwoT58MusicClient': 'twot58',
    'FangpiMusicClient': 'fangpi',
    'BuguyyMusicClient': 'buguyy',
    'GequkeMusicClient': 'gequke',
    'XiagebaMusicClient': 'xiageba',
    'LeedodoMusicClient': 'leedodo',
    'GequbaoMusicClient': 'gequbao',
    'GequhaiMusicClient': 'gequhai',
    'HeishanMusicClient': 'heishan',
    'YinyuekuMusicClient': 'yinyueku',
    'FiveSongMusicClient': 'fivesong',
    'YinyuedaoMusicClient': 'yinyuedao',
}
def __getattr__(name):
    if name in _LAZY:
        module=_importlib.import_module(f'.{_LAZY[name]}',__name__); value=getattr(module,name); globals()[name]=value; return value
    raise AttributeError(name)
def __dir__(): return sorted(list(globals())+list(_LAZY))
