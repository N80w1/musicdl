# Security notes

musicdl talks to many music platforms and, for some sources, to unofficial
third-party parser/download sites. Treat every source as untrusted network
input.

## Data sent to third parties

- Search keywords, song/playlist IDs and your IP address are sent to the
  selected platform and, for sources that use them, to unofficial parser
  APIs. Only enable sources you trust.
- User cookies are only sent to the owning platform's allowlisted domains
  (see `CLIENT_COOKIE_DOMAINS` in `musicdl/modules/utils/hosts.py`).
  Cookies and `Authorization` headers are stripped for other hosts,
  including third-party parser and download hosts.
- TLS certificate verification is always on in core download/search paths.
  Some legacy platform endpoints are plain HTTP; cookies are not sent to
  non-allowlisted hosts, but plain-HTTP traffic itself is not confidential.

## Cookies and credentials

- Never commit real cookies or API keys. Search/download result files are
  JSON and are redacted (no cookies, sensitive headers, raw payloads or
  downloaded bytes).
- Cookie cache files are JSON written atomically with `0600` permissions
  where supported. Pickle caches from older versions are not read.

## Removed hard-coded material

The following previously hard-coded credentials/material were removed.
Affected paths now read optional user-supplied configuration and fail
gracefully when it is absent:

| Environment variable | Used by |
| --- | --- |
| `MUSICDL_NETEASE_MUSIC_U` | NetEase default cookie (optional) |
| `MUSICDL_THIRDPARTY_API_KEY` | Third-party parser APIs that previously used embedded request keys (NetEase/QQ/Kugou/Kuwo parser paths) |
| `MUSICDL_HAPPI_TOKEN` | Happi lyrics API |
| `MUSICDL_MUSIXMATCH_API_KEY` | Musixmatch lyrics API |
| `MUSICDL_YOUTUBE_API_KEY` | YouTube Data API paths that need a key |
| `MUSICDL_WVD_PATH` / `MUSICDL_WVD_BASE64` | User-supplied Widevine device file for Apple/TIDAL paths that need one |
| `MUSICDL_SODA_X_MEDUSA` | Soda/Qishui path if it requires that token |

Sources that relied on the removed embedded keys or the bundled `.wvd`
device file may stop working until you supply your own configuration.
That is intentional: embedded credentials cannot be trusted or rotated.

## Quark transfer opt-in

Quark share parsing can transfer files into your own Quark drive
("来自：分享") before downloading. This only happens when you explicitly
set `quark_parser_config={"cookies": ..., "allow_transfer": True}`.
Without `allow_transfer`, transfer is refused. Transferred files remain
in your drive until you delete them.

## Free proxies

`auto_set_proxies` is off by default. Free proxies are untrusted: when it
is enabled, default cookies are not sent through them, but search terms
and traffic metadata can still be observed by the proxy operator.

## Community verification callbacks

Qobuz/TIDAL community verification uses a localhost callback with an
exact `state` check. musicdl no longer rewrites operating-system URL
scheme handlers (Windows registry, Linux mimeapps, macOS LaunchServices).

## Reporting

Do not paste real cookies, tokens or session files into issues or logs.
Log output redacts common credential query parameters, but review logs
before sharing them.
