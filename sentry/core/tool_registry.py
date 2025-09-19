"""
Unified tool registry and endpoint metadata loader for Project Sentry.

Provides a single source of truth for endpoint specifications loaded from
`sentry/presets/endpoints.json` while remaining backward compatible with the
existing simple schema.

Exposes helpers to:
- List available endpoints and presets
- Resolve canonical tool names for unique (method, path)
- Retrieve rich metadata for any preset or canonical tool
- Track which tools were registered at runtime for discoverability
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import json
import logging


logger = logging.getLogger(__name__)


@dataclass
class EndpointSpec:
    """Rich endpoint metadata used to provide context to tools.

    Backward compatible with the existing endpoints.json entries.
    """
    name: str
    method: str
    path: str
    description: str = ""
    tags: List[str] = field(default_factory=list)
    default_payload: Dict[str, Any] = field(default_factory=dict)

    # Optional, richer metadata (all optional for back-compat)
    params_schema: Optional[Dict[str, Any]] = None
    body_schema: Optional[Dict[str, Any]] = None
    headers: Optional[Dict[str, str]] = None
    examples: Optional[Dict[str, Any]] = None  # {"request": {...}, "response": {...}}
    usage: Optional[str] = None
    notes: Optional[str] = None

    def canonical_tool_name(self) -> str:
        sanitized_path = self.path.strip("/").replace("/", "_")
        suffix = sanitized_path or "root"
        return f"invoke_{self.method.lower()}_{suffix}"


class ToolRegistry:
    """Loads and serves endpoint metadata from the preset registry file."""

    def __init__(self, registry_path: Optional[Path] = None) -> None:
        presets_dir = Path(__file__).parent.parent / "presets"
        self.registry_path: Path = registry_path or (presets_dir / "endpoints.json")
        self._name_to_spec: Dict[str, EndpointSpec] = {}
        self._endpoint_key_to_presets: Dict[Tuple[str, str], List[str]] = {}
        self._registered_tools: Dict[str, Dict[str, Any]] = {}  # name -> info
        self._load()

    def _load(self) -> None:
        if not self.registry_path.exists():
            logger.info("No preset registry found at %s", self.registry_path)
            return
        try:
            with open(self.registry_path, "r") as f:
                data = json.load(f)
        except Exception as e:
            logger.error("Failed to load registry %s: %s", self.registry_path, e)
            return

        self._name_to_spec.clear()
        self._endpoint_key_to_presets.clear()

        for name, entry in data.items():
            spec = EndpointSpec(
                name=name,
                method=entry.get("method", "GET"),
                path=entry.get("path", "/"),
                default_payload=entry.get("default_payload", {}) or {},
                description=entry.get("description", ""),
                tags=entry.get("tags", []) or [],
                params_schema=entry.get("params_schema"),
                body_schema=entry.get("body_schema"),
                headers=entry.get("headers"),
                examples=entry.get("examples"),
                usage=entry.get("usage"),
                notes=entry.get("notes"),
            )
            self._name_to_spec[name] = spec

            key = (spec.method, spec.path)
            self._endpoint_key_to_presets.setdefault(key, []).append(name)

        logger.info("Loaded %d endpoint specs from %s", len(self._name_to_spec), self.registry_path)

    def list_presets(self) -> List[Dict[str, Any]]:
        return [
            {
                "name": spec.name,
                "method": spec.method,
                "path": spec.path,
                "description": spec.description,
                "tags": spec.tags,
                "canonical_tool": spec.canonical_tool_name(),
            }
            for spec in self._name_to_spec.values()
        ]

    def list_canonicals(self) -> List[Dict[str, Any]]:
        seen: set[Tuple[str, str]] = set()
        canonicals: List[Dict[str, Any]] = []
        for spec in self._name_to_spec.values():
            key = (spec.method, spec.path)
            if key in seen:
                continue
            seen.add(key)
            canonicals.append(
                {
                    "name": spec.canonical_tool_name(),
                    "method": spec.method,
                    "path": spec.path,
                    "presets": self._endpoint_key_to_presets.get(key, []),
                }
            )
        return canonicals

    def describe(self, name_or_canonical: str) -> Optional[Dict[str, Any]]:
        # If it's a preset name
        if name_or_canonical in self._name_to_spec:
            spec = self._name_to_spec[name_or_canonical]
            key = (spec.method, spec.path)
            return {
                "type": "preset",
                "preset": name_or_canonical,
                "canonical_tool": spec.canonical_tool_name(),
                "metadata": asdict(spec),
                "sibling_presets": self._endpoint_key_to_presets.get(key, []),
                "registered": self._registered_tools.get(name_or_canonical),
            }

        # Maybe it's a canonical name
        # Reconstruct endpoints and compare against computed canonical name
        for spec in self._name_to_spec.values():
            if spec.canonical_tool_name() == name_or_canonical:
                key = (spec.method, spec.path)
                presets = self._endpoint_key_to_presets.get(key, [])
                return {
                    "type": "canonical",
                    "canonical_tool": name_or_canonical,
                    "method": spec.method,
                    "path": spec.path,
                    "presets": presets,
                    "registered": self._registered_tools.get(name_or_canonical),
                }
        return None

    def note_registered(self, tool_name: str, *, method: Optional[str] = None, path: Optional[str] = None) -> None:
        self._registered_tools[tool_name] = {"method": method, "path": path}


# Module-level singleton accessors
_REGISTRY: Optional[ToolRegistry] = None


def get_registry() -> ToolRegistry:
    global _REGISTRY
    if _REGISTRY is None:
        _REGISTRY = ToolRegistry()
    return _REGISTRY


