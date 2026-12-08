import json
import os
import stat
import subprocess
import sys

import pytest
import requests

from musicdl.modules.sources.base import BaseMusicClient
from musicdl.modules.utils.cookies import cachecookies
from musicdl.modules.utils.data import SongInfo


class FakeResp:
    status_code = 200
    headers = {}
    def raise_for_status(self):
        return None
    def close(self):
        pass
    def __enter__(self):
        return self
    def __exit__(self, *args):
        return False


class FakeSession:
    def __init__(self, outcomes):
        self.outcomes = list(outcomes)
        self.calls = []
        self.headers = {}
    def request(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


class NeteaseLike(BaseMusicClient):
    source = 'NeteaseMusicClient'


def make_client(tmp_path, **kwargs):
    kwargs.setdefault('work_dir', str(tmp_path))
    kwargs.setdefault('maintain_session', True)
    kwargs.setdefault('disable_print', True)
    return NeteaseLike(**kwargs)


def test_cookies_only_sent_to_allowed_domains(tmp_path):
    client = make_client(tmp_path, default_search_cookies={'MUSIC_U': 'x'})
    session = FakeSession([FakeResp(), FakeResp()])
    client._tls.session = session
    client.get('https://music.163.com/api')
    client.get('https://third-party.example/api')
    assert session.calls[0][2]['cookies'] == {'MUSIC_U': 'x'}
    assert session.calls[1][2]['cookies'] == {}
    assert session.calls[1][2]['verify'] is True
    assert 'timeout' in session.calls[1][2]


def test_explicit_cookies_also_domain_checked(tmp_path):
    client = make_client(tmp_path)
    session = FakeSession([FakeResp()])
    client._tls.session = session
    client.get('https://evil.example/', cookies={'a': 'b'})
    assert session.calls[0][2]['cookies'] == {}


def test_retry_preserves_proxies_and_timeout(tmp_path, monkeypatch):
    monkeypatch.setattr('musicdl.modules.sources.base.time.sleep', lambda *_: None)
    client = make_client(tmp_path, max_retries=3)
    session = FakeSession([requests.exceptions.ConnectionError('boom'), FakeResp()])
    client._tls.session = session
    proxies = {'https': 'http://127.0.0.1:8080'}
    client.get('https://music.163.com/api', proxies=proxies)
    assert [c[2]['proxies'] for c in session.calls] == [proxies, proxies]
    assert all('timeout' in c[2] for c in session.calls)


def test_cachecookies_json_first_use_and_permissions(tmp_path):
    path = tmp_path / 'cookies.json'
    cachecookies('client', str(path), {'a': 'b'})
    assert json.loads(path.read_text()) == {'client': {'a': 'b'}}
    if os.name == 'posix':
        assert stat.S_IMODE(path.stat().st_mode) == 0o600


def test_songinfo_todict_redacted_and_json_serializable():
    info = SongInfo(song_name='s', source='NeteaseMusicClient', ext='mp3',
                    download_url='https://music.163.com/x.mp3',
                    default_download_cookies={'MUSIC_U': 'secret'},
                    default_download_headers={'Authorization': 'secret', 'User-Agent': 'ua'},
                    raw_data={'token': 'secret'}, downloaded_contents=b'123')
    data = info.todict()
    text = json.dumps(data)
    assert 'secret' not in text
    assert 'default_download_cookies' not in data
    assert 'downloaded_contents' not in data


def test_save_path_does_not_overwrite_and_ext_none(tmp_path):
    existing = tmp_path / 'song - id.mp3'
    existing.write_bytes(b'old')
    info = SongInfo(song_name='song', identifier='id', ext='mp3', work_dir=str(tmp_path))
    assert info.save_path != str(existing)
    assert existing.read_bytes() == b'old'
    info2 = SongInfo(song_name='x', identifier='y', ext=None, work_dir=str(tmp_path))
    assert info2.save_path.endswith('.mp3')


class ProgressStub:
    def update(self, *args, **kwargs):
        pass
    def advance(self, *args, **kwargs):
        pass


class DownloadResp(FakeResp):
    def __init__(self, body):
        self.body = body
        self.headers = {'Content-Length': str(len(body))}
    def iter_content(self, chunk_size=8192):
        yield self.body


def test_atomic_download_and_html_rejection(tmp_path, monkeypatch):
    client = make_client(tmp_path)
    body = b'ID3' + b'\x00' * 100
    monkeypatch.setattr(client, 'get', lambda *a, **k: DownloadResp(body))
    info = SongInfo(song_name='song', identifier='id', ext='mp3', work_dir=str(tmp_path),
                    download_url='https://music.163.com/x.mp3',
                    download_url_status={'ok': True})
    out = []
    client._download(info, {}, out, ProgressStub(), 0, auto_supplement_song=False)
    assert len(out) == 1
    saved = list(tmp_path.glob('*.mp3'))
    assert len(saved) == 1 and saved[0].read_bytes() == body
    assert not list(tmp_path.glob('*.part'))

    monkeypatch.setattr(client, 'get', lambda *a, **k: DownloadResp(b'<html>error</html>'))
    info2 = SongInfo(song_name='bad', identifier='id2', ext='mp3', work_dir=str(tmp_path),
                     download_url='https://music.163.com/y.mp3',
                     download_url_status={'ok': True})
    out2 = []
    client._download(info2, {}, out2, ProgressStub(), 0, auto_supplement_song=False)
    assert out2 == []
    assert not list(tmp_path.glob('*.part'))


def test_musicclient_download_dict_and_unknown_source(tmp_path):
    from musicdl.musicdl import MusicClient
    client = MusicClient.__new__(MusicClient)
    received = []
    class FakeClient:
        def download(self, song_infos, num_threadings, request_overrides):
            received.extend(song_infos)
            return song_infos
    class Logger:
        def warning(self, *args, **kwargs):
            pass
    client.music_clients = {'NeteaseMusicClient': FakeClient()}
    client.clients_threadings = {'NeteaseMusicClient': 1}
    client.requests_overrides = {'NeteaseMusicClient': {}}
    client.logger_handle = Logger()
    result = client.download([
        {'source': 'NeteaseMusicClient', 'song_info': {'song_name': 's', 'source': 'NeteaseMusicClient', 'ext': 'mp3', 'download_url': 'https://music.163.com/x.mp3'}},
        {'source': 'UnknownClient', 'song_info': {'song_name': 'x', 'source': 'UnknownClient'}},
    ])
    assert len(result) == 1
    assert isinstance(received[0], SongInfo)


def test_lazy_sources_import():
    code = "import sys; import musicdl.modules.sources; assert 'musicdl.modules.sources.qq' not in sys.modules; print('lazy-ok')"
    result = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, timeout=60)
    assert result.returncode == 0, result.stderr
    assert 'lazy-ok' in result.stdout
