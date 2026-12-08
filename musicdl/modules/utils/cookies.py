'''
Function:
    Implementation of Cookies Related Utils
'''
import os
import json
import tempfile
from http.cookies import SimpleCookie


'''cookies2dict'''
def cookies2dict(cookies: str | dict = None):
    if not cookies: return {}
    if isinstance(cookies, dict): return dict(cookies)
    if isinstance(cookies, str):
        c = SimpleCookie(); c.load(cookies)
        return {k: morsel.value for k, morsel in c.items()}
    raise TypeError(f'cookies type is "{type(cookies)}", expect cookies to "str" or "dict" or "None".')


'''cookies2string'''
def cookies2string(cookies: str | dict = None):
    if not cookies: return ""
    if isinstance(cookies, str): return cookies
    if isinstance(cookies, dict):
        c = SimpleCookie()
        for k, v in cookies.items(): c[k] = "" if v is None else str(v)
        return "; ".join(m.OutputString() for m in c.values())
    raise TypeError(f'cookies type is "{type(cookies)}", expect cookies to "str" or "dict" or "None".')


'''cachecookies'''
def cachecookies(client_name: str = '', cache_cookie_path: str = '', client_cookies: dict = None):
    """Cache cookies as JSON with 0600 permissions (never pickle)."""
    if not cache_cookie_path: raise ValueError('cache_cookie_path is required')
    cookies = {}
    if os.path.exists(cache_cookie_path):
        try:
            with open(cache_cookie_path, 'r', encoding='utf-8') as fp:
                loaded = json.load(fp)
            if isinstance(loaded, dict): cookies = loaded
        except (OSError, ValueError):
            cookies = {}
    cookies[client_name] = client_cookies or {}
    directory = os.path.dirname(os.path.abspath(cache_cookie_path))
    os.makedirs(directory, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix='.cookies-', dir=directory)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as fp:
            json.dump(cookies, fp, ensure_ascii=False)
        try: os.chmod(tmp_path, 0o600)
        except OSError: pass
        os.replace(tmp_path, cache_cookie_path)
        try: os.chmod(cache_cookie_path, 0o600)
        except OSError: pass
    finally:
        if os.path.exists(tmp_path):
            try: os.unlink(tmp_path)
            except OSError: pass
    return cookies
