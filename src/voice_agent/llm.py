"""Ask a chat LLM through Pydantic AI and stream back the reply text."""

from collections.abc import AsyncIterator, Iterator
import os

# Local-first: no startup banner and no daily "new version?" request to the internet.
os.environ.setdefault("PYDANTIC_AI_NO_BANNER", "1")
os.environ.setdefault("PYDANTIC_AI_NO_VERSION_CHECK", "1")

from pydantic_ai import Agent  # noqa: E402  (must follow the settings above)
from pydantic_ai.exceptions import RunTimedOut  # noqa: E402
from pydantic_ai.messages import ModelMessage, ModelRequest, UserPromptPart  # noqa: E402
from pydantic_ai.models import Model  # noqa: E402
from pydantic_ai.models.function import AgentInfo, FunctionModel  # noqa: E402

VOICE_INSTRUCTIONS = (
    "You are Saylo, a helpful voice assistant. Your replies are read aloud, "
    "so answer in one to three short, natural sentences. Do not use markdown, "
    "lists, code blocks, emoji, or URLs."
)
DEFAULT_TIMEOUT = 60.0


async def _echo_stream(messages: list[ModelMessage], info: AgentInfo) -> AsyncIterator[str]:
    """Offline stand-in model: repeat the latest user message, word by word."""
    user_text = next(
        part.content
        for message in reversed(messages) if isinstance(message, ModelRequest)
        for part in reversed(message.parts) if isinstance(part, UserPromptPart)
    )
    for index, word in enumerate(f"You said: {user_text}".split(" ")):
        yield word if index == 0 else f" {word}"


ECHO_MODEL = FunctionModel(stream_function=_echo_stream, model_name="echo")


def resolve_model(name: Model | str | None = None) -> Model | str:
    """Pick the model: an argument, else SAYLO_LLM_MODEL, else the offline echo model.

    Anything other than "echo" is a Pydantic AI model string such as
    "google:gemini-…", "openai:gpt-…" or "ollama:llama3.2". Each provider reads
    its own key from the environment (GOOGLE_API_KEY, OPENAI_API_KEY, …).
    """
    if isinstance(name, Model):
        return name
    name = name or os.environ.get("SAYLO_LLM_MODEL") or "echo"
    return ECHO_MODEL if name == "echo" else name


def stream_reply(
    user_text: str, model: Model | str | None = None, timeout: float = DEFAULT_TIMEOUT
) -> Iterator[str]:
    """Yield the reply text in pieces as the model produces them."""
    if not user_text.strip():
        raise ValueError("Enter something to ask the LLM.")
    agent = Agent(resolve_model(model), instructions=VOICE_INSTRUCTIONS)
    try:
        with agent.run_stream_sync(user_text, timeout=timeout) as result:
            yield from result.stream_text(delta=True, debounce_by=None)
    except RunTimedOut as error:
        raise RuntimeError(f"The LLM did not finish within {timeout:g} seconds; try again.") from error
