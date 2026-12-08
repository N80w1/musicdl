'''
Function:
    Implementation of BaseMusicClient
Author:
    Zhenchao Jin
WeChat Official Account (微信公众号):
    Charles的皮卡丘
'''
import os
import re
import copy
import random
import json
import time
import threading
import requests
from pathlib import Path
from threading import Lock
from rich.text import Text
from itertools import chain
from datetime import datetime
from collections import defaultdict
from fake_useragent import UserAgent
from pathvalidate import sanitize_filepath
from typing import TYPE_CHECKING, TypedDict
from concurrent.futures import ThreadPoolExecutor, as_completed
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn, DownloadColumn, TransferSpeedColumn, TimeRemainingColumn, MofNCompleteColumn, ProgressColumn, Task
from ..utils import LoggerHandle, AudioLinkTester, SongInfo, SongInfoUtils, HLSDownloader, IOUtils, usedownloadheaderscookies, usesearchheaderscookies, useparseheaderscookies, cookies2dict, cookies2string, optionalimport, optionalimportfrom
from ..utils.hosts import CLIENT_COOKIE_DOMAINS, cookiesallowedforurl, obtainhostname


'''BaseMusicClientKwargs'''
class BaseMusicClientKwargs(TypedDict, total=False):
    search_size_per_source: int
    auto_set_proxies: bool
    random_update_ua: bool
    enable_search_curl_cffi: bool
    enable_parse_curl_cffi: bool
    enable_download_curl_cffi: bool
    maintain_session: bool
    logger_handle: LoggerHandle
    disable_print: bool
    work_dir: str
    max_retries: int
    freeproxy_settings: dict
    default_search_cookies: dict | str
    default_download_cookies: dict | str
    default_parse_cookies: dict | str
    strict_limit_search_size_per_page: bool
    search_size_per_page: int
    quark_parser_config: dict
    cookie_domains: list | set | tuple
    request_timeout: tuple | float


'''AudioAwareColumn'''
class AudioAwareColumn(ProgressColumn):
    def __init__(self):
        super(AudioAwareColumn, self).__init__()
        self._download_col = DownloadColumn()
    '''render'''
    def render(self, task: Task):
        kind = task.fields.get("kind", "download")
        if kind == "overall": completed = int(task.completed); total = int(task.total) if task.total is not None else 0; return Text(f"{completed}/{total} audios")
        elif kind == "hls": completed = int(task.completed); total = int(task.total) if task.total is not None else 0; return Text(f"{completed}/{total} segments")
        else: return self._download_col.render(task)


