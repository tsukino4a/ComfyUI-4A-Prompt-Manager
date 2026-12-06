"""Persistent virtual wildcard collections stored under ``.pm4a/collections.json``.

Virtual collections map a single ``@name`` wildcard key to multiple existing
folders, files, or other collections without duplicating any files on disk.
"""

from __future__ import annotations

import json
import os
import re
import threading
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Iterable, Mapping, Optional

try:
    from ..support.i18n import tr
    from .library_metadata import metadata_dir
except ImportError:  # standalone preview
    from storage.library_metadata import metadata_dir  # type: ignore
    from support.i18n import tr  # type: ignore

COLLECTIONS_FILE_NAME = "collections.json"
COLLECTIONS_VERSION = 1
COLLECTION_PREFIX = "@"
VALID_SOURCE_TYPES = frozenset({"folder", "file", "collection"})
MAX_COLLECTION_NAME_LEN = 120

_INVALID_NAME_RE = re.compile(r'[/\\*<>:"|?\r\n\t]|__')
_lock = threading.RLock()


class CollectionError(RuntimeError):
    """Raised when the collections file cannot be read or written safely."""


def _normalize_key(value: str) -> str:
    return value.strip().replace("\\", "/").replace(" ", "-").strip("/").lower()


def collections_path(root: Path) -> Path:
    return metadata_dir(root) / COLLECTIONS_FILE_NAME


def is_collection_key(key: str) -> bool:
    normalized = _normalize_key(key)
    return (
        normalized.startswith(COLLECTION_PREFIX)
        and len(normalized) > len(COLLECTION_PREFIX)
        and "/" not in normalized
    )


def validate_collection_name(name: str) -> tuple[str, str]:
    """Validate display name and return ``(clean_name, normalized_key)``."""
    if not isinstance(name, str):
        raise ValueError(tr("虚拟合集名称必须是字符串"))
    cleaned = name.strip()
    if cleaned.startswith(COLLECTION_PREFIX):
        cleaned = cleaned[len(COLLECTION_PREFIX) :].strip()
    if not cleaned:
        raise ValueError(tr("请输入虚拟合集名称"))
    if len(cleaned) > MAX_COLLECTION_NAME_LEN:
        raise ValueError(
            tr("虚拟合集名称不能超过 {limit} 个字符", limit=MAX_COLLECTION_NAME_LEN)
        )
    if _INVALID_NAME_RE.search(cleaned):
        raise ValueError(tr("虚拟合集名称不能包含 /、\\、*、__ 或非法字符"))
    if cleaned.startswith("."):
        raise ValueError(tr("虚拟合集名称不能以点开头"))
    normalized = COLLECTION_PREFIX + _normalize_key(cleaned)
    if not is_collection_key(normalized):
        raise ValueError(tr("虚拟合集名称无效"))
    return cleaned, normalized


def _parse_source_item(
    item: Any, *, strict: bool
) -> Optional[tuple[str, str]]:
    if not isinstance(item, dict):
        if strict:
            raise ValueError(tr("虚拟合集来源格式无效"))
        return None
    src_type = str(item.get("type") or "").strip().lower()
    raw_key = item.get("key")
    if src_type not in VALID_SOURCE_TYPES or not isinstance(raw_key, str):
        if strict:
            raise ValueError(tr("虚拟合集来源类型或路径无效"))
        return None
    key = _normalize_key(raw_key)
    if not key:
        if strict:
            raise ValueError(tr("虚拟合集来源路径不能为空"))
        return None
    if src_type == "collection" and not is_collection_key(key):
        if strict:
            raise ValueError(tr("引用的虚拟合集键无效：{key}", key=raw_key))
        return None
    return src_type, key


def _normalize_sources_list(
    raw_sources: Iterable[Any], *, strict: bool
) -> list[dict[str, str]]:
    cleaned: list[dict[str, str]] = []
    seen: set[tuple[str, str]] = set()
    for item in raw_sources:
        parsed = _parse_source_item(item, strict=strict)
        if parsed is None or parsed in seen:
            continue
        seen.add(parsed)
        cleaned.append({"type": parsed[0], "key": parsed[1]})
    return cleaned


def validate_sources(raw_sources: Any) -> list[dict[str, str]]:
    """Validate and deduplicate exact ``(type, key)`` pairs preserving order."""
    if not isinstance(raw_sources, list):
        raise ValueError(tr("虚拟合集来源必须是数组"))
    return _normalize_sources_list(raw_sources, strict=True)


def detect_cycle(
    collections: Mapping[str, Mapping[str, Any]],
    target_key: str,
    candidate_sources: Iterable[Mapping[str, Any]],
) -> Optional[list[str]]:
    """Return a cycle path if ``target_key`` referencing ``candidate_sources`` loops."""
    graph: dict[str, list[str]] = {}
    for key, record in collections.items():
        if key == target_key:
            continue
        graph[key] = [
            str(src.get("key") or "")
            for src in (record.get("sources") or [])
            if isinstance(src, Mapping) and src.get("type") == "collection"
        ]
    graph[target_key] = [
        str(src.get("key") or "")
        for src in candidate_sources
        if isinstance(src, Mapping) and src.get("type") == "collection"
    ]

    visited: set[str] = set()
    stack: list[str] = []
    on_stack: set[str] = set()

    def dfs(node: str) -> Optional[list[str]]:
        visited.add(node)
        stack.append(node)
        on_stack.add(node)
        for nxt in graph.get(node, ()):
            if nxt in on_stack:
                idx = stack.index(nxt)
                return stack[idx:] + [nxt]
            if nxt not in visited and nxt in graph:
                loop = dfs(nxt)
                if loop:
                    return loop
        stack.pop()
        on_stack.remove(node)
        return None

    return dfs(target_key)


