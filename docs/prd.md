Of course. Here is the complete, consolidated Product Requirements Document for Project Sentry. This document integrates all our design decisions into a single, actionable engineering plan with no placeholders.

---

## **Product Requirements Document: Project Sentry v1.2**

**Version:** 1.2
**Status:** Final
**Owner:** Technical Business Analyst / QA Lead

### 1. Introduction & Vision

**Vision:** To create a centralized, agentic QA capability for our backend microservices. Project Sentry will operate as an intelligent, self-sufficient MCP (Model-Context-Protocol) server that exposes our API landscape as a set of tools. This enables any MCP-compliant client (e.g., Cursor, Gemini CLI) to perform complex, stateful end-to-end (E2E) testing using natural language, dramatically accelerating the development lifecycle.

**Problem Statement:** The validation of individual user stories and epics currently requires time-consuming manual API calls and UI verification. This process is a significant bottleneck, as the overhead to create formal scripted automation for one-off validation is too high. Project Sentry solves this by providing an AI-powered service that can understand and execute test scenarios described in plain English, abstracting away the complexities of authentication, environment configuration, and state management.

### 2. Goals & Objectives

*   **Primary Goal:** Reduce the time and effort required to validate backend changes for a user story by at least 90%.
*   **Objective 1:** Provide a stable, self-authenticating server that represents our REST APIs as a suite of MCP tools.
*   **Objective 2:** Enable stateful, multi-step test execution through a server-side, session-aware context store.
*   **Objective 3:** Abstract all environment and authentication logic away from the end-user and the AI agent.
*   **Objective 4:** Deliver clear, actionable test reports suitable for documentation or defect creation in JIRA.

### 3. User Persona & User Stories

**Persona:** A Technical Business Analyst or QA Engineer who understands the business logic and API architecture and is tasked with validating backend changes.

**Epic 1: Server Initialization & Autonomous Authentication**
*   **As the server administrator,** I want to configure the server's target environment (base URL, tenant ID, client secret) in a single `.env` file so I can easily switch between `dev` and `staging` by restarting the server.
*   **As the server,** upon startup, I will automatically use the credentials from the `.env` file to call the authentication endpoint, retrieve a master session token, and manage it in memory.
*   **As the server,** if an API call made by a tool fails with a `401 Unauthorized` status, I will automatically attempt to re-authenticate to get a new token and retry the original request once before returning a final failure.

**Epic 2: Tooling & Knowledge Base**
*   **As a user,** I want a CLI utility (`sentry-ingest --collection <path_to_collection.json>`) that parses a Postman collection and generates the corresponding Python tool files that the server can register.
*   **As an AI agent,** I can use a built-in tool, `search_api_documentation(query: string)`, to discover the available tools and view their descriptions and example request bodies to understand how to use the API.

**Epic 3: Stateful Test Execution via MCP**
*   **As an AI agent,** I can `invoke` any registered API tool (e.g., `users_createUser`) on the Sentry server to interact with the target API.
*   **As an AI agent,** I must provide a `session_id` to all stateful operations to ensure my test context is isolated.
*   **As an AI agent,** I can use the `state_setValue(session_id: string, key: string, value: any)` tool to store a piece of data (like a new `userId`) on the server's state store for my current session.
*   **As an AI agent,** I can use the `state_getValue(session_id: string, key: string)` tool to retrieve data I previously stored in my session, enabling me to chain dependent API calls together.

**Epic 4: Reporting & Finalization**
*   **As an AI agent,** after completing a sequence of steps, I can call the `generate_test_report(log: list[str])` tool, passing in the history of my actions and their results.
*   **As the server,** when the reporting tool is called, I will format the provided log into a structured markdown report detailing the test steps, outcomes, and any failures, and return it as a string.

### 4. Detailed Architectural Design

#### 4.1. Core Server & Framework (`FastMcp`)
Project Sentry will be implemented as a `FastMcp` server, built on FastAPI and Uvicorn.

**Server Startup Sequence:**
1.  **Configuration Loading:** On startup, the server loads configuration from a `.env` file into a Pydantic settings object.
2.  **Authentication Manager Initialization:** The `AuthManager` singleton is instantiated. It immediately calls the authentication API to fetch the initial master session token. Failure to authenticate is a fatal error, and the server will exit.
3.  **Tool Ingestion & Registration:** The server dynamically discovers and registers all tool modules located in the `sentry/generated_tools/` and `sentry/static_tools/` directories.
4.  **State Store Initialization:** The `StateStore` singleton is instantiated, creating an empty in-memory dictionary to hold session data.
5.  **FastMcp Server Launch:** The `FastMcp` application instance is started, listening for HTTP requests on the `/invoke` and `/tools` endpoints.

