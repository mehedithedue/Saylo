from pathlib import Path
import sys

import numpy as np
import pytest

import voice_agent.llm as llm
import voice_agent.microphone as microphone
import voice_agent.models as models
import voice_agent.playback as playback
import voice_agent.stt as stt
import voice_agent.tts as tts
from voice_agent.cli import main


def run_cli(monkeypatch, *argv):
    monkeypatch.setattr(sys, "argv", ["voice-agent", *argv])
    return main()


def test_ask_prints_streamed_reply(monkeypatch, capsys):
    monkeypatch.delenv("SAYLO_LLM_MODEL", raising=False)
    assert run_cli(monkeypatch, "ask", "hello there") == 0
    assert capsys.readouterr().out == "You said: hello there\n"


def test_ask_reports_errors_on_one_line(monkeypatch, capsys):
    assert run_cli(monkeypatch, "ask", "hi", "--llm", "nonsense") == 1
    assert capsys.readouterr().err.strip() == "voice-agent: Unknown model: nonsense"


def test_ctrl_c_exits_cleanly(monkeypatch, capsys):
    def interrupted(text, model=None):
        yield "Thinking"
        raise KeyboardInterrupt

    monkeypatch.setattr(llm, "stream_reply", interrupted)
    assert run_cli(monkeypatch, "ask", "hi") == 130
    captured = capsys.readouterr()
    assert captured.out == "Thinking"
    assert "cancelled" in captured.err


def test_missing_parakeet_model_is_reported(monkeypatch, capsys, tmp_path):
    assert run_cli(monkeypatch, "transcribe", "x.wav", "--model", str(tmp_path / "nope.gguf")) == 1
    assert "Model file does not exist" in capsys.readouterr().err


@pytest.mark.parametrize("argv", [[], ["--help"]])
def test_help_lists_all_commands(monkeypatch, capsys, argv):
    try:
        run_cli(monkeypatch, *argv)
    except SystemExit:
        pass
    out = capsys.readouterr().out
    for command in ("transcribe", "listen", "speak", "ask", "talk", "models"):
        assert command in out


@pytest.fixture
def voice_loop(monkeypatch):
    """Replace every audio and model stage with a fake; return the log of calls."""
    calls = []
    pcm = np.zeros(16, dtype=np.float32)

    def fake(module, name, result=None):
        def stage(*args):
            calls.append((name, args))
            return result
        monkeypatch.setattr(module, name, stage)

    monkeypatch.setattr(models, "resolve_stt_model", lambda value: Path("model.gguf"))
    for variable in ("SAYLO_STT_BACKEND", "SAYLO_TTS_URL", "SAYLO_TTS_VOICE"):
        monkeypatch.delenv(variable, raising=False)
    fake(microphone, "record_pcm", pcm)
    fake(stt, "transcribe_pcm", " hello there ")
    fake(llm, "stream_reply", ["Hi", " you."])
    fake(tts, "synthesize_wav")
    fake(playback, "play_wav")
    return calls


def test_talk_passes_each_result_to_the_next_stage(monkeypatch, capsys, voice_loop, tmp_path):
    output = tmp_path / "reply.wav"
    assert run_cli(monkeypatch, "talk", "--seconds", "3", "--llm", "echo", "--output", str(output)) == 0

    assert [name for name, _ in voice_loop] == [
        "record_pcm", "transcribe_pcm", "stream_reply", "synthesize_wav", "play_wav",
    ]
    calls = dict(voice_loop)
    assert calls["record_pcm"] == (3, "default")
    assert calls["stream_reply"] == ("hello there", "echo")
    assert calls["synthesize_wav"] == ("Hi you.", output, tts.DEFAULT_URL, tts.DEFAULT_VOICE)
    assert calls["play_wav"] == (output,)
    captured = capsys.readouterr()
    assert captured.out == "You:   hello there\nSaylo: Hi you.\n"
    assert "total wait" in captured.err


def test_talk_stops_before_the_llm_when_nothing_was_said(monkeypatch, capsys, voice_loop):
    monkeypatch.setattr(stt, "transcribe_pcm", lambda *args: " ")
    assert run_cli(monkeypatch, "talk") == 1
    assert [name for name, _ in voice_loop] == ["record_pcm"]
    assert "No speech was recognized" in capsys.readouterr().err


def test_talk_still_shows_the_reply_when_tts_fails(monkeypatch, capsys, voice_loop):
    def unavailable(*args):
        raise RuntimeError("Could not reach Kokoro")

    monkeypatch.setattr(tts, "synthesize_wav", unavailable)
    assert run_cli(monkeypatch, "talk") == 1
    assert "play_wav" not in dict(voice_loop)
    captured = capsys.readouterr()
    assert "Saylo: Hi you.\n" in captured.out
    assert "Could not reach Kokoro" in captured.err


def test_playback_without_ffplay_says_what_to_install(monkeypatch, tmp_path):
    monkeypatch.setenv("PATH", str(tmp_path))
    with pytest.raises(RuntimeError, match="needs ffplay"):
        playback.play_wav(tmp_path / "reply.wav")