def _normalize_loaded_record(key: str, raw: Mapping[str, Any]) -> Optional[dict[str, Any]]:
    norm_key = _normalize_key(key)
    if not is_collection_key(norm_key):
        return None
    name = str(raw.get("name") or norm_key[len(COLLECTION_PREFIX) :]).strip()
    if not name:
        name = norm_key[len(COLLECTION_PREFIX) :]
    sources_raw = raw.get("sources")
    sources = (
        _normalize_sources_list(sources_raw, strict=False)
        if isinstance(sources_raw, list)
        else []
    )
    dedupe = bool(raw.get("dedupe", True))
    record: dict[str, Any] = {
        "key": norm_key,
        "name": name,
        "sources": sources,
        "dedupe": dedupe,
    }
    if isinstance(raw.get("updated_at"), str):
        record["updated_at"] = raw["updated_at"]
    return record


def load_collections(root: Path) -> dict[str, dict[str, Any]]:
    """Load all virtual collections from ``.pm4a/collections.json``."""
    with _lock:
        path = collections_path(root)
        if not path.is_file():
            return {}
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeError, json.JSONDecodeError) as exc:
            raise CollectionError(
                tr("虚拟合集文件无法读取：{path} ({error})", path=path, error=exc)
            ) from exc
        if not isinstance(raw, dict) or not isinstance(raw.get("collections"), dict):
            raise CollectionError(tr("虚拟合集文件格式无效：{path}", path=path))
        result: dict[str, dict[str, Any]] = {}
        for key, value in raw["collections"].items():
            if not isinstance(key, str) or not isinstance(value, dict):
                continue
            rec = _normalize_loaded_record(key, value)
            if rec is not None:
                result[rec["key"]] = rec
        return result


def save_collections(
    root: Path,
    collections: Mapping[str, Mapping[str, Any]],
) -> None:
    """Atomically persist all virtual collections to ``.pm4a/collections.json``."""
    with _lock:
        path = collections_path(root)
        path.parent.mkdir(parents=True, exist_ok=True)
        serialized: dict[str, dict[str, Any]] = {}
        for key in sorted(collections):
            rec = collections[key]
            serialized[key] = {
                "name": str(rec.get("name") or key[len(COLLECTION_PREFIX) :]),
                "sources": [
                    {"type": str(src["type"]), "key": str(src["key"])}
                    for src in (rec.get("sources") or [])
                    if isinstance(src, Mapping)
                ],
                "dedupe": bool(rec.get("dedupe", True)),
                "updated_at": str(
                    rec.get("updated_at")
                    or datetime.now().astimezone().isoformat(timespec="seconds")
                ),
            }
        payload = {
            "version": COLLECTIONS_VERSION,
            "collections": serialized,
        }
        temporary = path.with_name(f".{path.name}.{uuid.uuid4().hex}.tmp")
        try:
            with temporary.open("w", encoding="utf-8", newline="\n") as handle:
                json.dump(payload, handle, ensure_ascii=False, indent=2, sort_keys=True)
                handle.write("\n")
            os.replace(temporary, path)
        finally:
            temporary.unlink(missing_ok=True)


def remap_sources_in_memory(
    collections: dict[str, dict[str, Any]],
    *,
    folder_moves: Mapping[str, str] | None = None,
    file_moves: Mapping[str, str] | None = None,
    collection_moves: Mapping[str, str] | None = None,
) -> bool:
    """Rewrite source keys in place after renames/moves; return True if changed."""
    folder_moves = folder_moves or {}
    file_moves = file_moves or {}
    collection_moves = collection_moves or {}
    if not folder_moves and not file_moves and not collection_moves:
        return False

    # Sort folder moves longest-prefix first for exact nested matching.
    folder_prefixes = sorted(
        ((old, new) for old, new in folder_moves.items() if old and old != new),
        key=lambda pair: len(pair[0]),
        reverse=True,
    )

    def remap_folder_key(key: str) -> str:
        if key in folder_moves:
            return folder_moves[key]
        for old_prefix, new_prefix in folder_prefixes:
            if key.startswith(old_prefix + "/"):
                return new_prefix + key[len(old_prefix) :]
        return key

    changed = False
    for record in collections.values():
        old_sources = record.get("sources") or []
        new_sources: list[dict[str, str]] = []
        seen: set[tuple[str, str]] = set()
        record_changed = False
        for src in old_sources:
            src_type = str(src.get("type") or "")
            src_key = str(src.get("key") or "")
            next_key = src_key
            if src_type == "folder":
                next_key = remap_folder_key(src_key)
            elif src_type == "file":
                next_key = file_moves.get(src_key, src_key)
            elif src_type == "collection":
                next_key = collection_moves.get(src_key, src_key)
            if next_key != src_key:
                record_changed = True
            pair = (src_type, next_key)
            if pair in seen:
                record_changed = True
                continue
            seen.add(pair)
            new_sources.append({"type": src_type, "key": next_key})
        if record_changed:
            record["sources"] = new_sources
            changed = True
    return changed
