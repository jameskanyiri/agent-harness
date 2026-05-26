from langchain.agents.middleware.types import (
    AgentMiddleware,
    ContextT,
    ModelRequest,
    ToolCallRequest,
)
from langchain_core.messages import SystemMessage, ToolMessage
from langgraph.types import Command

from src.middleware.filesystem_middleware.config import (
    LARGE_TOOL_RESULTS_PREFIX,
    TOOL_RESULT_TOKEN_LIMIT_BEFORE_EVICT,
    TOOLS_EXCLUDED_FROM_EVICTION,
)
from src.middleware.filesystem_middleware.prompt import FILESYSTEM_SYSTEM_PROMPT, TOO_LARGE_TOOL_MSG
from src.middleware.filesystem_middleware.state import FilesystemState
from src.middleware.filesystem_middleware.tools.create_document_tool import create_document
from src.middleware.filesystem_middleware.tools.edit_file_tool import edit_file
from src.middleware.filesystem_middleware.tools.glob_tool import glob
from src.middleware.filesystem_middleware.tools.grep_tool import grep
from src.middleware.filesystem_middleware.tools.ls_tool import ls
from src.middleware.filesystem_middleware.tools.parse_document_tool import parse_document
from src.middleware.filesystem_middleware.tools.read_file_tool import read_file
from src.middleware.filesystem_middleware.tools.render_artifact_tool import render_artifact
from src.middleware.filesystem_middleware.tools.share_artifact_tool import share_artifact
from src.middleware.filesystem_middleware.tools.write_file_tool import write_file
from src.middleware.filesystem_middleware.utils import (
    create_file_data,
    estimate_tokens,
    make_preview,
    sanitize_tool_call_id,
)


def _tool_message_of(response: ToolMessage | Command) -> ToolMessage | None:
    """Pull the ToolMessage out of a tool's result (ToolMessage or Command)."""
    if isinstance(response, ToolMessage):
        return response
    if isinstance(response, Command) and isinstance(response.update, dict):
        for m in response.update.get("messages", []) or []:
            if isinstance(m, ToolMessage):
                return m
    return None


def _text_of(message: ToolMessage) -> str:
    """Text of a ToolMessage; empty for purely non-text (multimodal) content."""
    content = message.content
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "\n".join(
            b.get("text", "") for b in content if isinstance(b, dict) and b.get("type") == "text"
        )
    return ""


class FilesystemMiddleware(AgentMiddleware[FilesystemState, ContextT]):
    """In-state virtual filesystem: create/read/edit files and offload large results.

    - Registers the 6 file tools + `parse_document`/`create_document`, and the
      `files` state key.
    - Appends filesystem guidance to the system prompt each call.
    - Offloads oversized tool results to the VFS (`/large_tool_results/`),
      replacing the inline content with a preview + path.

    Run AFTER any middleware that *sets* the system message (DynamicPromptMiddleware),
    since it *appends* to the existing one.
    """

    state_schema = FilesystemState

    def __init__(self) -> None:
        super().__init__()
        self.tools = [
            ls,
            read_file,
            write_file,
            edit_file,
            glob,
            grep,
            parse_document,
            create_document,
            render_artifact,
            share_artifact,
        ]

    # ── System prompt injection ──────────────────────────────────────────────
    def _inject_system_prompt(self, request: ModelRequest) -> ModelRequest:
        extra = {"type": "text", "text": FILESYSTEM_SYSTEM_PROMPT}
        if request.system_message is not None:
            new_content = [*request.system_message.content_blocks, extra]
        else:
            new_content = [extra]
        return request.override(system_message=SystemMessage(content=new_content))

    def wrap_model_call(self, request, handler):
        return handler(self._inject_system_prompt(request))

    async def awrap_model_call(self, request, handler):
        return await handler(self._inject_system_prompt(request))

    # ── Context offloading ────────────────────────────────────────────────────
    def _maybe_offload(
        self, request: ToolCallRequest, response: ToolMessage | Command
    ) -> ToolMessage | Command:
        tool_name = request.tool_call.get("name", "")
        if tool_name in TOOLS_EXCLUDED_FROM_EVICTION:
            return response

        message = _tool_message_of(response)
        if message is None:
            return response

        text = _text_of(message)
        if not text or estimate_tokens(text) <= TOOL_RESULT_TOKEN_LIMIT_BEFORE_EVICT:
            return response

        tool_call_id = message.tool_call_id or request.tool_call.get("id", "")
        path = f"{LARGE_TOOL_RESULTS_PREFIX}/{sanitize_tool_call_id(tool_call_id)}"
        replacement = ToolMessage(
            content=TOO_LARGE_TOOL_MSG.format(
                tool_call_id=tool_call_id, file_path=path, content_sample=make_preview(text)
            ),
            tool_call_id=tool_call_id,
            name=message.name,
            status=message.status,
        )
        files_update = {path: create_file_data(text)}

        # Preserve any other state updates the tool returned.
        if isinstance(response, Command) and isinstance(response.update, dict):
            update = {k: v for k, v in response.update.items() if k != "messages"}
            update["files"] = {**(update.get("files") or {}), **files_update}
            update["messages"] = [replacement]
            return Command(update=update)
        return Command(update={"files": files_update, "messages": [replacement]})

    def wrap_tool_call(self, request, handler):
        return self._maybe_offload(request, handler(request))

    async def awrap_tool_call(self, request, handler):
        return self._maybe_offload(request, await handler(request))
