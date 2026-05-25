"""Tunable limits and constants for the filesystem middleware."""

# ── Read pagination ──────────────────────────────────────────────────────────
DEFAULT_READ_OFFSET = 0
DEFAULT_READ_LIMIT = 2000

# ── Line-number formatting (cat -n style) ────────────────────────────────────
MAX_LINE_LENGTH = 5000
LINE_NUMBER_WIDTH = 6

# ── Context offloading ───────────────────────────────────────────────────────
# Rough chars-per-token used to estimate tool-result size without a tokenizer.
NUM_CHARS_PER_TOKEN = 4
# A text tool result larger than this (in estimated tokens) is evicted to the VFS.
TOOL_RESULT_TOKEN_LIMIT_BEFORE_EVICT = 20_000
# Where evicted tool results and parsed documents are stored in the VFS.
LARGE_TOOL_RESULTS_PREFIX = "/large_tool_results"
PARSED_DOCUMENTS_PREFIX = "/parsed_documents"
# parse_document output larger than this (estimated tokens) is saved to the VFS
# and only a preview is returned inline.
PARSE_RESULT_TOKEN_LIMIT = 2_000

# Tools whose results are never evicted: their output is already bounded, or
# offloading it would break the read/search loop (you'd offload a read of an
# offloaded file, etc.).
TOOLS_EXCLUDED_FROM_EVICTION = frozenset(
    {"ls", "glob", "grep", "read_file", "edit_file", "write_file"}
)
