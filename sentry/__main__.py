"""
Main entry point for Project Sentry MCP server.
"""

import logging
import sys
import importlib
import inspect
from pathlib import Path
from typing import Dict, Any, Callable, List, Tuple
import json
from dataclasses import dataclass
from fastmcp import FastMCP

from .core.config import config
from .core.auth import AuthManager
from .core.state import StateStore

# Configure logging
logging.basicConfig(
    level=getattr(logging, config.log_level.upper()),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastMCP server
app = FastMCP("Project Sentry")


@dataclass
class Preset:
    name: str
    method: str
    path: str
    default_payload: Dict[str, Any]
    description: str
    tags: List[str]


def _load_presets() -> Tuple[List[Preset], Path]:
    """Load endpoint presets from the registry file if present."""
    presets_dir = Path(__file__).parent / "presets"
    registry_path = presets_dir / "endpoints.json"
    presets: List[Preset] = []

    if registry_path.exists():
        try:
            with open(registry_path, "r") as f:
                data = json.load(f)
            for name, entry in data.items():
                presets.append(
                    Preset(
                        name=name,
                        method=entry.get("method", "GET"),
                        path=entry.get("path", "/"),
                        default_payload=entry.get("default_payload", {}),
                        description=entry.get("description", ""),
                        tags=entry.get("tags", []),
                    )
                )
            logger.info(f"Loaded {len(presets)} presets from {registry_path}")
        except Exception as e:
            logger.error(f"Failed to load presets: {e}")
    else:
        logger.info("No preset registry found; skipping preset-based registration")

    return presets, registry_path


def _register_preset_tools(presets: List[Preset]) -> int:
    """Register tools for each preset and canonical per-endpoint tools."""
    from .core.endpoint_executor import execute_endpoint
    from .core.tool_registry import get_registry

    tools_registered = 0

    # Map of (method, path) to canonical tool name
    endpoint_to_tool: Dict[Tuple[str, str], str] = {}

    # 1) Register one tool per preset (keeps legacy names alive via presets)
    for preset in presets:
        def make_tool(p: Preset):
            def tool(params: Dict[str, Any]) -> Dict[str, Any]:
                payload = params or {}
                session_id = payload.pop("session_id", None)
                return execute_endpoint(
                    method=p.method,
                    path=p.path,
                    payload={**p.default_payload, **payload},
                    session_id=session_id,
                    tool_name=p.name,
                )

            tool.__name__ = p.name
            tool.__doc__ = p.description or f"Preset for {p.method} {p.path}"
            return tool

        try:
            app.tool(make_tool(preset), name=preset.name)
            tools_registered += 1
            logger.info(f"Registered preset tool: {preset.name}")
            # Note registration in the registry for discoverability
            try:
                get_registry().note_registered(preset.name, method=preset.method, path=preset.path)
            except Exception:
                pass
        except Exception as e:
            logger.error(f"Failed to register preset tool {preset.name}: {e}")

        endpoint_to_tool[(preset.method, preset.path)] = f"invoke_{preset.method.lower()}_{preset.path.strip('/').replace('/', '_') or 'root'}"

    # 2) Register canonical tool per unique endpoint
    for (method, path), canonical_name in endpoint_to_tool.items():
        def make_canonical(m: str, p: str, name: str):
            def canonical(params: Dict[str, Any]) -> Dict[str, Any]:
                payload = params or {}
                session_id = payload.pop("session_id", None)
                preset_name = payload.pop("preset", None)

                # If preset specified and exists, merge its defaults
                merged_payload = payload
                if preset_name:
                    match = next((x for x in presets if x.name == preset_name), None)
                    if match:
                        merged_payload = {**match.default_payload, **payload}

                return execute_endpoint(
                    method=m,
                    path=p,
                    payload=merged_payload,
                    session_id=session_id,
                    tool_name=name,
                )

            canonical.__name__ = name
            canonical.__doc__ = f"Canonical executor for {m} {p}. Optional 'preset' merges preset defaults."
            return canonical

        try:
            app.tool(make_canonical(method, path, canonical_name), name=canonical_name)
            tools_registered += 1
            logger.info(f"Registered canonical tool: {canonical_name}")
            # Note registration in the registry for discoverability
            try:
                get_registry().note_registered(canonical_name, method=method, path=path)
            except Exception:
                pass
        except Exception as e:
            logger.error(f"Failed to register canonical tool {canonical_name}: {e}")

    return tools_registered


def discover_and_register_tools() -> None:
    """Discover and register all available tools."""
    tools_registered = 0
    from .core.tool_registry import get_registry
    
    # Register static tools
    static_tools_modules = [
        "sentry.static_tools.state_tools",
        "sentry.static_tools.reporting", 
        "sentry.static_tools.search_tools",
        "sentry.static_tools.context_tools",
        "sentry.static_tools.workflow_tools"
    ]
    
    for module_name in static_tools_modules:
        try:
            module = importlib.import_module(module_name)
            
            # Register preferred snake_case names with legacy alias and deprecation warning
            legacy_to_canonical = {
                'state_setValue': 'state_set_value',
                'state_getValue': 'state_get_value',
            }

            canonical_allowlist = set([
                'state_set_value', 'state_get_value', 'state_clear',
                'generate_test_report', 'search_api_documentation',
                'list_endpoints', 'describe_endpoint',
                'context_get_environment_config', 'context_get_valid_skus',
                'context_get_default_customer', 'get_workflow_suggestions',
                'analyze_workflow_error', 'get_learned_patterns',
                'reset_workflow_sequence'
            ])

            functions = dict(inspect.getmembers(module, predicate=inspect.isfunction))

            # Register canonical names
            for name, obj in functions.items():
                if name in canonical_allowlist:
                    app.tool(obj, name=name)
                    tools_registered += 1
                    logger.info(f"Registered static tool: {name}")

            # Register legacy aliases with deprecation wrapper
            for legacy, canonical in legacy_to_canonical.items():
                if legacy in functions and canonical in functions:
                    def _wrap_legacy(func: Callable, legacy_name: str, canonical_name: str) -> Callable:
                        def _wrapped(*args, **kwargs):
                            logger.warning(
                                f"[DEPRECATED] '{legacy_name}' is deprecated. Use '{canonical_name}' instead."
                            )
                            return func(*args, **kwargs)

                        _wrapped.__name__ = legacy_name
                        _wrapped.__doc__ = (getattr(functions[canonical], "__doc__", "") or "") + \
                            f"\n\nDeprecated alias for '{canonical_name}'."
                        return _wrapped

                    app.tool(_wrap_legacy(functions[canonical], legacy, canonical), name=legacy)
                    tools_registered += 1
                    logger.info(f"Registered legacy alias: {legacy} -> {canonical}")
                    
        except Exception as e:
            logger.error(f"Failed to load static tools from {module_name}: {e}")
    
    # Preset-based dynamic registration
    presets, registry_path = _load_presets()
    if presets:
        tools_registered += _register_preset_tools(presets)

    # Register generated tools (legacy)
    generated_tools_path = Path(__file__).parent / "generated_tools"
    if generated_tools_path.exists():
        # Build a set of names already represented by presets/canonicals to avoid duplicates
        try:
            registry = get_registry()
            preset_names = {p["name"] for p in registry.list_presets()}
            canonical_names = {c["name"] for c in registry.list_canonicals()}
            skip_names = preset_names | canonical_names
        except Exception:
            skip_names = set()
        for tool_file in generated_tools_path.glob("*.py"):
            if tool_file.name.startswith("__"):
                continue
                
            module_name = f"sentry.generated_tools.{tool_file.stem}"
            try:
                # Skip if this name is already provided by a preset/canonical
                if tool_file.stem in skip_names:
                    logger.info(f"Skipping legacy generated tool '{tool_file.stem}' (duplicate of preset/canonical)")
                    continue
                module = importlib.import_module(module_name)
                
                if hasattr(module, 'execute'):
                    execute_func = getattr(module, 'execute')

                    # Preserve original signature to satisfy FastMCP tool constraints
                    sig = inspect.signature(execute_func)
                    params = list(sig.parameters.values())

                    if len(params) == 1:
                        param = params[0]
                        annotation = param.annotation if param.annotation is not inspect._empty else Any

                        # Create a signature-preserving wrapper
                        def _wrapped(param_value: annotation):  # type: ignore[name-defined]
                            logger.warning(
                                f"[DEPRECATED] Tool '{tool_file.stem}' is deprecated and will be removed in a future release. "
                                f"Use presets or canonical tools instead."
                            )
                            return execute_func(param_value)

                        _wrapped.__name__ = tool_file.stem
                        _wrapped.__doc__ = (getattr(execute_func, "__doc__", "") or "") + \
                            "\n\nDeprecated: prefer preset or canonical tools."

                        app.tool(_wrapped, name=tool_file.stem)
                        tools_registered += 1
                        logger.info(f"Registered legacy generated tool: {tool_file.stem}")
                    else:
                        # Fallback: register without deprecation wrapper if signature is complex
                        logger.warning(
                            f"Registering legacy tool '{tool_file.stem}' without deprecation wrapper (complex signature)"
                        )
                        app.tool(execute_func, name=tool_file.stem)
                        tools_registered += 1
                        logger.info(f"Registered legacy generated tool: {tool_file.stem}")
                    
            except Exception as e:
                logger.error(f"Failed to load generated tool {tool_file.name}: {e}")
    
    logger.info(f"Total tools registered: {tools_registered}")


def build_config_on_startup() -> None:
    """Build configuration from tenant APIs on server startup."""
    logger.info("Building configuration from tenant APIs...")
    
    try:
        from .core.config_builder import build_and_save_config
        
        result = build_and_save_config()
        
        if result.success:
            logger.info("Configuration built successfully from tenant APIs")
            if result.warnings:
                for warning in result.warnings:
                    logger.warning(f"Config build warning: {warning}")
        else:
            logger.error(f"Failed to build configuration: {result.error}")
            logger.error("Server startup failed - cannot proceed without valid configuration")
            sys.exit(1)
            
    except Exception as e:
        logger.error(f"Configuration build failed with exception: {e}")
        logger.error("Server startup failed - cannot proceed without valid configuration")
        sys.exit(1)


def initialize_server() -> None:
    """Initialize the server components in the correct order."""
    logger.info("Starting Project Sentry initialization...")
    
    try:
        # 1. Configuration is already loaded via config module
        logger.info(f"Configuration loaded - API: {config.api_base_url}")
        
        # 2. Build config.json from tenant APIs (fail-fast if this fails)
        build_config_on_startup()
        
        # 3. Authentication is handled lazily by AuthManager on demand
        logger.info("Auth will be initialized lazily on first API request")
        
        # 4. Initialize StateStore
        logger.info("Initializing state store...")
        state_store = StateStore()
        logger.info("State store initialized")
        
        # 5. Discover and register tools
        logger.info("Discovering and registering tools...")
        discover_and_register_tools()
        
        logger.info("Project Sentry initialization complete!")
        
    except Exception as e:
        logger.error(f"Failed to initialize server: {e}")
        sys.exit(1)


def main() -> None:
    """Main entry point."""
    try:
        # Initialize all server components
        initialize_server()
        
        # Run FastMCP server via stdio (for MCP clients like Windsurf)
        logger.info("Starting Project Sentry MCP server via stdio")
        app.run()
        
    except KeyboardInterrupt:
        logger.info("Server shutdown requested")
    except Exception as e:
        logger.error(f"Server error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