#### 4.2. Authentication Manager
A thread-safe singleton class (`AuthManager`) will manage the application's authentication state.

*   **Attributes:**
    *   `_token: str`: The current bearer token.
    *   `_lock: threading.Lock`: A lock to prevent race conditions during token refresh.
*   **Methods:**
    *   `get_token() -> str`: Checks token validity. If invalid, it acquires the lock and refreshes the token before returning it.
*   **Resilience via Decorator:** A Python decorator (`@retry_on_401`) will wrap the execution logic of every API tool. If an API call returns a 401, the decorator will trigger a token refresh via `AuthManager` and retry the call once.

#### 4.3. Stateful Context Store
The state store will be a session-aware, in-memory singleton class (`StateStore`).

*   **Data Structure:** `_store: Dict[str, Dict[str, any]]`. The outer key is a `session_id` provided by the client, isolating test contexts.
*   **Session Management:** The MCP client (e.g., Cursor) is responsible for generating a unique `session_id` (UUID recommended) at the start of a test and passing it as a required parameter to all `state_*` tools.

#### 4.4. Postman Ingestion Engine & Tool Definition
A standalone CLI script (`sentry.ingest`) will convert Postman collections into server-compatible tools.

*   **Process:** The script parses the Postman JSON, and for each API request, it generates a new Python file in `sentry/generated_tools/`.
*   **Pydantic Model Generation:** The script analyzes the sample request body in Postman and generates a Pydantic `BaseModel` for strong typing and validation.
*   **Tool File Generation:** Each generated file will contain the Pydantic model and an `execute(...)` function that takes the model as input, constructs the API call, and returns the response.

**Example Generated Tool File (`sentry/generated_tools/users_create_user.py`):**
```python
from pydantic import BaseModel, Field
from sentry.core.request_wrapper import make_api_request, retry_on_401

# Auto-generated Pydantic model from Postman request body
class CreateUserParams(BaseModel):
    name: str = Field(..., description="The full name of the user.")
    email: str = Field(..., description="The unique email address for the user.")
    role: str = Field(default="viewer", description="The role assigned to the user.")

# The function to be registered as an MCP tool
@retry_on_401
def execute(params: CreateUserParams) -> dict:
    """
    Creates a new user in the system. 
    The user's role defaults to 'viewer' if not specified.
    """
    response = make_api_request(
        method="POST",
        path="/v1/users",
        json=params.model_dump()
    )
    return response.json()
```

### 5. Project & Code Structure

```
project-sentry/
├── .env.example
├── pyproject.toml
└── sentry/
    ├── __main__.py          # Main entry point to start the server
    ├── core/
    │   ├── auth.py          # AuthManager singleton
    │   ├── config.py        # Pydantic settings management for .env
    │   ├── state.py         # StateStore singleton
    │   └── request_wrapper.py # `make_api_request` and `@retry_on_401` decorator
    ├── generated_tools/     # Auto-generated tool files
    │   └── .gitkeep
    ├── static_tools/        # Hand-crafted tools
    │   ├── reporting.py     # `generate_test_report` tool
    │   └── state_tools.py   # `state_setValue`, `getValue`, `clear` tools
    └── ingest.py            # The Postman ingestion CLI script
```

### 6. Non-Functional Requirements

*   **Security:** Credentials must be loaded exclusively from environment variables (`.env` file) and must never be committed to source control or exposed in logs.
*   **Configuration:** The server's target environment (host, credentials) must be fully configurable via the `.env` file without any code changes.
*   **Reliability:** The server must operate as a stable, long-running process, gracefully handling token expirations and API failures through the retry mechanism.
*   **Usability:** Tool names generated from Postman must be automatically converted to a clean, snake_case format (e.g., "GET User Orders" becomes `users_get_orders`).

### 7. Technical Stack

*   **Core Framework:** `FastMcp`
*   **Web Server:** `Uvicorn`
*   **Data Validation:** `Pydantic` v2
*   **HTTP Client:** `requests`
*   **Configuration:** `pydantic-settings`
*   **CLI:** `Typer`

### 8. Success Metrics

*   **Agent Efficiency:** An LLM agent (via an MCP client) can successfully construct and execute a 5-step E2E test involving state management (e.g., create a resource, then use its ID to update it).
*   **Setup Time:** A new Postman collection with over 50 endpoints can be ingested and made available as executable tools in under 5 minutes.
*   **Test Execution Time:** A typical 5-10 step E2E test scenario is executed and a report generated in under 30 seconds, excluding the target API's own latency.