'''BaseMusicClient'''
class BaseMusicClient():
    source = 'BaseMusicClient'
    def __init__(self, search_size_per_source: int = 5, auto_set_proxies: bool = False, random_update_ua: bool = False, enable_search_curl_cffi: bool = False, enable_parse_curl_cffi: bool = False, enable_download_curl_cffi: bool = False, maintain_session: bool = False, logger_handle: LoggerHandle = None, disable_print: bool = False, work_dir: str = 'musicdl_outputs', 
                 max_retries: int = 3, freeproxy_settings: dict = None, default_search_cookies: dict | str = None, default_download_cookies: dict | str = None, default_parse_cookies: dict | str = None, strict_limit_search_size_per_page: bool = True, search_size_per_page: int = 10, quark_parser_config: dict = None, cookie_domains=None, request_timeout=(10, 30)):
        # set up work dir
        IOUtils.touchdir(work_dir)
        # search size
        self.search_size_per_source = search_size_per_source
        self.search_size_per_page = min(search_size_per_source, search_size_per_page)
        self.strict_limit_search_size_per_page = strict_limit_search_size_per_page
        # pyfreeproxy
        self.auto_set_proxies = auto_set_proxies
        self.freeproxy_settings = dict(freeproxy_settings or {})
        freeproxy = optionalimportfrom('freeproxy', 'freeproxy')
        if TYPE_CHECKING: from freeproxy import freeproxy as freeproxy
        (default_freeproxy_settings := dict(disable_print=True, proxy_sources=['ProxiflyProxiedSession'], max_tries=20, init_proxied_session_cfg={})).update(self.freeproxy_settings)
        self.proxied_session_client = freeproxy.ProxiedSessionClient(**default_freeproxy_settings) if auto_set_proxies else None
        # logger handle
        self.disable_print = disable_print
        self.logger_handle = logger_handle if logger_handle else LoggerHandle()
        # work dir
        self.work_dir = work_dir
        # whether maintain session
        self.maintain_session = maintain_session
        # max http request retries
        self.max_retries = max(max_retries, 1)
        self.request_timeout = request_timeout
        self._tls = threading.local()
        self.cookie_domains = set(cookie_domains) if cookie_domains else set(CLIENT_COOKIE_DOMAINS.get(self.source, set()))
        # headers and ua trick
        self.random_update_ua = random_update_ua
        self.default_search_headers = {'User-Agent': UserAgent().random}
        self.default_download_headers = {'User-Agent': UserAgent().random}
        self.default_parse_headers = {'User-Agent': UserAgent().random}
        self.default_headers = self.default_search_headers
        # cookies
        self.default_search_cookies = cookies2dict(default_search_cookies)
        self.default_download_cookies = cookies2dict(default_download_cookies)
        self.default_parse_cookies = cookies2dict(default_parse_cookies)
        self.default_cookies = self.default_search_cookies
        # curl cffi trick
        self.enable_search_curl_cffi = enable_search_curl_cffi
        self.enable_download_curl_cffi = enable_download_curl_cffi
        self.enable_parse_curl_cffi = enable_parse_curl_cffi
        self.enable_curl_cffi = self.enable_search_curl_cffi
        self.cc_impersonates = self._listccimpersonates() if (enable_search_curl_cffi or enable_download_curl_cffi or enable_parse_curl_cffi) else None
        # quark parser settings
        self.quark_parser_config = quark_parser_config or {}
        self.quark_default_download_headers = {'user-agent': 'Mozilla/5.0 (Windows NT 10.0; WOW64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/94.0.4606.71 Safari/537.36 Core/1.94.225.400 QQBrowser/12.2.5544.400', 'origin': 'https://pan.quark.cn', 'referer': 'https://pan.quark.cn/', 'accept-language': 'zh-CN,zh;q=0.9'}
        self.quark_default_download_cookies = {} # placeholder for future potential changes in quark, useless now
        # init requests.Session
        self._initsession()
    '''_listccimpersonates'''
    def _listccimpersonates(self):
        curl_cffi = optionalimport('curl_cffi')
        root = Path(curl_cffi.__file__).resolve().parent
        exts = {".py", ".so", ".pyd", ".dll", ".dylib"}
        pat = re.compile(rb"\b(?:chrome|edge|safari|firefox|tor)(?:\d+[a-z_]*|_android|_ios)?\b")
        return sorted({m.decode("utf-8", "ignore") for p in root.rglob("*") if p.suffix in exts for m in pat.findall(p.read_bytes())})
    '''_initsession'''
    def _initsession(self):
        if not hasattr(self, '_tls'): self._tls = threading.local()
        if not hasattr(self, 'cookie_domains'): self.cookie_domains = set(CLIENT_COOKIE_DOMAINS.get(getattr(self, 'source', ''), set()))
        if not hasattr(self, 'default_headers'): self.default_headers = {}
        if not hasattr(self, 'default_download_headers'): self.default_download_headers = {}
        if not hasattr(self, 'default_download_cookies'): self.default_download_cookies = {}
        if not hasattr(self, 'enable_curl_cffi'): self.enable_curl_cffi = False
        if not hasattr(self, 'maintain_session'): self.maintain_session = False
        # Thread-local session: concurrent search/download threads never
        # share or replace each other's session/headers.
        if getattr(self._tls, 'session', None) is not None and self.maintain_session:
            return self._tls.session
        curl_cffi = optionalimport('curl_cffi') if self.enable_curl_cffi else None
        session = curl_cffi.requests.Session() if (self.enable_curl_cffi and curl_cffi) else requests.Session()
        session.headers.update(copy.deepcopy(self.default_headers))
        self._tls.session = session
        if getattr(self, 'audio_link_tester', None) is None:
            try:
                self.audio_link_tester = AudioLinkTester(headers=copy.deepcopy(self.default_download_headers), cookies=copy.deepcopy(self.default_download_cookies), allowed_cookie_domains=set(self.cookie_domains))
            except TypeError:
                self.audio_link_tester = AudioLinkTester(headers=copy.deepcopy(self.default_download_headers), cookies=copy.deepcopy(self.default_download_cookies))
        else:
            try:
                self.audio_link_tester.cookies = copy.deepcopy(self.default_download_cookies)
                self.audio_link_tester.allowed_cookie_domains = tuple(sorted(self.cookie_domains))
            except Exception:
                pass
        if getattr(self, 'quark_audio_link_tester', None) is None:
            try:
                self.quark_audio_link_tester = AudioLinkTester(headers=copy.deepcopy(self.quark_default_download_headers), cookies={}, allowed_cookie_domains={'quark.cn'})
            except TypeError:
                self.quark_audio_link_tester = AudioLinkTester(headers=copy.deepcopy(self.quark_default_download_headers), cookies={})
        return session
    @property
    def session(self):
        return self._initsession()
    @session.setter
    def session(self, value):
        self._tls.session = value
    def _mode_cookies_headers(self, mode):
        ctx = getattr(self, '_tls_context', None)
        if ctx is not None and getattr(ctx, 'mode', None) == mode and hasattr(ctx, 'default_cookies'):
            return ctx.default_cookies, ctx.default_headers, getattr(ctx, 'enable_curl_cffi', False)
        if mode == 'download': return self.default_download_cookies, self.default_download_headers, self.enable_download_curl_cffi
        if mode == 'parse': return self.default_parse_cookies, self.default_parse_headers, self.enable_parse_curl_cffi
        return self.default_search_cookies, self.default_search_headers, self.enable_search_curl_cffi
    def _sanitize_request_kwargs(self, url, kwargs, mode='search'):
        kwargs = dict(kwargs or {})
        default_cookies, default_headers, enable_curl = self._mode_cookies_headers(mode)
        # TLS is always verified in core paths.
        kwargs['verify'] = True
        kwargs.setdefault('timeout', self.request_timeout)
        headers = dict(kwargs.get('headers') or default_headers or {})
        # Strip sensitive headers when the target is outside cookie domains.
        if not cookiesallowedforurl(url, self.cookie_domains):
            headers = {k: v for k, v in headers.items() if str(k).lower() not in {'cookie', 'authorization'}}
        kwargs['headers'] = headers
        explicit = 'cookies' in kwargs
        cookies = cookies2dict(kwargs.get('cookies')) if explicit else dict(default_cookies or {})
        if self.auto_set_proxies and not explicit:
            cookies = {}
        if cookies and not cookiesallowedforurl(url, self.cookie_domains):
            cookies = {}
        kwargs['cookies'] = cookies
        if enable_curl and 'impersonate' not in kwargs and self.cc_impersonates:
            kwargs['impersonate'] = random.choice(self.cc_impersonates)
        return kwargs
    '''_constructsearchurls'''
    def _constructsearchurls(self, keyword: str, rule: dict = None, request_overrides: dict = None) -> list:
        raise NotImplementedError('not to be implemented')
    '''_constructuniqueworkdir'''
    def _constructuniqueworkdir(self, keyword: str, sort_by_search_kwd_and_time: bool = True) -> str:
        time_stamp = datetime.now().strftime("%Y-%m-%d-%H-%M-%S")
        IOUtils.touchdir((work_dir := sanitize_filepath(os.path.join(self.work_dir, self.source, f'{time_stamp} {keyword}') if sort_by_search_kwd_and_time else os.path.join(self.work_dir, self.source))))
        return work_dir
    '''_removeduplicates'''
    def _removeduplicates(self, song_infos: list[SongInfo] = None) -> list[SongInfo]:
        unique_song_infos, identifiers = [], set()
        for song_info in song_infos:
            if song_info.identifier in identifiers: continue
            identifiers.add(song_info.identifier); unique_song_infos.append(song_info)
        return unique_song_infos
    '''_search'''
    @usesearchheaderscookies
    def _search(self, keyword: str = '', search_url: str = '', request_overrides: dict = None, song_infos: list = [], progress: Progress = None, progress_id: int = 0):
        raise NotImplementedError('not be implemented')
    '''search'''
    @usesearchheaderscookies
    def search(self, keyword: str, num_threadings: int = 5, request_overrides: dict = None, rule: dict = None, main_process_context: Progress = None, main_progress_id: int = None, main_progress_lock: Lock = None) -> list[SongInfo]:
        # logging
        self.logger_handle.info(f'Start to search music files using {self.source}.', disable_print=self.disable_print)
        # construct search urls
        search_urls = self._constructsearchurls(keyword=keyword, rule=dict(rule or {}), request_overrides=(request_overrides := dict(request_overrides or {})))
        # multi threadings for searching music files
        owns_progress = True if main_process_context is None else False
        if owns_progress: main_process_context = Progress(TextColumn("{task.description}"), BarColumn(bar_width=None), MofNCompleteColumn(), TimeRemainingColumn(), refresh_per_second=10); main_process_context.__enter__()
        try:
            main_progress_lock = Lock() if main_progress_lock is None else main_progress_lock
            with main_progress_lock:
                progress_id = main_process_context.add_task(f"{self.source}.search >>> Completed (0/{len(search_urls)}) Search URLs", total=len(search_urls))
                if main_progress_id is not None:
                    cur_total = main_process_context.tasks[main_progress_id].total or 0
                    main_process_context.update(main_progress_id, total=cur_total + len(search_urls))
                    main_process_context.update(main_progress_id, description=f"Search From Sources >>> Completed ({int(main_process_context.tasks[main_progress_id].completed)}/{cur_total + len(search_urls)}) Search URLs")
            submitted_tasks = []; song_infos: dict[str, list[SongInfo]] = {}
            with ThreadPoolExecutor(max_workers=num_threadings) as pool:
                for search_url_idx, search_url in enumerate(search_urls): song_infos[str(search_url_idx)] = []; submitted_tasks.append(pool.submit(self._search, keyword, search_url, request_overrides, song_infos[str(search_url_idx)], main_process_context))
                for future in as_completed(submitted_tasks):
                    try:
                        future.result()
                    except Exception as err:
                        self.logger_handle.error(f'{self.source}.search page failed (Error: {err})', disable_print=self.disable_print)
                    with main_progress_lock:
                        main_process_context.advance(progress_id, 1); num_searched_urls = int(main_process_context.tasks[progress_id].completed)
                        main_process_context.update(progress_id, description=f"{self.source}.search >>> Completed ({num_searched_urls}/{len(search_urls)}) Search URLs")
                        main_progress_id is not None and main_process_context.advance(main_progress_id, 1)
                        main_progress_id is not None and main_process_context.update(main_progress_id, description=f"Search From Sources >>> Completed ({int(main_process_context.tasks[main_progress_id].completed)}/{int(main_process_context.tasks[main_progress_id].total or 0)}) Search URLs")
            song_infos, work_dir, work_dir_to_song_info = self._removeduplicates(song_infos=list(chain.from_iterable(song_infos.values()))), self._constructuniqueworkdir(keyword=keyword), defaultdict(list)
            for song_info in song_infos:
                if not isinstance(song_info, SongInfo) or not song_info.with_valid_download_url: continue
                song_info.work_dir, episodes = work_dir, song_info.episodes if isinstance(song_info.episodes, list) else []
                work_dir_to_song_info[song_info.work_dir].append(song_info.todict())
                for eps_info in episodes: eps_info.work_dir = sanitize_filepath(os.path.join(work_dir, f"{song_info.song_name} - {song_info.singers}")); IOUtils.touchdir(eps_info.work_dir)
            # logging and save search results
            work_dir_for_logging = ', '.join(list(set([k for k, _ in work_dir_to_song_info.items()])))
            [self._savetojson(items, os.path.join(w, "search_results.json")) for w, items in work_dir_to_song_info.items()]
            self.logger_handle.info(f'Finished searching music files from {self.source}. Search results have been saved to {work_dir_for_logging}, valid items: {len(song_infos)}.', disable_print=self.disable_print)
            # return
            return song_infos
        finally:
            if owns_progress: main_process_context.__exit__(None, None, None)
    '''_download'''
    @usedownloadheaderscookies
    def _download(self, song_info: SongInfo, request_overrides: dict = None, downloaded_song_infos: list[SongInfo] = [], progress: Progress = None, song_progress_id: int = 0, auto_supplement_song: bool = True):
        # init
        song_info, request_overrides = copy.deepcopy(song_info), copy.deepcopy(request_overrides or {})
        song_info._save_path = sanitize_filepath(song_info.save_path); song_info.work_dir = os.path.dirname(song_info.save_path); IOUtils.touchdir(song_info.work_dir)
        # hls
        if song_info.protocol.upper() in {'HLS'}:
            try:
                hls_downloader = HLSDownloader(output_dir=song_info.work_dir, proxies=request_overrides.pop('proxies', {}) or self._autosetproxies(), headers=song_info.default_download_headers or request_overrides.pop('headers', {}) or self.default_headers, cookies=(song_info.default_download_cookies or request_overrides.pop('cookies', {}) or self.default_download_cookies) if cookiesallowedforurl(song_info.download_url, self.cookie_domains) else {}, logger_handle=self.logger_handle, verify_tls=True, timeout=request_overrides.pop('timeout', (10, 30)), disable_print=self.disable_print, request_overrides=request_overrides, allowed_cookie_domains=set(self.cookie_domains))
                hls_downloader.download(song_info.download_url, song_info.save_path, quality='best', keep_temp=False, remux=True, progress=progress, progress_id=song_progress_id)
                downloaded_song_infos.append(SongInfoUtils.supplsonginfothensavelyricsthenwritetags(song_info, logger_handle=self.logger_handle, disable_print=self.disable_print) if auto_supplement_song else song_info)
            except Exception as err:
                try:
                    part = song_info.save_path + '.part'
                    if os.path.exists(part): os.remove(part)
                except Exception:
                    pass
                progress.update(song_progress_id, description=f"{self.source}._download >>> {(song_info.song_name or '')[:15] + '...' if len(song_info.song_name or '') > 18 else (song_info.song_name or '')[:18]} (Error: {err})")
                self.logger_handle.error(f"{self.source}._download >>> {song_info.song_name[:15] + '...' if len(song_info.song_name) > 18 else song_info.song_name[:18]} (Error: {err})", disable_print=self.disable_print)
        # http with pre downloaded contents
        elif song_info.protocol.upper() in {'HTTP'} and song_info.downloaded_contents:
            try:
                progress.update(song_progress_id, total=(total_size := len(song_info.downloaded_contents)))
                part_path = song_info.save_path + '.part'
                with open(part_path, "wb") as fp: fp.write(song_info.downloaded_contents)
                os.replace(part_path, song_info.save_path)
                progress.advance(song_progress_id, total_size)
                progress.update(song_progress_id, description=f"{self.source}._download >>> {song_info.song_name[:15] + '...' if len(song_info.song_name) > 18 else song_info.song_name[:18]} (Success)")
                downloaded_song_infos.append(SongInfoUtils.supplsonginfothensavelyricsthenwritetags(song_info, logger_handle=self.logger_handle, disable_print=self.disable_print) if auto_supplement_song else song_info)
            except Exception as err:
                try:
                    part = song_info.save_path + '.part'
                    if os.path.exists(part): os.remove(part)
                except Exception:
                    pass
                progress.update(song_progress_id, description=f"{self.source}._download >>> {(song_info.song_name or '')[:15] + '...' if len(song_info.song_name or '') > 18 else (song_info.song_name or '')[:18]} (Error: {err})")
                self.logger_handle.error(f"{self.source}._download >>> {song_info.song_name[:15] + '...' if len(song_info.song_name) > 18 else song_info.song_name[:18]} (Error: {err})", disable_print=self.disable_print)
        # naive http download
        elif song_info.protocol.upper() in {'HTTP'}:
            try:
                if song_info.default_download_headers: request_overrides['headers'] = song_info.default_download_headers
                if song_info.default_download_cookies: request_overrides['cookies'] = song_info.default_download_cookies
                request_overrides.pop('verify', None)
                part_path = song_info.save_path + '.part'
                with self.get(song_info.download_url, stream=True, _mode='download', **request_overrides) as resp:
                    resp.raise_for_status()
                    total_size, chunk_size, downloaded_size = int(float(resp.headers.get("Content-Length", 0) or 0)), song_info.chunk_size or 1024 * 1024, 0
                    progress.update(song_progress_id, total=total_size if total_size > 0 else None)
                    first_chunk = b''
                    with open(part_path, "wb") as fp:
                        for chunk in resp.iter_content(chunk_size=chunk_size):
                            if not chunk: continue
                            if not first_chunk: first_chunk = chunk[:512]
                            fp.write(chunk); downloaded_size += len(chunk)
                            downloading_text = "%0.2fMB/%0.2fMB" % (downloaded_size / 1024 / 1024, total_size / 1024 / 1024) if total_size > 0 else "%0.2fMB" % (downloaded_size / 1024 / 1024)
                            progress.update(song_progress_id, description=f"{self.source}._download >>> {song_info.song_name[:15] + '...' if len(song_info.song_name or '') > 18 else (song_info.song_name or '')[:18]} (Downloading: {downloading_text})")
                    if total_size > 0 and downloaded_size != total_size:
                        raise IOError(f'incomplete download: got {downloaded_size} of {total_size} bytes')
                    head = first_chunk.lstrip().lower()
                    if downloaded_size == 0 or head.startswith((b'<!doctype html', b'<html', b'<?xml')):
                        raise IOError('downloaded content looks like an HTML/XML error page, not audio')
                    os.replace(part_path, song_info.save_path)
                progress.update(song_progress_id, description=f"{self.source}._download >>> {song_info.song_name[:15] + '...' if len(song_info.song_name or '') > 18 else (song_info.song_name or '')[:18]} (Success)")
                downloaded_song_infos.append(SongInfoUtils.supplsonginfothensavelyricsthenwritetags(song_info, logger_handle=self.logger_handle, disable_print=self.disable_print) if auto_supplement_song else song_info)
            except Exception as err:
                try:
                    part = song_info.save_path + '.part'
                    if os.path.exists(part): os.remove(part)
                except Exception:
                    pass
                progress.update(song_progress_id, description=f"{self.source}._download >>> {(song_info.song_name or '')[:15] + '...' if len(song_info.song_name or '') > 18 else (song_info.song_name or '')[:18]} (Error: {err})")
                self.logger_handle.error(f"{self.source}._download >>> {song_info.song_name[:15] + '...' if len(song_info.song_name) > 18 else song_info.song_name[:18]} (Error: {err})", disable_print=self.disable_print)
        # return
        return downloaded_song_infos
    '''download'''
    @usedownloadheaderscookies
    def download(self, song_infos: list[SongInfo], num_threadings: int = 5, request_overrides: dict = None, auto_supplement_song: bool = True) -> list[SongInfo]:
        # logging
        self.logger_handle.info(f'Start to download music files using {self.source}.', disable_print=self.disable_print)
        song_infos = [song_info for song_info in song_infos if song_info.with_valid_download_url and song_info.ext in AudioLinkTester.VALID_AUDIO_EXTS]
        # multi threadings for downloading music files
        columns = [SpinnerColumn(), TextColumn("{task.description}"), BarColumn(bar_width=None), TaskProgressColumn(), AudioAwareColumn(), TransferSpeedColumn(), TimeRemainingColumn()]
        with Progress(*columns, refresh_per_second=20, expand=True) as progress:
            songs_progress_id, song_progress_ids, submitted_tasks = progress.add_task(f"{self.source}.download >>> Completed (0/{len(song_infos)}) SongInfos", total=len(song_infos), kind='overall'), [], []; downloaded_song_infos: list[SongInfo] = []
            for _, song_info in enumerate(song_infos):
                desc = f"{self.source}.download >>> {song_info.song_name[:15] + '...' if len(song_info.song_name) > 18 else song_info.song_name[:18]} (Preparing)"
                song_progress_ids.append(progress.add_task(desc, total=None, kind='download'))
            with ThreadPoolExecutor(max_workers=num_threadings) as pool:
                for song_progress_id, song_info in zip(song_progress_ids, song_infos): submitted_tasks.append(pool.submit(self._download, song_info, dict(request_overrides or {}), downloaded_song_infos, progress, song_progress_id, auto_supplement_song))
                for future in as_completed(submitted_tasks):
                    try: future.result()
                    except Exception as err: self.logger_handle.error(f'{self.source}.download task failed (Error: {err})', disable_print=self.disable_print)
                    progress.advance(songs_progress_id, 1); progress.update(songs_progress_id, description=f"{self.source}.download >>> Completed ({int(progress.tasks[songs_progress_id].completed)}/{len(song_infos)}) SongInfos")
        # logging and save download results
        work_dir_to_song_info, work_dir_for_logging = defaultdict(list), ', '.join(list(set([str(s.work_dir) for s in downloaded_song_infos])))
        for song_info in downloaded_song_infos:
            if not isinstance(song_info, SongInfo) or not song_info.with_valid_download_url: continue
            work_dir_to_song_info[song_info.work_dir].append(song_info.todict())
        [(IOUtils.touchdir(w), self._savetojson(items, os.path.join(w, "download_results.json"))) for w, items in work_dir_to_song_info.items()]
        self.logger_handle.info(f'Finished downloading music files from {self.source}. Download results have been saved to {work_dir_for_logging}, valid downloads: {len(downloaded_song_infos)}.', disable_print=self.disable_print)
        # return
        return downloaded_song_infos
    '''parseplaylist'''
    @useparseheaderscookies
    def parseplaylist(self, playlist_url: str, request_overrides: dict = None) -> list[SongInfo]:
        raise NotImplementedError(f'Not supported now to parse playlist from {self.source}')
    '''_autosetproxies'''
    def _autosetproxies(self) -> dict:
        if not self.auto_set_proxies: return {}
        try: proxies = self.proxied_session_client.getrandomproxy()
        except Exception as err: self.logger_handle.error(f'{self.source}._autosetproxies >>> freeproxy lib failed to auto fetch proxies (Error: {err})', disable_print=self.disable_print); proxies = {}
        return proxies
    '''_request'''
    def _request(self, method, url, **kwargs):
        mode = kwargs.pop('_mode', getattr(getattr(self, '_tls_context', None), 'mode', None) or (getattr(self._tls, 'mode', 'search') if hasattr(self, '_tls') else 'search'))
        kwargs = self._sanitize_request_kwargs(url, kwargs, mode=mode)
        proxies = kwargs.pop('proxies', None)
        if proxies is None and self.auto_set_proxies:
            proxies = self._autosetproxies()
            # Never send default cookies through free proxies.
            kwargs['cookies'] = {}
        last_err = None
        for attempt in range(self.max_retries):
            session = self._initsession()
            if self.random_update_ua:
                kwargs['headers'] = {**kwargs.get('headers', {}), 'User-Agent': UserAgent().random}
            try:
                resp = session.request(method, url, proxies=proxies, **kwargs)
                if resp.status_code in {408, 425, 429, 500, 502, 503, 504} and attempt + 1 < self.max_retries:
                    resp.close()
                    time.sleep(min(8.0, 0.5 * (2 ** attempt)))
                    continue
                resp.raise_for_status()
                return resp
            except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as err:
                last_err = err
                if attempt + 1 < self.max_retries:
                    time.sleep(min(8.0, 0.5 * (2 ** attempt)))
                    continue
                raise
            except requests.exceptions.HTTPError:
                raise
            except requests.exceptions.RequestException as err:
                last_err = err
                raise
        raise last_err or RuntimeError(f'{self.source}.{method.lower()} failed for {obtainhostname(str(url))}')
    '''get'''
    def get(self, url, **kwargs):
        return self._request('GET', url, **kwargs)
    '''post'''
    def post(self, url, **kwargs):
        return self._request('POST', url, **kwargs)
    '''_savetojson'''
    def _savetojson(self, data, file_path, auto_sanitize=True):
        if auto_sanitize: file_path = sanitize_filepath(file_path)
        tmp_path = file_path + '.tmp'
        with open(tmp_path, 'w', encoding='utf-8') as fp:
            json.dump(data, fp, ensure_ascii=False, default=str)
        os.replace(tmp_path, file_path)
    # Backwards-compatible alias (now JSON, never pickle).
    _savetopkl = _savetojson
