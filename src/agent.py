from langchain.agents import create_agent

from src.context.context import Context
from src.middleware.api_middleware.middleware import ApiMiddleware
from src.middleware.ask_question_middleware.middleware import AskQuestionMiddleware
from src.middleware.dymanic_model.middleware import DynamicModelMiddleware
from src.middleware.dymanic_prompt.middleware import DynamicPromptMiddleware
from src.middleware.filesystem_middleware.middleware import FilesystemMiddleware
from src.middleware.skills_middleware.middleware import SkillsMiddleware
from src.middleware.subagent_middleware.middleware import SubagentMiddleware
from src.middleware.think_middleware.middleware import ThinkMiddleware
from src.middleware.todo_middleware.middleware import TodoListMiddleware

agent = create_agent(
    # Initial model; DynamicModelMiddleware overrides it per run from context.model.
    model="anthropic:claude-opus-4-7",
    tools=[],
    context_schema=Context,
    middleware=[
        # Order matters for the system prompt: DynamicPromptMiddleware SETS it,
        # TodoListMiddleware APPENDS to it — so prompt must come first.
        DynamicPromptMiddleware(),
        TodoListMiddleware(),
        ThinkMiddleware(),
        FilesystemMiddleware(),
        ApiMiddleware(),
        SkillsMiddleware(),
        SubagentMiddleware(),
        AskQuestionMiddleware(),
        DynamicModelMiddleware(),
    ],
)
