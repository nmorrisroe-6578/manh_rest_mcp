## Project Sentry Refactor Plan

### Goal
Reduce bloat, remove redundancy, tighten conventions, and make the system easier to maintain without breaking existing workflows.

### Guiding principles
- **Backward compatibility**: Preserve existing tool names during a deprecation window via shims/aliases.
- **Consolidation over sprawl**: One implementation per unique endpoint, presets for variants.
- **Clear startup behavior**: Fast, deterministic, fail fast with clear logs.
- **Great discoverability**: Concise tool list with searchable presets.

## Phased plan

### Phase 0 — Baseline and compatibility strategy
- Create a long‑lived refactor branch.
- Define compatibility window (e.g., 1 minor release) and rollback path.
- Set acceptance criteria (see end).

### Phase 1 — Collapse generated tools into a generic executor + presets
- Implement `sentry/core/endpoint_executor.py`:
  - `execute_endpoint(method, path, payload, session_id, tool_name)` reusing `retry_on_401` and `make_api_request`.
- Introduce a preset registry file `sentry/presets/endpoints.yaml` (or `.json`):
  - Entries keyed by tool name with `{method, path, default_payload, description, tags}`.
  - Keep one preset per existing generated tool; multiple presets may point to the same endpoint.
- Dynamic registration loader:
  - On startup, read the registry and register tools that delegate to `execute_endpoint` with merged defaults + user input.
  - Also register one canonical tool per unique `(method, path)`, e.g., `invoke_order_allocate`, that accepts a `preset` parameter.
- Migration shims:
  - Keep thin wrapper modules for existing tool names that call the executor with the appropriate preset; log deprecation on use.
  - Remove duplicate “copy” modules from the preset registry by aliasing to the same preset.
- Update `sentry/ingest.py`:
  - Add a mode to emit/append presets to `endpoints.yaml` instead of generating Python modules.
  - Optional flag to auto‑generate shims for temporary compatibility.

### Phase 2 — Dependency hygiene
- Remove unused runtime deps from `pyproject.toml`:
  - Drop `fastapi` and `uvicorn` unless an HTTP surface is planned.
  - Keep `fastmcp`, `requests`, `pydantic`, `pydantic-settings`, `typer`.
- Test framework decision:
  - Convert scripts to pytest or drop `pytest` deps until formal tests exist.

### Phase 3 — Repo hygiene
- Add `.gitignore` to exclude `venv/`, caches, `.env`, etc.
- Remove `venv/` from version control/history.
- Update `README.md` with dev setup instructions (e.g., `uv`/`pipx`/`venv`).

### Phase 4 — Conventions and small fixes
- Static tool naming:
  - Standardize to snake_case (e.g., `state_set_value`, `state_get_value`, `state_clear`).
  - Register legacy camelCase names as aliases during the deprecation window.
- Generated models to Pydantic v2 style:
  - Prefer `model_config = ConfigDict(populate_by_name=True)` over nested `class Config`.
- Remove unused imports (e.g., `asyncio` in `sentry/ingest.py`).
- Normalize literal defaults in `config_builder` (e.g., “Call Center Order” vs “CallCenter Order”) and centralize constants.

### Phase 5 — Startup/auth sequence
- Choose one approach and document it:
  - Initialize `AuthManager` before config build to avoid double initialization; or
  - Rely solely on lazy auth and remove explicit `AuthManager()` in `initialize_server`.
- Ensure logs clearly reflect auth status and any failures.

### Phase 6 — Discoverability improvements
- Enhance `sentry/static_tools/search_tools.py`:
  - Index all static tools (state, reporting, context, workflow) consistently.
  - Load the preset registry and include preset entries in results (method, path, tags).
- Optional: add `describe_tool(tool_name)` to surface preset schema and defaults.

### Phase 7 — Tests and smoke checks
- Convert current `test_*.py` scripts to pytest tests or move to `scripts/` (rename to avoid pytest discovery) and add a `tests/` suite:
  - Preset loader and schema validation.
  - Dynamic registration behavior.
  - Executor success path and structured error enrichment.
- Keep E2E smoke scripts; point them at canonical tools/presets.

### Phase 8 — Config builder robustness
- Externalize endpoints/fallbacks used by `config_builder` to `config.json` or `config_builder.yaml`.
- Improve comments and unify fallback defaults; align strings across code paths.
- Keep optional enrichment with clear warnings (current behavior retained).

### Phase 9 — CI and gates
- Add CI workflow:
  - Format check (black, isort), type check (mypy on `sentry/core` and static tools), unit tests.
  - Fail on import errors and invalid preset schema.

### Phase 10 — Rollout and cleanup
- Release 1:
  - Ship executor + presets + dynamic registration with shims and alias registrations.
  - Mark old generated modules as deprecated via logs.
- Observe usage; document migration (`invoke_*` tools or `preset` parameter).
- Release 2:
  - Remove deprecated shims and old generated files after the compatibility window.
  - Keep the preset registry as the single source of truth.

## Risks and mitigations
- **Tool name breakage**: Maintain aliases/shims during the compatibility window; document replacements.
- **Registry drift**: Validate registry on startup with schema; log file location and issues.
- **User confusion with fewer tools**: Improve search; add `preset` parameter help; keep human‑friendly aliases.

## Effort sizing (rough)
- Phase 1: 1–2 days (executor, registry, dynamic registration, shims, ingest updates).
- Phases 2–4: 0.5–1 day (deps, hygiene, conventions).
- Phase 6: 0.5 day (search enhancement).
- Phase 7: 0.5–1 day (tests baseline).
- Phase 8: 0.5 day (config builder touchups).
- CI and rollout: 0.5 day.

## Acceptance criteria
- Unique endpoints are represented by a single executor; prior tool names are still callable via aliases/shims.
- Tool discovery lists a small set of canonical tools (≈ unique endpoints) plus searchable presets; no duplicate “copy” tools.
- `pyproject.toml` contains no unused runtime deps; smaller install footprint.
- Lint/type checks pass; smoke scripts succeed or fail with structured error analysis.
- Startup logs show a single auth initialization and clear tool registration counts.

## Deliverables
- `sentry/core/endpoint_executor.py`
- `sentry/presets/endpoints.yaml`
- Dynamic registration updates in `sentry/__main__.py`
- Enhanced `sentry/static_tools/search_tools.py`
- Updated `sentry/ingest.py` for preset generation
- Documentation updates in `README.md`


