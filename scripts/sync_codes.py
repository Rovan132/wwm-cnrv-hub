#!/usr/bin/env python3
"""Multi-source Where Winds Meet (燕雲十六聲) redeem code aggregator.

Pure Python 3 standard library only — zero external dependencies.
Supports automatic failover across remote JSON APIs, HTML regex scrapers,
and local manual overrides (`manual_codes.json`).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
CODES_PATH = ROOT_DIR / "codes.json"
MANUAL_PATH = ROOT_DIR / "manual_codes.json"
SOURCES_PATH = ROOT_DIR / "sources.json"
NEW_CODES_PATH = ROOT_DIR / "new_codes.json"

DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)

DEFAULT_YAR_SOURCE: dict[str, Any] = {
    "name": "yar_api",
    "type": "json_api",
    "enabled": True,
    "url": "https://codes.yar.gg/api/codes",
    "timeout": 10,
    "active_key": "active",
    "expired_key": "expired",
    "code_field": "code",
    "expires_field": "expiresAt",
    "added_field": "addedAt",
}

DISCORD_GOLD_COLOR = 0xD4AF37


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def format_iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(value: Any) -> datetime | None:
    if not value or not isinstance(value, str):
        return None
    text = value.strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(text)
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def normalize_code(raw: Any) -> str:
    if not isinstance(raw, str):
        return ""
    return raw.strip().upper()


def is_past(expires_at: str | None, now: datetime) -> bool:
    dt = parse_iso(expires_at)
    return dt is not None and dt <= now


def load_json_file(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    try:
        with path.open("r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception as exc:
        print(f"[WARN] Failed to load {path.name}: {exc}", file=sys.stderr)
        return default


def http_get_text(url: str, timeout: int = 10) -> str:
    req = urllib.request.Request(
        url,
        headers={
            "User-Agent": DEFAULT_USER_AGENT,
            "Accept": "application/json, text/html;q=0.9, */*;q=0.8",
        },
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        charset = resp.headers.get_content_charset() or "utf-8"
        return resp.read().decode(charset, errors="replace")


def parse_item(
    item: Any,
    source_name: str,
    now_iso: str,
    code_field: str = "code",
    added_field: str = "addedAt",
    expires_field: str = "expiresAt",
) -> dict[str, Any] | None:
    if isinstance(item, str):
        code = normalize_code(item)
        if not code:
            return None
        return {
            "code": code,
            "addedAt": now_iso,
            "expiresAt": None,
            "source": source_name,
        }
    if isinstance(item, dict):
        code = normalize_code(item.get(code_field) or item.get("code"))
        if not code:
            return None
        added_at = item.get(added_field) or item.get("addedAt") or now_iso
        expires_at = (
            item.get(expires_field)
            or item.get("expiresAt")
            or item.get("expiredAt")
            or None
        )
        return {
            "code": code,
            "addedAt": str(added_at) if added_at else now_iso,
            "expiresAt": str(expires_at) if expires_at else None,
            "source": str(item.get("source") or source_name),
        }
    return None


def fetch_json_api_source(
    cfg: dict[str, Any], now_iso: str
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    name = str(cfg.get("name") or "json_api")
    url = str(cfg.get("url") or "").strip()
    timeout = int(cfg.get("timeout", 10))
    if not url:
        raise ValueError(f"Source '{name}' missing url")

    raw_text = http_get_text(url, timeout=timeout)
    payload = json.loads(raw_text)

    active_key = str(cfg.get("active_key", "active"))
    expired_key = str(cfg.get("expired_key", "expired"))
    code_field = str(cfg.get("code_field", "code"))
    added_field = str(cfg.get("added_field", "addedAt"))
    expires_field = str(cfg.get("expires_field", "expiresAt"))

    raw_active: list[Any] = []
    raw_expired: list[Any] = []

    if isinstance(payload, list):
        raw_active = payload
    elif isinstance(payload, dict):
        a_val = payload.get(active_key, [])
        e_val = payload.get(expired_key, [])
        if isinstance(a_val, list):
            raw_active = a_val
        if isinstance(e_val, list):
            raw_expired = e_val
    else:
        raise ValueError(f"Unsupported JSON root type from '{name}'")

    active_items: list[dict[str, Any]] = []
    expired_items: list[dict[str, Any]] = []

    for item in raw_active:
        parsed = parse_item(
            item,
            source_name=name,
            now_iso=now_iso,
            code_field=code_field,
            added_field=added_field,
            expires_field=expires_field,
        )
        if parsed:
            active_items.append(parsed)

    for item in raw_expired:
        parsed = parse_item(
            item,
            source_name=name,
            now_iso=now_iso,
            code_field=code_field,
            added_field=added_field,
            expires_field=expires_field,
        )
        if parsed:
            expired_items.append(parsed)

    return active_items, expired_items


def fetch_html_regex_source(
    cfg: dict[str, Any], now_iso: str
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    name = str(cfg.get("name") or "html_regex")
    url = str(cfg.get("url") or "").strip()
    pattern = str(cfg.get("pattern") or "").strip()
    timeout = int(cfg.get("timeout", 10))
    if not url or not pattern:
        raise ValueError(f"Source '{name}' missing url or pattern")

    html = http_get_text(url, timeout=timeout)
    regex = re.compile(pattern)

    active_items: list[dict[str, Any]] = []
    seen: set[str] = set()
    for match in regex.finditer(html):
        raw_code = match.group(1) if match.lastindex else match.group(0)
        code = normalize_code(raw_code)
        if code and code not in seen:
            seen.add(code)
            active_items.append(
                {
                    "code": code,
                    "addedAt": now_iso,
                    "expiresAt": None,
                    "source": name,
                }
            )
    return active_items, []


def load_source_configs() -> list[dict[str, Any]]:
    data = load_json_file(SOURCES_PATH, None)
    if isinstance(data, dict) and isinstance(data.get("sources"), list):
        return [s for s in data["sources"] if isinstance(s, dict)]
    if isinstance(data, list):
        return [s for s in data if isinstance(s, dict)]
    return [DEFAULT_YAR_SOURCE]


def load_manual_codes(now_iso: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    data = load_json_file(MANUAL_PATH, {"active": [], "expired": []})
    if not isinstance(data, dict):
        return [], []
    active_items: list[dict[str, Any]] = []
    expired_items: list[dict[str, Any]] = []
    for item in data.get("active", []):
        parsed = parse_item(item, source_name="manual", now_iso=now_iso)
        if parsed:
            parsed["source"] = "manual"
            active_items.append(parsed)
    for item in data.get("expired", []):
        parsed = parse_item(item, source_name="manual", now_iso=now_iso)
        if parsed:
            parsed["source"] = "manual"
            expired_items.append(parsed)
    return active_items, expired_items


def normalize_entry(entry: dict[str, Any], now_iso: str) -> dict[str, Any]:
    return {
        "code": normalize_code(entry.get("code")),
        "addedAt": str(entry.get("addedAt") or now_iso),
        "expiresAt": str(entry["expiresAt"]) if entry.get("expiresAt") else None,
        "source": str(entry.get("source") or "unknown"),
    }


def merge_codes(
    prev_data: dict[str, Any],
    remote_active: list[dict[str, Any]],
    remote_expired: list[dict[str, Any]],
    manual_active: list[dict[str, Any]],
    manual_expired: list[dict[str, Any]],
    succeeded_remote_sources: list[str],
    now: datetime,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    now_iso = format_iso(now)

    prev_active_map: dict[str, dict[str, Any]] = {}
    prev_expired_map: dict[str, dict[str, Any]] = {}

    for item in prev_data.get("active", []) if isinstance(prev_data, dict) else []:
        if isinstance(item, dict) and normalize_code(item.get("code")):
            e = normalize_entry(item, now_iso)
            prev_active_map[e["code"]] = e

    for item in prev_data.get("expired", []) if isinstance(prev_data, dict) else []:
        if isinstance(item, dict) and normalize_code(item.get("code")):
            e = normalize_entry(item, now_iso)
            prev_expired_map[e["code"]] = e

    active_map: dict[str, dict[str, Any]] = {}
    expired_map: dict[str, dict[str, Any]] = dict(prev_expired_map)

    # Start with remote expired codes
    for item in remote_expired:
        code = item["code"]
        existing = prev_expired_map.get(code) or prev_active_map.get(code)
        added_at = existing["addedAt"] if existing else item["addedAt"]
        expired_map[code] = {
            "code": code,
            "addedAt": added_at,
            "expiresAt": item.get("expiresAt") or (existing.get("expiresAt") if existing else None),
            "source": item["source"],
        }

    # Add remote active codes (deduplicated by UPPER(TRIM))
    for item in remote_active:
        code = item["code"]
        existing = prev_active_map.get(code) or prev_expired_map.get(code)
        added_at = existing["addedAt"] if existing else item["addedAt"]
        entry = {
            "code": code,
            "addedAt": added_at,
            "expiresAt": item.get("expiresAt"),
            "source": item["source"],
        }
        if is_past(entry["expiresAt"], now):
            expired_map[code] = entry
            active_map.pop(code, None)
        else:
            if code not in active_map:
                active_map[code] = entry
            elif not active_map[code].get("expiresAt") and entry.get("expiresAt"):
                active_map[code]["expiresAt"] = entry["expiresAt"]
            expired_map.pop(code, None)

    # Preserve history for previously active codes:
    # - If at least one remote source succeeded, any previously-active code from
    #   a succeeded source (or no longer returned by active sources) is marked expired.
    # - If ALL remote sources failed, keep previously active codes active (unless past expiresAt).
    remote_ok = len(succeeded_remote_sources) > 0
    for code, prev_entry in prev_active_map.items():
        if code in active_map:
            continue
        if is_past(prev_entry.get("expiresAt"), now):
            expired_map[code] = prev_entry
        elif not remote_ok:
            active_map[code] = prev_entry
        else:
            # Vanished from active sources -> preserve as expired instead of deleting
            expired_map[code] = {
                "code": code,
                "addedAt": prev_entry["addedAt"],
                "expiresAt": prev_entry.get("expiresAt") or now_iso,
                "source": prev_entry["source"],
            }

    # Apply manual_codes.json overrides last so the author always has final say
    for item in manual_active:
        code = item["code"]
        existing = prev_active_map.get(code) or prev_expired_map.get(code)
        entry = {
            "code": code,
            "addedAt": existing["addedAt"] if existing else item["addedAt"],
            "expiresAt": item.get("expiresAt"),
            "source": "manual",
        }
        if is_past(entry["expiresAt"], now):
            expired_map[code] = entry
            active_map.pop(code, None)
        else:
            active_map[code] = entry
            expired_map.pop(code, None)

    for item in manual_expired:
        code = item["code"]
        existing = active_map.pop(code, None) or prev_active_map.get(code) or prev_expired_map.get(code)
        expired_map[code] = {
            "code": code,
            "addedAt": existing["addedAt"] if existing else item["addedAt"],
            "expiresAt": item.get("expiresAt") or (existing.get("expiresAt") if existing else now_iso),
            "source": "manual",
        }

    # Final safety pass: ensure no expired code remains in active and vice versa
    for code in list(active_map.keys()):
        if is_past(active_map[code].get("expiresAt"), now):
            expired_map[code] = active_map.pop(code)
        else:
            expired_map.pop(code, None)

    def sort_key(entry: dict[str, Any]) -> tuple[str, str]:
        return (entry.get("addedAt") or "", entry.get("code") or "")

    active_list = sorted(active_map.values(), key=sort_key, reverse=True)
    expired_list = sorted(expired_map.values(), key=sort_key, reverse=True)

    new_active = [e for e in active_list if e["code"] not in prev_active_map]
    return active_list, expired_list, new_active


def write_github_output(new_codes: list[dict[str, Any]]) -> None:
    gh_output = os.environ.get("GITHUB_OUTPUT")
    if not gh_output:
        return
    codes_text = ", ".join(item["code"] for item in new_codes)
    try:
        with open(gh_output, "a", encoding="utf-8") as fh:
            fh.write(f"new_count={len(new_codes)}\n")
            fh.write(f"new_codes_text={codes_text}\n")
    except Exception as exc:
        print(f"[WARN] Failed to write GITHUB_OUTPUT: {exc}", file=sys.stderr)


def send_discord_notification(
    webhook_url: str,
    new_codes: list[dict[str, Any]],
    total_active: int,
    now_iso: str,
) -> None:
    if not webhook_url or not new_codes:
        return

    lines: list[str] = []
    for item in new_codes[:30]:
        exp = item.get("expiresAt")
        exp_str = f"（到期：`{exp[:10]}`）" if isinstance(exp, str) and len(exp) >= 10 else ""
        lines.append(f"• `{item['code']}` {exp_str}".strip())

    if len(new_codes) > 30:
        lines.append(f"…以及另外 **{len(new_codes) - 30}** 組新序號")

    embed = {
        "title": f"🎁 燕雲十六聲｜發現 {len(new_codes)} 組新兌換碼！",
        "description": "\n".join(lines),
        "color": DISCORD_GOLD_COLOR,
        "fields": [
            {"name": "目前有效總數", "value": f"{total_active} 組", "inline": True},
            {"name": "更新時間 (UTC)", "value": now_iso, "inline": True},
        ],
        "footer": {"text": "WWM Redeem Codes Hub • 自動同步通知"},
        "timestamp": now_iso,
    }

    payload = json.dumps({"embeds": [embed]}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        webhook_url,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "User-Agent": DEFAULT_USER_AGENT,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            print(f"[INFO] Discord webhook notified (HTTP {resp.status}).")
    except Exception as exc:
        print(f"[WARN] Discord webhook notification failed: {exc}", file=sys.stderr)


def main() -> int:
    parser = argparse.ArgumentParser(description="Sync WWM redeem codes from multiple sources.")
    parser.add_argument(
        "--notify-discord",
        action="store_true",
        help="Send Discord webhook embed if DISCORD_WEBHOOK_URL is set and new active codes are found.",
    )
    args = parser.parse_args()

    now = utc_now()
    now_iso = format_iso(now)

    prev_data = load_json_file(CODES_PATH, {"active": [], "expired": []})
    source_configs = load_source_configs()

    remote_active: list[dict[str, Any]] = []
    remote_expired: list[dict[str, Any]] = []
    succeeded_remote_sources: list[str] = []

    for cfg in source_configs:
        if not cfg.get("enabled", True):
            continue
        name = str(cfg.get("name") or "unnamed")
        stype = str(cfg.get("type") or "json_api").strip().lower()
        try:
            if stype == "json_api":
                act, exp = fetch_json_api_source(cfg, now_iso)
            elif stype == "html_regex":
                act, exp = fetch_html_regex_source(cfg, now_iso)
            else:
                print(f"[WARN] Unknown source type '{stype}' for '{name}', skipping.", file=sys.stderr)
                continue
            remote_active.extend(act)
            remote_expired.extend(exp)
            succeeded_remote_sources.append(name)
            print(f"[OK] Source '{name}' ({stype}): {len(act)} active, {len(exp)} expired.")
        except (urllib.error.URLError, TimeoutError, ValueError, json.JSONDecodeError, re.error) as exc:
            print(f"[WARN] Source '{name}' failed: {exc}", file=sys.stderr)
        except Exception as exc:
            print(f"[WARN] Source '{name}' unexpected error: {exc}", file=sys.stderr)

    manual_active, manual_expired = load_manual_codes(now_iso)
    active_sources = list(succeeded_remote_sources)
    if MANUAL_PATH.exists():
        active_sources.append("manual")

    active_list, expired_list, new_active = merge_codes(
        prev_data=prev_data,
        remote_active=remote_active,
        remote_expired=remote_expired,
        manual_active=manual_active,
        manual_expired=manual_expired,
        succeeded_remote_sources=succeeded_remote_sources,
        now=now,
    )

    prev_active_norm = prev_data.get("active", []) if isinstance(prev_data, dict) else []
    prev_expired_norm = prev_data.get("expired", []) if isinstance(prev_data, dict) else []
    prev_sources_norm = prev_data.get("sources", []) if isinstance(prev_data, dict) else []

    data_changed = (
        not CODES_PATH.exists()
        or active_list != prev_active_norm
        or expired_list != prev_expired_norm
        or active_sources != prev_sources_norm
    )

    updated_at = now_iso if data_changed else str(prev_data.get("updatedAt") or now_iso)
    output_payload = {
        "updatedAt": updated_at,
        "sources": active_sources,
        "active": active_list,
        "expired": expired_list,
    }

    with CODES_PATH.open("w", encoding="utf-8", newline="\n") as fh:
        json.dump(output_payload, fh, ensure_ascii=False, indent=2)
        fh.write("\n")

    if new_active:
        with NEW_CODES_PATH.open("w", encoding="utf-8", newline="\n") as fh:
            json.dump(
                {
                    "updatedAt": now_iso,
                    "count": len(new_active),
                    "codes": new_active,
                },
                fh,
                ensure_ascii=False,
                indent=2,
            )
            fh.write("\n")
    elif NEW_CODES_PATH.exists():
        try:
            NEW_CODES_PATH.unlink()
        except OSError:
            pass

    write_github_output(new_active)

    print(
        f"[SUMMARY] Active: {len(active_list)} | Expired: {len(expired_list)} | "
        f"New Active: {len(new_active)} | Sources: {', '.join(active_sources) or 'none'}"
    )
    if new_active:
        preview = ", ".join(c["code"] for c in new_active[:10])
        suffix = f" (+{len(new_active) - 10} more)" if len(new_active) > 10 else ""
        print(f"[NEW] {preview}{suffix}")

    if args.notify_discord:
        webhook_url = os.environ.get("DISCORD_WEBHOOK_URL", "").strip()
        if webhook_url and new_active:
            send_discord_notification(webhook_url, new_active, len(active_list), now_iso)

    return 0


if __name__ == "__main__":
    sys.exit(main())
