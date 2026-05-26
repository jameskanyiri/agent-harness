"""Model-facing descriptions for the api (create/read/update/delete) tools."""

CREATE_TOOL_DESCRIPTION = """Create a resource via the product's API (HTTP POST).

- `endpoint`: absolute API path starting with '/' (e.g. '/v1/projects'). A parent id goes in the path.
- `payload`: JSON request body — REQUIRED and non-empty. Read the product's API reference/skill (when available) for the exact fields before calling.
- `params`: optional query parameters.

Large responses are saved to the filesystem and previewed — read them back with read_file."""

READ_TOOL_DESCRIPTION = """Read or list resources via the product's API (HTTP GET).

- `endpoint`: absolute API path (e.g. '/v1/projects' to list, '/v1/projects/{id}' to fetch one).
- `params`: query parameters for filters and pagination (e.g. {"limit": 50}). Pass them here — do NOT hand-append '?key=value' to the endpoint.

Large responses are saved to the filesystem and previewed — read them back with read_file."""

UPDATE_TOOL_DESCRIPTION = """Update a resource via the product's API (HTTP PATCH or PUT).

- `endpoint`: absolute API path including the target id (e.g. '/v1/projects/{id}'). The id goes in the path, not the payload.
- `payload`: JSON body — REQUIRED. For PATCH, include only the fields you're changing.
- `method`: 'PATCH' (default — partial update, almost always what you want) or 'PUT' (full replacement, only when the API requires it).
- `params`: optional query parameters."""

DELETE_TOOL_DESCRIPTION = """Delete a resource via the product's API (HTTP DELETE).

- `endpoint`: absolute API path. Usually includes the target id (e.g. '/v1/projects/{id}').
- `payload`: optional JSON body. Most deletes don't need one (the id is in the path/query), but some APIs read the id — or a list of ids for a batch delete — from the DELETE request body. Send it only when the endpoint's reference/skill says so.
- `params`: optional query parameters.

Deletion is destructive and usually irreversible — make sure the endpoint targets the intended resource, and confirm with the user when the request is ambiguous."""
