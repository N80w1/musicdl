'''initialize (lazy)'''
import copy as _copy
import importlib as _importlib

_REGISTRY = {
    'QQMusicClient': '.qq',
    'NeteaseMusicClient': '.netease',
    'KugouMusicClient': '.kugou',
    'KuwoMusicClient': '.kuwo',
    'QianqianMusicClient': '.qianqian',
    'MiguMusicClient': '.migu',
    'BilibiliMusicClient': '.bilibili',
    'BodianMusicClient': '.bodian',
    'MOOVMusicClient': '.moov',
    'StreetVoiceMusicClient': '.streetvoice',
    'SodaMusicClient': '.soda',
    'FiveSingMusicClient': '.fivesing',
    'YouTubeMusicClient': '.youtube',
    'JooxMusicClient': '.joox',
    'AppleMusicClient': '.apple',
    'JamendoMusicClient': '.jamendo',
    'SoundCloudMusicClient': '.soundcloud',
    'DeezerMusicClient': '.deezer',
    'QobuzMusicClient': '.qobuz',
    'SpotifyMusicClient': '.spotify',
    'TIDALMusicClient': '.tidal',
    'FMAMusicClient': '.fma',
    'JioSaavnMusicClient': '.jiosaavn',
    'OpenGameArtMusicClient': '.opengameart',
    'SunoMusicClient': '.suno',
    'WikimediaCommonsMusicClient': '.wikimediacommons',
    'AudiusMusicClient': '.audius',
    'CCMixterMusicClient': '.ccmixter',
    'XimalayaMusicClient': '..audiobooks.ximalaya',
    'LizhiMusicClient': '..audiobooks.lizhi',
    'QingtingMusicClient': '..audiobooks.qingting',
    'LRTSMusicClient': '..audiobooks.lrts',
    'ITunesMusicClient': '..audiobooks.itunes',
    'MP3JuiceMusicClient': '..common.mp3juice',
    'TuneHubMusicClient': '..common.tunehub',
    'GDStudioMusicClient': '..common.gdstudio',
    'MyFreeMP3MusicClient': '..common.myfreemp3',
    'JBSouMusicClient': '..common.jbsou',
    'XiaoBaiMusicClient': '..common.xiaobai',
    'MituMusicClient': '..thirdpartysites.mitu',
    'BuguyyMusicClient': '..thirdpartysites.buguyy',
    'GequbaoMusicClient': '..thirdpartysites.gequbao',
    'YinyuedaoMusicClient': '..thirdpartysites.yinyuedao',
    'XiagebaMusicClient': '..thirdpartysites.xiageba',
    'FangpiMusicClient': '..thirdpartysites.fangpi',
    'FiveSongMusicClient': '..thirdpartysites.fivesong',
    'KKWSMusicClient': '..thirdpartysites.kkws',
    'GequhaiMusicClient': '..thirdpartysites.gequhai',
    'HeishanMusicClient': '..thirdpartysites.heishan',
    'HTQYYMusicClient': '..thirdpartysites.htqyy',
    'TwoT58MusicClient': '..thirdpartysites.twot58',
    'YinyuekuMusicClient': '..thirdpartysites.yinyueku',
    'GequkeMusicClient': '..thirdpartysites.gequke',
    'MGMP3MusicClient': '..thirdpartysites.mgmp3',
    'LeedodoMusicClient': '..thirdpartysites.leedodo',
    'SgogoMusicClient': '..thirdpartysites.sgogo',
    'XMFWAVMusicClient': '..thirdpartysites.xmfwav',
}

def _load_client(name):
    module = _importlib.import_module(_REGISTRY[name], __name__)
    return getattr(module, name)

class _LazyRegistry(dict):
    """Dict-like registry that imports a client class only on access."""
    def __contains__(self, name): return name in _REGISTRY or super().__contains__(name)
    def __getitem__(self, name):
        if not super().__contains__(name):
            super().__setitem__(name, _load_client(name))
        return super().__getitem__(name)
    def keys(self): return _REGISTRY.keys()
    def __iter__(self): return iter(_REGISTRY)
    def __len__(self): return len(_REGISTRY)
    def get(self, name, default=None):
        return self[name] if name in _REGISTRY else default
    def items(self):
        return [(name, self[name]) for name in _REGISTRY]
    def values(self):
        return [self[name] for name in _REGISTRY]

class MusicClientBuilder:
    REGISTERED_MODULES = _LazyRegistry()
    def build(self, module_cfg: dict):
        module_cfg = _copy.deepcopy(module_cfg)
        module_type = module_cfg.pop('type')
        return self.REGISTERED_MODULES[module_type](**module_cfg)
    def register(self, name, module): self.REGISTERED_MODULES[name] = module
    def renew(self, name, module): self.REGISTERED_MODULES[name] = module
    def validate(self): return True
    def delete(self, name): del self.REGISTERED_MODULES[name]
    def pop(self, name): return self.REGISTERED_MODULES.pop(name)
    def get(self, name): return self.REGISTERED_MODULES[name]
    def items(self): return self.REGISTERED_MODULES.items()
    def clear(self): return self.REGISTERED_MODULES.clear()
    def values(self): return self.REGISTERED_MODULES.values()
    def keys(self): return self.REGISTERED_MODULES.keys()
    def copy(self): return dict(self.REGISTERED_MODULES.items())
    def update(self, other): return self.REGISTERED_MODULES.update(other)

BuildMusicClient = MusicClientBuilder().build

def __getattr__(name):
    if name in _REGISTRY:
        value = _load_client(name); globals()[name] = value; return value
    if name in {'BaseMusicClient', 'BaseMusicClientKwargs'}:
        module = _importlib.import_module('.base', __name__)
        value = getattr(module, name); globals()[name] = value; return value
    raise AttributeError(f'module {__name__!r} has no attribute {name!r}')

def __dir__():
    return sorted(list(globals()) + list(_REGISTRY) + ['BaseMusicClient', 'BaseMusicClientKwargs'])
