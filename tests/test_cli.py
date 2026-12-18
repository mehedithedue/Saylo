import sys

import pytest

import voice_agent.llm as llm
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
    for command in ("transcribe", "listen", "speak", "ask", "models"):
        assert command in out
