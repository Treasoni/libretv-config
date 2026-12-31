# LibreTV Data Source Format

## LibreTV-SourceList v2

```json
{
  "name": "My source list",
  "version": 2,
  "sources": [
    {
      "name": "Example VOD",
      "url": "https://example.com/api.php/provide/vod",
      "detail": "https://example.com",
      "isAdult": false
    }
  ],
  "liveSources": [
    {
      "name": "Example Live",
      "url": "https://example.com/list.m3u",
      "epg": "https://example.com/epg.xml.gz"
    }
  ]
}
```

### Top-level fields

| Field | Required | Notes |
| --- | --- | --- |
| `name` | No | Display name; defaults to subscription host when omitted. |
| `version` | No | Use `2` for new files. Imports ignore it. |
| `sources` | One of `sources`/`liveSources` | VOD sources, maximum 100. |
| `liveSources` | One of `sources`/`liveSources` | Live sources, maximum 50. |

A document with only `sources` is a VOD subscription; a document with only `liveSources` is a live-only subscription. Both missing is invalid.

### `sources[]`

| Field | Required | Rules |
| --- | --- | --- |
| `name` | No | Display name; defaults to URL host. |
| `url` | Yes | Public `http(s)` Apple CMS JSON API. Remove trailing `/` and stray `ac` parameters. |
| `detail` | No | Detail-page root used when the list API does not return play URLs. |
| `isAdult` | No | Boolean, default `false`; adult filtering applies when enabled. |

Supported endpoint contract:

```text
Search: {api}?ac=videolist&wd={keyword}
Detail: {api}?ac=videolist&ids={vod_id}
```

### `liveSources[]`

| Field | Required | Rules |
| --- | --- | --- |
| `name` | No | Display name; defaults to URL host. |
| `url` | Yes | Public `http(s)` M3U playlist. TXT genre lists are not supported. |
| `epg` | No | Public XMLTV `xml` / `xml.gz` URL. Invalid EPG is dropped while the live source remains. |

## Bare Arrays and Env Presets

- A bare array of `{ "name", "url", ... }` objects is accepted as VOD sources.
- An interface catalog is a bare array where every entry has `baseUrl` (optional `name`, `enabled`); do not mix `baseUrl` and `url` entries.
- `DEFAULT_SOURCES` expects a JSON array of `{name, url, detail?, isAdult?}` and accepts at most 50 entries.
- `DEFAULT_LIVE_SOURCES` expects a JSON array of `{name, url, epg?}`.
- `DEFAULT_SUBSCRIPTIONS` accepts URL strings or `{url, name?, refreshDays?}` objects and can point at a LibreTV-SourceList JSON, a TVBOX single-repo config, or an interface catalog.

## Upstream Conversion Map

| Upstream shape | LibreTV target | Action |
| --- | --- | --- |
| TVBOX `sites[]` `type: 1` Apple CMS | `sources[]` | Convert; skip `searchable: 0`. |
| TVBOX `sites[]` omitted/`0` with `api.php/provide/vod` | `sources[]` | Convert unless `/at/xml` or XML-style endpoint. |
| TVBOX Spider `type: 3`, `csp_*`, `.jar`, `.js`, `.py` | None | Skip; Node cannot run the Spider engine. |
| TVBOX `lives[]` `type: 0`/omitted M3U | `liveSources[]` | Convert and preserve `epg`. |
| TVBOX TXT channel lists / multi-repo `urls` | None | Skip; LibreTV live only supports M3U and single-repo configs. |
| LunaTV/MoonTV `api_site` | `sources[]` | Map `api` to `url`, `detail` to `detail`; map `🔞` to `isAdult: true`. |
| Proxy wrapper `?url=<direct>` | `sources[]` | Extract the inner direct Apple CMS URL and probe it; otherwise skip. |
| Animeko `web-selector` / `exportedMediaSourceDataList` | None | Incompatible HTML-selector format; report instead of inventing an API. |

## Probe Semantics

VOD probe:

1. Request `{url}?ac=videolist&wd=test`.
2. If the JSON is valid but `list` is empty, try `爱情` and `我`.
3. Require a non-empty `list` and `code: 1`-style success payload.
4. Request `{url}?ac=videolist&ids={first vod_id}`.
5. Require a playable `http(s)://` URL in `vod_play_url`.

Reject HTML error pages, non-JSON bodies, 403/429/5xx, empty searches, dummy `https://x.com/1.m3u8` placeholders, and page URLs that are not media streams.

Live probe:

1. Follow redirects and read the playlist.
2. Require the body to start with `#EXTM3U` after BOM/whitespace.
3. Require at least one `#EXTINF`.
4. Count channels and flag pure-IPv6 or very large playlists for the full list.

## Generated File Conventions

- Use UTF-8, 2-space indentation, and a trailing newline.
- Keep `name`, `version: 2`, `sources`, and `liveSources` in that order.
- Emit `detail` for every VOD source when known.
- Emit `epg` only when a verified XMLTV URL exists.
- Keep names unique enough to recognize providers without emoji prefixes.
- Keep adult VOD entries marked `isAdult: true`; keep adult live playlists in the adult-only file because live entries have no adult flag.
- Report counts and skipped categories after generation.
