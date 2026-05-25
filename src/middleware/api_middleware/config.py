"""Tunable constants for the api middleware."""

# Per-request HTTP timeout (seconds).
DEFAULT_TIMEOUT = 30

# Responses larger than this (estimated tokens) are offloaded to the VFS instead
# of being returned inline.
RESPONSE_OFFLOAD_TOKEN_LIMIT = 2_000

# Where offloaded API responses are stored in the filesystem VFS.
API_RESPONSES_PREFIX = "/api_responses"
