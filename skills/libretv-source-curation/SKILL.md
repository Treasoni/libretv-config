---
name: libretv-source-curation
description: Convert user-provided video source repositories, TVBOX/LunaTV configs, Apple CMS APIs, and M3U playlists into validated LibreTV-SourceList v2 JSON files. Use when the user wants to import, merge, clean, validate, or refresh LibreTV data sources, generate libretv-sources.json or DEFAULT_SOURCES / DEFAULT_LIVE_SOURCES files, or check whether external sources are compatible with LibreTV.
---

# LibreTV Source Curation

Turn heterogeneous public source lists into files that LibreTV can import directly. The output is a LibreTV-SourceList v2 JSON document (or an env-ready JSON array), not a copy of the upstream repository.

Keep stable rules and schemas before dynamic source lists or probe output so repeated runs stay prompt-cache friendly.

## Output Contract

Default deliverables for a curation run:

| File | Contents |
| --- | --- |
| `libretv-sources.json` | Recommended non-adult VOD sources plus curated non-adult live sources. |
| `libretv-sources-all.json` | All validated VOD sources (adult entries keep `isAdult: true`) plus non-adult live sources. |
| `libretv-sources-adult.json` | Adult-only VOD sources plus adult-only live sources. |
| `libretv-live.json` | Non-adult live sources only. |
| `libretv-default-sources.json` | JSON array for `DEFAULT_SOURCES` (recommended non-adult VOD). |
| `libretv-default-live-sources.json` | JSON array for `DEFAULT_LIVE_SOURCES` (recommended live). |

Top-level schema:

```json
{
  "name": "List display name",
  "version": 2,
  "sources": [
    {
      "name": "Source name",
      "url": "https://example.com/api.php/provide/vod",
      "detail": "https://example.com",
      "isAdult": false
    }
  ],
  "liveSources": [
    {
      "name": "Live name",
      "url": "https://example.com/list.m3u",
      "epg": "https://example.com/epg.xml.gz"
    }
  ]
}
```

Read [references/libretv-format.md](references/libretv-format.md) for field rules, limits, conversion mappings, and probe semantics.

## Compatibility Triage

Classify every input before converting it:

- **LibreTV-SourceList JSON**: keep `sources` and `liveSources`, normalize URLs, revalidate.
- **TVBOX single-repo config**: import `sites[]` with `type: 1` Apple CMS JSON APIs, or entries with omitted/`0` type whose `api` contains `api.php/provide/vod` and is not `/at/xml`. Skip `searchable: 0`, Spider `type: 3` (`csp_*`, `.jar`, `.js`, `.py`), XML endpoints, and ordinary external JSON. Import `lives[]` only when the URL returns M3U; preserve `epg`; skip TXT channel lists and multi-repo configs whose top level is `urls`.
- **LunaTV / MoonTV config**: read `api_site` objects and map `api` to `url`, `detail` to `detail`, and `🔞` names to `isAdult: true`. Skip proxy wrappers such as `?url=...` unless the inner direct Apple CMS URL is extracted and validated.
- **Apple CMS API list**: test each endpoint directly; do not assume every URL ending in `provide/vod` is searchable.
- **M3U playlists**: live sources only. Require `#EXTM3U` and at least one `#EXTINF`.
- **Animeko `web-selector` sources** (`exportedMediaSourceDataList`): not compatible with LibreTV. LibreTV needs Apple CMS JSON APIs, not HTML selector scrapers. Do not invent an API URL; report the incompatibility instead.
- **TVBOX multi-repo / Base64 / compressed share links**: not directly importable. Ask for the single-repo JSON or a raw JSON URL.

## Pinned Upstreams

For the curated files in this repository, read `upstreams.json` at the repository root before refreshing sources. It pins the contributing repositories, branch names, snapshot commits, file paths, and contribution counts. Current primary upstreams are `hafrey1/LunaTV-config` for VOD and `youhunwl/TVAPP` for live; `qist/tvbox` is a secondary source and `MajoSissi/animeko-source` is incompatible. Treat `pinned_commit` as the last curated baseline, fetch the latest default-branch files for an update, and regenerate both the source lists and `libretv-settings*.json` backups.

