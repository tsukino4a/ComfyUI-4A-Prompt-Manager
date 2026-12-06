"""Stateless wildcard resolution and expansion."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Iterable, Mapping

try:
    from ..domain import nai_to_anima, wildcard_syntax
    from ..storage.prompt_documents import copy_nai_payload, normalize_nai_payload
except ImportError:  # standalone preview
    from domain import nai_to_anima, wildcard_syntax  # type: ignore
    from storage.prompt_documents import (  # type: ignore
        copy_nai_payload,
        normalize_nai_payload,
    )


_ROOT_WILDCARD_KEY = "*"


def normalize_key(value: str) -> str:
    return value.strip().replace("\\", "/").replace(" ", "-").strip("/").lower()


def _natural_display_key(value: str) -> tuple[tuple[int, object], ...]:
    return tuple(
        (1, int(part)) if part.isdigit() else (0, part.casefold())
        for part in re.split(r"(\d+)", value.replace("\\", "/"))
        if part
    )


def _lora_text_of(value: Any) -> str:
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, dict):
        text = value.get("text", "")
        return text.strip() if isinstance(text, str) else ""
    return ""


def _append_nai_character_lines(base: Any, characters: Any, key: str) -> str:
    """Match send-to-Comfy flattening: ``charN:`` keeps the original index."""
    lines = [base.strip() if isinstance(base, str) else ""]
    if isinstance(characters, (list, tuple)):
        for index, character in enumerate(characters):
            if not isinstance(character, dict):
                continue
            text = character.get(key)
            if isinstance(text, str) and text.strip():
                lines.append(f"char{index + 1}: {text.strip()}")
    return "\n".join(line for line in lines if line)


def _comfy_card_text(primary: str, nai: Any, *, field: str) -> str:
    """Prefer stored Comfy text; otherwise flatten NAI text plus characters."""
    if isinstance(primary, str) and primary.strip():
        return primary
    payload = nai if isinstance(nai, Mapping) else {}
    text_key = "negative" if field == "negative" else "content"
    character_key = "negative" if field == "negative" else "positive"
    flattened = _append_nai_character_lines(
        payload.get(text_key),
        payload.get("characters"),
        character_key,
    )
    if not flattened:
        return ""
    try:
        return nai_to_anima.convert_prompt_tolerant(flattened).text
    except (TypeError, ValueError):
        return flattened


def _settings_of(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        return {"models": (), "parameters": {}, "double_sample_parameters": {}}
    models_raw = value.get("models") or []
    models = tuple(dict(entry) for entry in models_raw if isinstance(entry, dict))
    parameters = (
        dict(value["parameters"])
        if isinstance(value.get("parameters"), dict)
        else {}
    )
    double_sample = (
        dict(value["double_sample_parameters"])
        if isinstance(value.get("double_sample_parameters"), dict)
        else {}
    )
    return {
        "models": models,
        "parameters": parameters,
        "double_sample_parameters": double_sample,
    }


@dataclass(frozen=True)
class LibraryWildcardResolver:
    """Immutable, structured view of one loaded wildcard-library snapshot."""

    file_dict: Mapping[str, tuple[str, ...]]
    folder_entry_keys: Mapping[str, tuple[str, ...]]
    negative_dict: Mapping[str, str]
    display_paths: Mapping[str, str]
    lora_dict: Mapping[str, Any]
    settings_dict: Mapping[str, Any]
    candidate_dict: Mapping[str, tuple[wildcard_syntax.WildcardCandidate, ...]]
    folder_candidate_dict: Mapping[
        str, tuple[wildcard_syntax.WildcardCandidate, ...]
    ]
    nai_dict: Mapping[str, Any] = field(default_factory=dict)
    collection_defs: Mapping[str, Mapping[str, Any]] = field(
        default_factory=lambda: MappingProxyType({})
    )
    _collection_entry_cache: dict[str, tuple[str, ...]] = field(
        default_factory=dict, repr=False, compare=False
    )
    _collection_candidate_cache: dict[
        str, tuple[wildcard_syntax.WildcardCandidate, ...]
    ] = field(default_factory=dict, repr=False, compare=False)

    @classmethod
    def from_indexes(
        cls,
        file_dict: Mapping[str, Iterable[str]],
        folder_keys: Iterable[str],
        negative_dict: Mapping[str, str],
        display_paths: Mapping[str, str],
        lora_dict: Mapping[str, Any] | None = None,
        settings_dict: Mapping[str, Any] | None = None,
        nai_dict: Mapping[str, Any] | None = None,
        collections: Mapping[str, Mapping[str, Any]] | None = None,
    ) -> "LibraryWildcardResolver":
        files = {
            key: tuple(values)
            for key, values in file_dict.items()
            if values
        }
        displays = {
            key: display_paths.get(key, key)
            for key in files
        }
        negatives = {
            key: negative_dict.get(key, "")
            for key in files
        }
        loras = {
            key: lora_dict.get(key, "") if lora_dict is not None else ""
            for key in files
        }
        settings = {
            key: (
                settings_dict.get(key, {})
                if settings_dict is not None
                else {}
            )
            for key in files
        }
        nai = {
            key: normalize_nai_payload(
                nai_dict.get(key, {}) if nai_dict is not None else {}
            )
            for key in files
        }
        candidate_keys = list(files)
        candidate_keys.sort(
            key=lambda key: (_natural_display_key(displays.get(key, key)), key)
        )
        # Single-pass O(N * depth) ancestor indexing instead of O(F * N) scans.
        folder_lists: dict[str, list[str]] = {}
        for raw_folder in folder_keys:
            folder = normalize_key(raw_folder)
            if folder and folder != _ROOT_WILDCARD_KEY:
                folder_lists.setdefault(folder, [])
        for key in candidate_keys:
            parts = key.split("/")
            for index in range(1, len(parts)):
                ancestor = "/".join(parts[:index])
                if ancestor in folder_lists:
                    folder_lists[ancestor].append(key)
        folders: dict[str, tuple[str, ...]] = {
            folder: tuple(entries) for folder, entries in folder_lists.items()
        }
        folders[_ROOT_WILDCARD_KEY] = tuple(candidate_keys)
        frozen_collections: dict[str, Mapping[str, Any]] = {}
        if collections:
            for raw_key, raw_rec in collections.items():
                col_key = normalize_key(str(raw_key))
                if not col_key or not isinstance(raw_rec, Mapping):
                    continue
                sources = tuple(
                    (
                        str(src.get("type") or "").strip().lower(),
                        normalize_key(str(src.get("key") or "")),
                    )
                    for src in (raw_rec.get("sources") or ())
                    if isinstance(src, Mapping)
                    and str(src.get("key") or "").strip()
                )
                frozen_collections[col_key] = MappingProxyType(
                    {
                        "name": str(raw_rec.get("name") or col_key),
                        "sources": sources,
                        "dedupe": bool(raw_rec.get("dedupe", True)),
                    }
                )
        candidates = {
            key: tuple(
                wildcard_syntax.WildcardCandidate(
                    key=key,
                    content=_comfy_card_text(
                        content,
                        nai.get(key),
                        field="content",
                    ),
                    negative=_comfy_card_text(
                        negatives.get(key, ""),
                        nai.get(key),
                        field="negative",
                    ),
                    lora_text=_lora_text_of(loras.get(key)),
                    models=_settings_of(settings.get(key)).get("models") or (),
                    parameters=dict(
                        _settings_of(settings.get(key)).get("parameters") or {}
                    ),
                    double_sample_parameters=dict(
                        _settings_of(settings.get(key)).get(
                            "double_sample_parameters"
                        )
                        or {}
                    ),
                    nai=copy_nai_payload(nai.get(key)),
                )
                for content in options
            )
            for key, options in files.items()
        }
        folder_candidates = {
            folder: tuple(
                candidate
                for entry_key in entries
                for candidate in candidates.get(entry_key, ())
            )
            for folder, entries in folders.items()
        }
        return cls(
            file_dict=MappingProxyType(files),
            folder_entry_keys=MappingProxyType(folders),
            negative_dict=MappingProxyType(negatives),
            display_paths=MappingProxyType(displays),
            lora_dict=MappingProxyType(loras),
            settings_dict=MappingProxyType(settings),
            nai_dict=MappingProxyType(nai),
            candidate_dict=MappingProxyType(candidates),
            folder_candidate_dict=MappingProxyType(folder_candidates),
            collection_defs=MappingProxyType(frozen_collections),
        )

    def has_pool(self, key: str) -> bool:
        normalized = normalize_key(key)
        if normalized in self.collection_defs:
            return True
        return normalized in self.folder_entry_keys and normalized not in self.file_dict

    def _resolve_collection_entries(
        self, normalized: str, visiting: frozenset[str]
    ) -> tuple[str, ...]:
        cached = self._collection_entry_cache.get(normalized)
        if cached is not None:
            return cached
        definition = self.collection_defs.get(normalized)
        if definition is None or normalized in visiting:
            return ()
        next_visiting = visiting | {normalized}
        collected: list[str] = []
        for src_type, src_key in definition.get("sources") or ():
            if src_type == "folder":
                collected.extend(self.folder_entry_keys.get(src_key, ()))
            elif src_type == "file":
                if src_key in self.file_dict:
                    collected.append(src_key)
            elif src_type == "collection":
                if src_key not in next_visiting and src_key in self.collection_defs:
                    collected.extend(
                        self._resolve_collection_entries(src_key, next_visiting)
                    )
        result = (
            tuple(dict.fromkeys(collected))
            if definition.get("dedupe", True)
            else tuple(collected)
        )
        if not visiting:
            self._collection_entry_cache[normalized] = result
        return result

    def _resolve_collection_candidates(
        self, normalized: str
    ) -> tuple[wildcard_syntax.WildcardCandidate, ...]:
        cached = self._collection_candidate_cache.get(normalized)
        if cached is not None:
            return cached
        entries = self._resolve_collection_entries(normalized, frozenset())
        # Zero-copy reuse of existing frozen WildcardCandidate instances.
        result = tuple(
            candidate
            for entry_key in entries
            for candidate in self.candidate_dict.get(entry_key, ())
        )
        self._collection_candidate_cache[normalized] = result
        return result

    def option_count(self, key: str) -> int:
        normalized = normalize_key(key)
        if normalized in self.candidate_dict:
            return len(self.candidate_dict[normalized])
        if normalized in self.folder_candidate_dict:
            return len(self.folder_candidate_dict[normalized])
        if normalized in self.collection_defs:
            return len(self._resolve_collection_candidates(normalized))
        return 0

    def resolve(
        self, key: str
    ) -> tuple[wildcard_syntax.WildcardCandidate, ...]:
        normalized = normalize_key(key)
        if normalized.startswith("*/"):
            requested = normalized[2:].rsplit("/", 1)[-1]
            matches = [
                entry_key
                for entry_key in self.file_dict
                if entry_key.rsplit("/", 1)[-1] == requested
            ]
            matches.sort(
                key=lambda entry_key: (
                    _natural_display_key(
                        self.display_paths.get(entry_key, entry_key)
                    ),
                    entry_key,
                )
            )
            return tuple(
                candidate
                for entry_key in matches
                for candidate in self.candidate_dict.get(entry_key, ())
            )
        candidates = self.candidate_dict.get(normalized)
        if candidates is not None:
            return candidates
        folder_candidates = self.folder_candidate_dict.get(normalized)
        if folder_candidates is not None:
            return folder_candidates
        if normalized in self.collection_defs:
            return self._resolve_collection_candidates(normalized)
        return ()


EMPTY_RESOLVER = LibraryWildcardResolver(
    file_dict=MappingProxyType({}),
    folder_entry_keys=MappingProxyType({}),
    negative_dict=MappingProxyType({}),
    display_paths=MappingProxyType({}),
    lora_dict=MappingProxyType({}),
    settings_dict=MappingProxyType({}),
    candidate_dict=MappingProxyType({}),
    folder_candidate_dict=MappingProxyType({}),
    nai_dict=MappingProxyType({}),
)


def expand_prompt(
    text: str,
    *,
    resolver: wildcard_syntax.WildcardResolver,
    seed: int = 0,
    mode: str = "random",
    execution_index: int = 0,
    track_id: str = "",
    max_depth: int = 100,
) -> wildcard_syntax.ExpansionResult:
    """Expand one prompt through an explicitly supplied resolver."""
    return wildcard_syntax.expand(
        text,
        resolver,
        wildcard_syntax.ExpansionContext(
            seed=int(seed),
            mode=mode,
            execution_index=int(execution_index),
            track_id=track_id,
            max_depth=int(max_depth),
        ),
    )


def _has_separator(text: str) -> bool:
    return bool(text) and text[-1] in ",.。"


def cleanup_prompt_commas(text: str) -> str:
    """Drop empty same-line comma slots; keep author newlines.

    Commas at line breaks are separators, same as ``.`` / ``。``. Only
    consecutive commas on one line are collapsed. A later line gets a comma
    only when the current line has no separator yet.
    """
    if not isinstance(text, str) or not text.strip():
        return ""
    cleaned = re.sub(r",(?:[ \t]*,)+", ",", text.replace("\r\n", "\n").replace("\r", "\n"))
    cleaned = re.sub(r"^(?:[ \t]*,[ \t]*)+", "", cleaned)
    lines = [line.rstrip() for line in cleaned.split("\n")]
    last = max((index for index, line in enumerate(lines) if line), default=-1)
    if last < 0:
        return ""
    return "\n".join(
        f"{line}," if line and index < last and not _has_separator(line) else line
        for index, line in enumerate(lines)
    )


def join_positive_parts(*parts: str) -> str:
    """Join non-empty prompt parts; keep author newlines, no extra blank lines."""
    cleaned = [
        stripped
        for part in (cleanup_prompt_commas(p) for p in parts if isinstance(p, str))
        if (stripped := part.strip())
    ]
    if not cleaned:
        return ""
    joined = cleaned[0]
    for part in cleaned[1:]:
        glue = " " if _has_separator(joined.rstrip()) else ", "
        joined += glue + part
    return cleanup_prompt_commas(joined)
