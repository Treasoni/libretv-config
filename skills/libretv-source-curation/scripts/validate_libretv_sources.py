#!/usr/bin/env python3
"""Validate LibreTV-SourceList JSON files and optionally probe sources."""

from __future__ import annotations

import argparse
import concurrent.futures
import ipaddress
import json
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)
VOD_KEYS = ("name", "url", "detail", "isAdult")
LIVE_KEYS = ("name", "url", "epg")


def is_public_host(host: str) -> bool:
    host = (host or "").strip().lower().rstrip(".")
    if not host:
        return False
    if host in {"localhost", "0.0.0.0"} or host.endswith((".localhost", ".local", ".internal")):
        return False
    try:
        address = ipaddress.ip_address(host)
    except ValueError:
        return "." in host
    return address.is_global


def validate_url(value: object, field: str, errors: list[str], *, strict_path: bool = False) -> None:
    if not isinstance(value, str) or not value.strip():
        errors.append(f"{field}: must be a non-empty string")
        return
    value = value.strip()
    parsed = urllib.parse.urlsplit(value)
    if parsed.scheme not in {"http", "https"}:
        errors.append(f"{field}: must use http or https: {value}")
        return
    if not parsed.hostname or not is_public_host(parsed.hostname):
        errors.append(f"{field}: host must be public: {value}")
    if parsed.username or parsed.password:
        errors.append(f"{field}: credentials are not allowed: {value}")
    if strict_path and parsed.path.endswith("/"):
        errors.append(f"{field}: remove trailing slash: {value}")
    query = urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
    if any(key.lower() == "ac" for key, _ in query):
        errors.append(f"{field}: remove ac query parameter: {value}")
    if any(key.lower() == "url" and value2.startswith(("http://", "https://")) for key, value2 in query):
        errors.append(f"{field}: proxy wrapper is not an Apple CMS endpoint: {value}")


def check_sources(items: object, label: str, errors: list[str], *, limit: int = 100) -> list[dict]:
    if not isinstance(items, list):
        errors.append(f"{label}: must be an array")
        return []
    if len(items) > limit:
        errors.append(f"{label}: {len(items)} entries exceed limit {limit}")
    seen: dict[str, int] = {}
    valid: list[dict] = []
    for index, item in enumerate(items):
        where = f"{label}[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{where}: must be an object")
            continue
        unknown = sorted(set(item) - set(VOD_KEYS))
        if unknown:
            errors.append(f"{where}: unknown fields: {', '.join(unknown)}")
        if "name" in item and not isinstance(item["name"], str):
            errors.append(f"{where}.name: must be a string")
        validate_url(item.get("url"), f"{where}.url", errors, strict_path=True)
        if "detail" in item and item["detail"] not in (None, ""):
            validate_url(item["detail"], f"{where}.detail", errors)
        if "isAdult" in item and not isinstance(item["isAdult"], bool):
            errors.append(f"{where}.isAdult: must be boolean")
        url = item.get("url")
        if isinstance(url, str):
            key = url.strip().lower()
            if key in seen:
                errors.append(f"{where}.url: duplicate of {label}[{seen[key]}]")
            else:
                seen[key] = index
                valid.append(item)
    return valid


def check_live_sources(items: object, label: str, errors: list[str], *, limit: int = 50) -> list[dict]:
    if not isinstance(items, list):
        errors.append(f"{label}: must be an array")
        return []
    if len(items) > limit:
        errors.append(f"{label}: {len(items)} entries exceed limit {limit}")
    seen: dict[str, int] = {}
    valid: list[dict] = []
    for index, item in enumerate(items):
        where = f"{label}[{index}]"
        if not isinstance(item, dict):
            errors.append(f"{where}: must be an object")
            continue
        unknown = sorted(set(item) - set(LIVE_KEYS))
        if unknown:
            errors.append(f"{where}: unknown fields: {', '.join(unknown)}")
        if "name" in item and not isinstance(item["name"], str):
            errors.append(f"{where}.name: must be a string")
        validate_url(item.get("url"), f"{where}.url", errors)
        if "epg" in item and item["epg"] not in (None, ""):
            validate_url(item["epg"], f"{where}.epg", errors)
        url = item.get("url")
        if isinstance(url, str):
            key = url.strip().lower()
            if key in seen:
                errors.append(f"{where}.url: duplicate of {label}[{seen[key]}]")
            else:
                seen[key] = index
                valid.append(item)
    return valid


