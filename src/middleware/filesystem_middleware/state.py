from typing import Annotated, NotRequired

from langchain.agents.middleware.types import AgentState

from src.middleware.filesystem_middleware.schema import FileData
from src.middleware.filesystem_middleware.utils import file_data_reducer


class FilesystemState(AgentState):
    """Agent state extended with an in-state virtual filesystem."""

    files: Annotated[NotRequired[dict[str, FileData]], file_data_reducer]
    """Virtual filesystem: absolute path -> FileData. Merged via file_data_reducer
    (a `None` value deletes the path)."""
