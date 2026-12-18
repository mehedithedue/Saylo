import dataclasses
import hashlib
import re
import sys

import huggingface_hub
import pytest

from voice_agent import models
from voice_agent.cli import main
from voice_agent.models import SttModel, download, load_catalog, resolve_stt_model
from voice_agent.stt import BACKENDS, stt_backend


def test_catalog_entries_are_complete_and_pinned():
    default_id, catalog = load_catalog()
    assert default_id in catalog
    for model in catalog.values():
        assert re.fullmatch(r"[0-9a-f]{40}", model.revision), model.id
        assert re.fullmatch(r"[0-9a-f]{64}", model.sha256), model.id
        assert model.runtime == "transcribe-cpp"
        assert model.size_mib > 0 and model.license and model.license_url.startswith("https://")


def test_resolve_uses_a_given_file_in_place(tmp_path):
    model_file = tmp_path / "my-model.gguf"
    model_file.write_bytes(b"gguf")
    assert resolve_stt_model(str(model_file)) == SttModel(model_file)


def test_resolve_reads_env(monkeypatch, tmp_path):
    model_file = tmp_path / "env-model.gguf"
    model_file.write_bytes(b"gguf")
    monkeypatch.setenv("SAYLO_STT_MODEL", str(model_file))
    assert resolve_stt_model().path == model_file


def test_resolve_reports_missing_file_and_unknown_id(tmp_path):
    with pytest.raises(FileNotFoundError):
        resolve_stt_model(str(tmp_path / "missing.gguf"))
    with pytest.raises(ValueError, match="Unknown model 'nope'"):
        resolve_stt_model("nope")


def test_resolve_never_downloads_and_says_how_to(monkeypatch):
    monkeypatch.delenv("SAYLO_STT_MODEL", raising=False)
    monkeypatch.setattr(models, "cached_path", lambda model: None)
    default_id, _ = load_catalog()
    with pytest.raises(RuntimeError, match=f"voice-agent models download {default_id}"):
        resolve_stt_model()


def fake_model(tmp_path, content=b"model bytes"):
    _, catalog = load_catalog()
    model = next(iter(catalog.values()))
    model_file = tmp_path / model.filename
    model_file.write_bytes(content)
    return dataclasses.replace(model, sha256=hashlib.sha256(b"model bytes").hexdigest()), model_file


def test_download_checks_the_hash(monkeypatch, tmp_path):
    model, model_file = fake_model(tmp_path)
    monkeypatch.setattr(huggingface_hub, "hf_hub_download", lambda *a, **k: str(model_file))
    assert download(model) == model_file

    model_file.write_bytes(b"tampered")
    with pytest.raises(RuntimeError, match="SHA-256"):
        download(model)


def test_cli_download_needs_confirmation_when_not_interactive(monkeypatch, capsys):
    monkeypatch.setattr(models, "cached_path", lambda model: None)
    monkeypatch.setattr(models, "download", lambda model: pytest.fail("must not download"))
    monkeypatch.setattr(sys, "argv", ["voice-agent", "models", "download"])
    monkeypatch.setattr(sys.stdin, "isatty", lambda: False)
    assert main() == 1
    captured = capsys.readouterr()
    assert "license:" in captured.out and "--yes" in captured.err


def test_stt_backend_defaults_to_cpu_and_validates(monkeypatch):
    monkeypatch.delenv("SAYLO_STT_BACKEND", raising=False)
    assert stt_backend() == "cpu"
    monkeypatch.setenv("SAYLO_STT_BACKEND", "auto")
    assert stt_backend() == "auto"
    assert stt_backend("vulkan") == "vulkan"
    assert "cpu" in BACKENDS
    with pytest.raises(ValueError, match="Unknown STT backend"):
        stt_backend("gpu")