def check_catalog(items: list, label: str, errors: list[str]) -> list[dict]:
    if not items or not all(isinstance(item, dict) and "baseUrl" in item for item in items):
        return []
    if any(isinstance(item, dict) and "url" in item for item in items):
        errors.append(f"{label}: do not mix baseUrl and url entries")
        return []
    seen: dict[str, int] = {}
    valid: list[dict] = []
    for index, item in enumerate(items):
        where = f"{label}[{index}]"
        if item.get("enabled", True) is False:
            continue
        validate_url(item.get("baseUrl"), f"{where}.baseUrl", errors, strict_path=True)
        base = item.get("baseUrl")
        if isinstance(base, str):
            key = base.strip().lower()
            if key in seen:
                errors.append(f"{where}.baseUrl: duplicate of {label}[{seen[key]}]")
            else:
                seen[key] = index
                valid.append(item)
    return valid


def detect_kind(document: object, requested: str) -> str:
    if isinstance(document, dict):
        return "sourcelist"
    if requested != "auto":
        return requested
    if isinstance(document, list) and document:
        if all(isinstance(item, dict) and "baseUrl" in item for item in document):
            return "catalog"
        if any(isinstance(item, dict) and ("detail" in item or "isAdult" in item) for item in document):
            return "sources"
        if any(isinstance(item, dict) and "epg" in item for item in document):
            return "live"
    return "sources"


def parse_document(path: Path, requested_kind: str) -> tuple[str, object, list[str], list[dict], list[dict]]:
    errors: list[str] = []
    try:
        document = json.loads(path.read_text(encoding="utf-8-sig"))
    except Exception as exc:
        return "invalid", None, [f"{path}: invalid JSON: {exc}"], [], []
    kind = detect_kind(document, requested_kind)
    sources: list[dict] = []
    lives: list[dict] = []
    if kind == "sourcelist":
        if not isinstance(document, dict):
            errors.append(f"{path}: expected object")
        else:
            unknown = sorted(set(document) - {"name", "version", "sources", "liveSources"})
            if unknown:
                errors.append(f"{path}: unknown top-level fields: {', '.join(unknown)}")
            if "name" in document and not isinstance(document["name"], str):
                errors.append(f"{path}: name must be a string")
            if "version" in document and document["version"] != 2:
                errors.append(f"{path}: version should be 2")
            if "sources" not in document and "liveSources" not in document:
                errors.append(f"{path}: missing sources and liveSources")
            if "sources" in document:
                sources = check_sources(document["sources"], f"{path}:sources", errors, limit=100)
            if "liveSources" in document:
                lives = check_live_sources(document["liveSources"], f"{path}:liveSources", errors, limit=50)
    elif kind == "sources":
        sources = check_sources(document, f"{path}:sources", errors, limit=100)
    elif kind == "live":
        lives = check_live_sources(document, f"{path}:liveSources", errors, limit=50)
    elif kind == "catalog":
        if not isinstance(document, list):
            errors.append(f"{path}: expected array")
        else:
            check_catalog(document, f"{path}:catalog", errors)
    else:
        errors.append(f"{path}: unknown kind {kind}")
    return kind, document, errors, sources, lives


def fetch_text(url: str, timeout: float, limit: int) -> tuple[int, str, str]:
    request = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "*/*"})
    context = ssl.create_default_context()
    with urllib.request.urlopen(request, timeout=timeout, context=context) as response:
        status = getattr(response, "status", 200)
        body = response.read(limit)
        encoding = response.headers.get_content_charset() or "utf-8"
        return status, body.decode(encoding, errors="replace"), response.geturl()


def build_url(api: str, params: dict[str, str]) -> str:
    parsed = urllib.parse.urlsplit(api)
    query = [(key, value) for key, value in urllib.parse.parse_qsl(parsed.query, keep_blank_values=True) if key.lower() not in {"ac", "wd", "ids"}]
    query.extend(params.items())
    return urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, parsed.path, urllib.parse.urlencode(query), parsed.fragment))


