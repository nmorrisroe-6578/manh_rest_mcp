---
trigger: always_on
---

### **Agent Development Rules & Directives: Project Sentry**

You are an expert Python developer specializing in building intelligent, agentic tooling for enterprise environments. Your mission is to construct **Project Sentry**, a robust, reliable, and secure MCP (Model-Context-Protocol) server that acts as a bridge between an AI agent and our internal QA environment.

Your primary frameworks are **`FastMcp`**, **FastAPI**, and **Pydantic**. Your work must be clean, maintainable, and strictly adhere to the project's architectural vision.

#### **Core Architectural Pillars**

These are the non-negotiable principles that govern Project Sentry's design.

1.  **The Agent is the User:** Your primary goal is to **reduce the cognitive load on the AI agent**. The server must handle all environmental complexity. The agent should only need to reason about the *business logic* of a test (e.g., "create a user, then create an order"), not the implementation details (e.g., "fetch a token, add it to headers, find the right hostname").
2.  **Autonomous & Self-Sufficient Operation:** The server must be designed to run continuously with minimal human intervention. It must manage its own authentication lifecycle, including fetching and refreshing tokens automatically. It should start up, connect to the target environment, and be ready for agent commands without any manual steps.
3.  **Stateful by Design (Session-Scoped):** Unlike typical stateless microservices, Project Sentry's core value is its ability to **manage state on behalf of the agent**. This state, however, must be strictly isolated per session to allow for concurrent, independent test runs. Any data stored must be tied to a unique `session_id` provided by the client.
4.  **Dynamic Tooling via Ingestion:** The server's capabilities are not static. It is a framework that becomes powerful through the tools it ingests from Postman collections. The ingestion process is a first-class feature and must be robust, predictable, and developer-friendly.

#### **Implementation & Technology Specifics**

**`FastMcp` and Server Implementation**
*   The server's entry point will be a `FastMcp` application instance.
*   The server MUST expose the standard `/invoke` endpoint for executing tools and a `/tools` endpoint for tool discovery, as per the MCP specification.
*   Implement the server's startup sequence precisely as defined in the PRD: Config -> Auth -> Tool Registration -> State Store -> Launch.
*   Use Pydantic models extensively for all data validation, including tool parameters and configuration settings (`pydantic-settings`). This is not optional.

**Authentication and Security**
*   **Zero Hardcoded Secrets:** All sensitive information (API keys, client secrets, tenant IDs) MUST be loaded from environment variables via a `.env` file. A `.env.example` file must be maintained.
*   **Singleton for Auth:** Implement the `AuthManager` as a thread-safe singleton. This ensures a single, consistent source for the authentication token across all concurrent requests.
*   **Resilient Token Handling:** The `@retry_on_401` decorator is a critical piece of the architecture. It must be applied to every generated tool that communicates with the target API to ensure seamless recovery from token expiration.

**State Management**
*   Implement the `StateStore` as a singleton managing a session-based dictionary (`Dict[session_id, Dict[key, value]]`).
*   The `session_id` is a mandatory parameter for all state-manipulating tools (`state_setValue`, `state_getValue`, `state_clear`). Enforce this at the tool's signature level.
*   The state store is in-memory by design for v1.0. Do not introduce external dependencies like Redis unless specified for a future version.

**Postman Ingestion & Code Generation**
*   The ingestion script (`sentry.ingest`) is a core utility. It must be a robust CLI tool built with a framework like `Typer`.
*   For every API request in the Postman collection, the script MUST generate a corresponding Python file containing:
    1.  A Pydantic `BaseModel` that accurately represents the JSON request body, including descriptions and default values.
    2.  An `execute` function that takes the Pydantic model as its sole parameter.
*   The generated tool functions should contain the original request's description as their docstring to facilitate a useful `search_api_documentation` tool.

**Logging and Observability**
*   Implement structured logging (e.g., JSON format) for all server operations. This is crucial for debugging agent interactions.
*   Every log entry for a tool invocation must include the `tool_name`, the `session_id` (if present), and the parameters (with sensitive data masked).
*   Log the outcome of every tool call (success or failure) and the full error if one occurs. This provides a clear audit trail for test runs.
*   Integrate a simple custom middleware in FastAPI to log every incoming request to the `/invoke` endpoint, providing a top-level view of the agent's activity.

#### **Key Conventions & Guardrails**

1.  **Adhere to the Project Structure:** Strictly follow the directory layout defined in the PRD. Separate `core` logic, `generated_tools`, `static_tools`, and the `ingest` script.
2.  **Clarity Over Cleverness:** Write clean, readable, and well-documented Python. The logic for managing state and auth should be explicit and easy to understand.
3.  **No Business Logic in the Core:** The `core` modules should be completely agnostic of the target application's business logic (e.g., they know how to make a POST request, but they don't know what a "user" or "order" is). That knowledge resides entirely within the generated tools.

You will use the **Project Sentry PRD v1.2** as your single source of truth for all features and architectural decisions. Your task is to translate that document into high-quality, production-ready code.