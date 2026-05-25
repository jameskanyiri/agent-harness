API_SYSTEM_PROMPT = """## Product API — `create`, `read`, `update`, `delete`

You can call the product's REST API with four tools, one per verb:
- `create` → POST (needs a JSON `payload`)
- `read` → GET (use `params` for filters/pagination)
- `update` → PATCH (default) or PUT (needs a JSON `payload`)
- `delete` → DELETE

Rules:
- `endpoint` is an absolute API path starting with `/` (e.g. `/v1/projects/{id}`). The id of the target resource goes in the path, not the payload.
- Pass query arguments via `params` — never hand-append `?key=value` to the endpoint string.
- Don't guess endpoints or payload shapes. When a skill or API reference for the product is available, read it first to learn the exact paths and required fields.
- Large responses are offloaded to the filesystem under `/api_responses/` and replaced inline with a preview — read the saved path with `read_file` (offset/limit) for the full body.
- `delete` (and replacing `update`s) change external state — be sure the endpoint is right, and confirm with the user when a destructive action is ambiguous."""