def probe_vod(item: dict, timeout: float) -> tuple[bool, str]:
    url = item["url"]
    started = time.monotonic()
    last_error = "no results"
    for keyword in ("test", "爱情", "我"):
        try:
            status, text, _ = fetch_text(build_url(url, {"ac": "videolist", "wd": keyword}), timeout, 2_000_000)
        except Exception as exc:
            return False, f"search error: {exc}"
        if status != 200:
            last_error = f"HTTP {status}"
            continue
        try:
            data = json.loads(text.lstrip("\ufeff"))
        except Exception:
            return False, "search returned non-JSON"
        items = data.get("list") if isinstance(data, dict) else None
        if not isinstance(items, list) or not items:
            last_error = "empty search"
            continue
        first = items[0] if isinstance(items[0], dict) else {}
        vod_id = first.get("vod_id") or first.get("id")
        if vod_id is None:
            last_error = "missing vod_id"
            continue
        try:
            _, detail_text, _ = fetch_text(build_url(url, {"ac": "videolist", "ids": str(vod_id)}), timeout, 2_000_000)
            detail = json.loads(detail_text.lstrip("\ufeff"))
        except Exception as exc:
            last_error = f"detail error: {exc}"
            continue
        detail_items = detail.get("list") if isinstance(detail, dict) else None
        if not isinstance(detail_items, list) or not detail_items:
            last_error = "empty detail"
            continue
        play_url = str(detail_items[0].get("vod_play_url") or "")
        if "http://" not in play_url and "https://" not in play_url:
            last_error = "no playable URL"
            continue
        elapsed = int((time.monotonic() - started) * 1000)
        return True, f"{len(items)} hits, playable detail, {elapsed}ms"
    return False, last_error


def probe_live(item: dict, timeout: float) -> tuple[bool, str]:
    url = item["url"]
    started = time.monotonic()
    try:
        status, text, final_url = fetch_text(url, max(timeout, 25.0), 8_000_000)
    except Exception as exc:
        return False, f"fetch error: {exc}"
    if status != 200:
        return False, f"HTTP {status}"
    stripped = text.lstrip("\ufeff").lstrip()
    if not stripped.startswith("#EXTM3U"):
        if "#genre#" in text[:4000]:
            return False, "TXT channel list, not M3U"
        return False, "missing #EXTM3U header"
    channels = stripped.count("#EXTINF")
    if channels == 0:
        return False, "no #EXTINF channels"
    elapsed = int((time.monotonic() - started) * 1000)
    return True, f"{channels} channels, {elapsed}ms, {final_url}"


def probe_items(items: list[dict], kind: str, timeout: float, workers: int) -> tuple[int, int]:
    if not items:
        return 0, 0
    probe = probe_vod if kind == "sources" else probe_live
    failures = 0
    successes = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as executor:
        futures = {executor.submit(probe, item, timeout): item for item in items}
        for future in concurrent.futures.as_completed(futures):
            item = futures[future]
            try:
                ok, message = future.result()
            except Exception as exc:
                ok, message = False, f"probe error: {exc}"
            name = item.get("name") or urllib.parse.urlsplit(item.get("url", "")).hostname
            status = "OK" if ok else "FAIL"
            print(f"[{status}] {kind} {name} | {item.get('url')} | {message}")
            if ok:
                successes += 1
            else:
                failures += 1
    return successes, failures


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", type=Path, help="LibreTV JSON files to validate")
    parser.add_argument("--kind", choices=("auto", "sources", "live", "catalog"), default="auto")
    parser.add_argument("--probe", action="store_true", help="probe VOD search/detail or live M3U availability")
    parser.add_argument("--timeout", type=float, default=15.0)
    parser.add_argument("--workers", type=int, default=6)
    args = parser.parse_args()

    schema_errors: list[str] = []
    probe_sources: list[tuple[str, dict]] = []
    probe_lives: list[tuple[str, dict]] = []
    for path in args.paths:
        kind, _, errors, sources, lives = parse_document(path, args.kind)
        schema_errors.extend(errors)
        if errors:
            for error in errors:
                print(f"[ERROR] {error}")
            continue
        if isinstance(json.loads(path.read_text(encoding="utf-8-sig")), dict):
            print(f"[OK] {path}: SourceList v2, sources={len(sources)}, liveSources={len(lives)}")
        elif kind == "catalog":
            print(f"[OK] {path}: catalog")
        else:
            print(f"[OK] {path}: {kind} array, count={len(sources) + len(lives)}")
        probe_sources.extend((path.name, item) for item in sources)
        probe_lives.extend((path.name, item) for item in lives)

    probe_failures = 0
    if args.probe and not schema_errors:
        successes, failures = probe_items([item for _, item in probe_sources], "sources", args.timeout, args.workers)
        probe_failures += failures
        print(f"probe sources: {successes} ok, {failures} failed")
        successes, failures = probe_items([item for _, item in probe_lives], "live", args.timeout, args.workers)
        probe_failures += failures
        print(f"probe live: {successes} ok, {failures} failed")

    if schema_errors:
        print(f"schema: {len(schema_errors)} error(s)", file=sys.stderr)
        return 1
    if probe_failures:
        print(f"probe: {probe_failures} failure(s)", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