## Curation Workflow

1. **Inventory and fetch.** Use the GitHub API tree or raw URLs to find configs, then fetch the relevant JSON/M3U files. Parse JSON5-like configs tolerantly: strip `//` and `/* */` comments outside strings and remove trailing commas before parsing. Preserve UTF-8 source names.
2. **Normalize.** Trim whitespace, remove trailing `/`, drop `ac` query parameters such as `?ac=list`, skip non-http(s) and private/local addresses, and dedupe by normalized URL. Strip display emoji and repetitive prefixes from names, but keep recognizable provider names. Keep `detail` from the source list when present; otherwise use the API host root.
3. **Mark adult content.** Treat `🔞`, known adult provider names/hosts, and adult-specific labels as `isAdult: true`. Keep adult entries out of the recommended file. `liveSources` has no `isAdult` field, so place adult M3U playlists only in the adult-only file and label their names clearly.
4. **Validate VOD.** For each candidate call `{url}?ac=videolist&wd=test`; if the API responds correctly but returns zero results, retry `爱情` and `我`. Require JSON, `list` array with results, then call `{url}?ac=videolist&ids={vod_id}` and verify `vod_play_url` contains an `http(s)://` playable URL. Reject non-JSON HTML, HTTP 403/429/5xx, empty `code` results, dummy play URLs, and page links that are not media streams. Record search/detail latency and result counts.
5. **Validate live.** Fetch each M3U URL and require `#EXTM3U` plus at least one `#EXTINF`. Reject `#genre#` TXT lists, HTML error pages, and one-channel stubs. Note pure-IPv6 and very large playlists so they can be placed in the full list instead of the recommended list. Validate optional XMLTV EPG URLs and keep `epg` only when usable.
6. **Curate tiers.** Remove obvious provider duplicates (same backend or play URL) from the recommended list. Exclude upstream entries annotated as known-bad (`无法搜索`, `暂不支持搜索`, `污染搜索结果`, `403`, `不稳定`, `无搜索结果`) unless a fresh probe proves the entry is healthy. Put unique validated normal sources in recommended; add the remaining unique validated normal entries and marked adult entries to the all file.
7. **Build and verify.** Write the JSON files with 2-space indentation and UTF-8, keep URLs unique within each array, and enforce LibreTV limits. Run the bundled validator before handoff:

```bash
python3 skills/libretv-source-curation/scripts/validate_libretv_sources.py \
  libretv-sources.json libretv-sources-all.json \
  libretv-sources-adult.json libretv-live.json \
  libretv-default-sources.json libretv-default-live-sources.json
```

Use `--kind live` or `--kind sources` when validating a single bare array that has no distinguishing fields. Add `--probe` to re-test network availability. Probe failures can be environment-specific (TLS/network/geo); report them explicitly rather than silently treating a source as healthy or dead.

## Curation Rules

- Never fabricate an Apple CMS endpoint from a website URL or scraper config.
- Never silently include an unvalidated source in the recommended list.
- Keep `sources` at or below 100 and `liveSources` at or below 50. `DEFAULT_SOURCES` supports at most 50 entries.
- Use only public `http://` or `https://` URLs. Remove trailing slashes from VOD API URLs.
- Deduplicate by URL; prefer one canonical provider endpoint over several aliases.
- Keep adult entries marked `isAdult: true` and isolated from the recommended file.
- Preserve provenance in the final report: which repositories contributed sources, which were skipped, and why.
- LibreTV fetches subscriptions server-side, so hosted JSON needs no CORS headers; it must return raw JSON, not Base64 or compressed wrappers.

## Reporting

In the handoff, list the generated files with VOD/live counts, the validation method and results, and skipped categories (for example Spider engines, XML endpoints, HTML scrapers, dead APIs, or incompatible Animeko sources). Mention the exact subscription or environment-variable usage when the user is ready to import.
