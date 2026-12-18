import asyncio

import pytest
from pydantic_ai import models
from pydantic_ai.exceptions import ModelHTTPError
from pydantic_ai.models.function import FunctionModel

from voice_agent.llm import ECHO_MODEL, VOICE_INSTRUCTIONS, resolve_model, stream_reply

# Any accidental call to a real provider fails the test instead of spending quota.
models.ALLOW_MODEL_REQUESTS = False


def test_echo_streams_word_by_word():
    pieces = list(stream_reply("turn on the light", "echo"))
    assert "".join(pieces) == "You said: turn on the light"
    assert len(pieces) == 6


def test_blank_text_is_rejected():
    with pytest.raises(ValueError):
        list(stream_reply("   ", "echo"))


def test_resolve_model_precedence(monkeypatch):
    monkeypatch.delenv("SAYLO_LLM_MODEL", raising=False)
    assert resolve_model() is ECHO_MODEL
    monkeypatch.setenv("SAYLO_LLM_MODEL", "google:some-model")
    assert resolve_model() == "google:some-model"
    assert resolve_model("ollama:llama3.2") == "ollama:llama3.2"
    assert resolve_model("echo") is ECHO_MODEL


def test_model_receives_voice_instructions_and_streams_deltas():
    seen = {}

    async def fake_stream(messages, info):
        seen["instructions"] = info.instructions
        for piece in ["The light", " is on", ". Anything else?"]:
            yield piece

    pieces = list(stream_reply("Is the light on?", FunctionModel(stream_function=fake_stream)))

    assert pieces == ["The light", " is on", ". Anything else?"]
    assert seen["instructions"] == VOICE_INSTRUCTIONS


def test_stalled_model_hits_timeout():
    async def stalled(messages, info):
        await asyncio.sleep(5)
        yield "too late"

    with pytest.raises(RuntimeError, match="did not finish within 0.2 seconds"):
        list(stream_reply("hi", FunctionModel(stream_function=stalled), timeout=0.2))


def test_provider_errors_surface_as_runtime_errors():
    async def failing(messages, info):
        raise ModelHTTPError(status_code=429, model_name="fake", body="quota exceeded")
        yield  # makes this an async generator

    with pytest.raises(RuntimeError, match="429"):
        list(stream_reply("hi", FunctionModel(stream_function=failing)))
