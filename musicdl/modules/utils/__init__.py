'''initialize (lazy)'''
import importlib as _importlib

_LAZY = {
    'AmdecryptCommand': 'cmd',
    'AmdecryptCommandFactory': 'cmd',
    'AudioLinkTester': 'misc',
    'BaseModuleBuilder': 'modulebuilder',
    'CLIENT_COOKIE_DOMAINS': 'hosts',
    'CmdArg': 'cmd',
    'CmdOp': 'cmd',
    'CommandBuilder': 'cmd',
    'CommandModsApplier': 'cmd',
    'ConvertImageToJpegFFmpegCommand': 'cmd',
    'ExtractAudioFromVideoFFmpegCommand': 'cmd',
    'FFmpegCommandFactory': 'cmd',
    'FFmpegDecryptRemuxCommand': 'cmd',
    'FFprobeAudioCodecCommand': 'cmd',
    'FFprobeCommandFactory': 'cmd',
    'HLSDownloader': 'hls',
    'IOUtils': 'misc',
    'LanZouYParser': 'lanzouyparser',
    'LoggerHandle': 'logger',
    'LyricSearchClient': 'lyric',
    'MP4BoxAddCommand': 'cmd',
    'MP4BoxCommandFactory': 'cmd',
    'MetaflacBlockCommand': 'cmd',
    'MetaflacCommandFactory': 'cmd',
    'MetaflacExportPictureCommand': 'cmd',
    'MetaflacImportPictureCommand': 'cmd',
    'MetaflacListPictureCommand': 'cmd',
    'MetaflacRemovePictureCommand': 'cmd',
    'Mp4DecryptCommand': 'cmd',
    'Mp4DecryptCommandFactory': 'cmd',
    'NM3U8DLRECommandFactory': 'cmd',
    'NM3U8DLREDownloadCommand': 'cmd',
    'QuarkParser': 'quarkparser',
    'RandomIPGenerator': 'ip',
    'SongInfo': 'data',
    'SongInfoUtils': 'songinfoutils',
    'WhisperLRC': 'lyric',
    'cachecookies': 'cookies',
    'cleanlrc': 'lyric',
    'colorize': 'logger',
    'cookies2dict': 'cookies',
    'cookies2string': 'cookies',
    'cookiesallowedforurl': 'hosts',
    'cursorpickintable': 'logger',
    'dedupkeeporder': 'misc',
    'extractdurationsecondsfromlrc': 'lyric',
    'hashablesth': 'misc',
    'hostmatchessuffix': 'hosts',
    'isvalidresp': 'misc',
    'legalizestring': 'misc',
    'obtainhostname': 'hosts',
    'optionalimport': 'importutils',
    'optionalimportfrom': 'importutils',
    'printfullline': 'logger',
    'printtable': 'logger',
    'resp2json': 'misc',
    'safeextractfromdict': 'misc',
    'safefunctioncall': 'misc',
    'searchdictbykey': 'misc',
    'smarttrunctable': 'logger',
    'usedownloadheaderscookies': 'misc',
    'useparseheaderscookies': 'misc',
    'usesearchheaderscookies': 'misc',
}
__all__ = sorted(_LAZY)

def __getattr__(name):
    if name in _LAZY:
        module = _importlib.import_module(f'.{_LAZY[name]}', __name__)
        value = getattr(module, name)
        globals()[name] = value
        return value
    raise AttributeError(f'module {__name__!r} has no attribute {name!r}')

def __dir__():
    return sorted(list(globals()) + list(_LAZY))
