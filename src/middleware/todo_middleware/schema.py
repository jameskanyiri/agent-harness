from typing import Literal, TypedDict


class Todo(TypedDict):
    """A single todo item."""

    id: str
    """Unique identifier for the todo item."""

    content: str
    """Description of the work this item represents."""

    status: Literal["pending", "in_progress", "completed"]
    """Lifecycle state: not started, being worked on, or finished."""


class WriteTodoInput(TypedDict):
    """Input schema for the `write_todos` tool."""

    todos: list[Todo]
    """The full todo list to write (replaces any prior list)."""
