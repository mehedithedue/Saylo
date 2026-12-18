"""Find, download and verify the speech-to-text model Saylo should use.

A model can be named two ways (flag `--model` or env `SAYLO_STT_MODEL`):

- a catalogue ID such as "parakeet-unified-en-0.6b", resolved through the
  shared Hugging Face cache (downloaded with `voice-agent models download`);
- a path to your own model file, used in place and never copied.

Nothing is downloaded unless the user asks for it.
"""

from dataclasses import dataclass
from hashlib import sha256
from importlib.resources import files
import os
from pathlib import Path
import tomllib


@dataclass(frozen=True)
class CatalogModel:
    id: str
    name: str
    runtime: str
    languages: list[str]
    repo_id: str
    filename: str
    revision: str
    sha256: str
    size_mib: int
    license: str
    license_url: str


@dataclass(frozen=True)
class SttModel:
    """A model file on disk and the engine that loads it."""

    path: Path
    runtime: str = "transcribe-cpp"


def load_catalog() -> tuple[str, dict[str, CatalogModel]]:
    """Return the default STT model ID and every catalogue entry."""
    data = tomllib.loads(files("voice_agent").joinpath("model_catalog.toml").read_text("utf-8"))
    models = {model_id: CatalogModel(id=model_id, **fields) for model_id, fields in data["stt"].items()}
    return data["default_stt"], models


def cached_path(model: CatalogModel) -> Path | None:
    """Where the pinned file sits in the Hugging Face cache, without any network call."""
    from huggingface_hub import try_to_load_from_cache

    found = try_to_load_from_cache(model.repo_id, model.filename, revision=model.revision)
    return Path(found) if isinstance(found, str) else None


def file_sha256(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def download(model: CatalogModel) -> Path:
    """Download the pinned file into the shared Hugging Face cache and check its hash.

    An identical file already in the cache (for example one Handy downloaded)
    is reused, not downloaded again.
    """
    from huggingface_hub import hf_hub_download

    path = Path(hf_hub_download(model.repo_id, model.filename, revision=model.revision))
    if file_sha256(path) != model.sha256:
        raise RuntimeError(f"{path} does not match the expected SHA-256; delete it and download again.")
    return path


def resolve_stt_model(value: str | None = None) -> SttModel:
    """Turn a flag, SAYLO_STT_MODEL, or the catalogue default into a model on disk."""
    default_id, catalog = load_catalog()
    value = value or os.environ.get("SAYLO_STT_MODEL") or default_id

    if value in catalog:
        model = catalog[value]
        path = cached_path(model)
        if path is None:
            raise RuntimeError(
                f"Model {value!r} is not downloaded yet ({model.size_mib} MiB). "
                f"Run: voice-agent models download {value}"
            )
        return SttModel(path, model.runtime)

    path = Path(value).expanduser()
    if path.is_file():
        return SttModel(path)
    if path.suffix or os.sep in value:
        raise FileNotFoundError(f"Model file does not exist: {path}")
    known = ", ".join(sorted(catalog))
    raise ValueError(f"Unknown model {value!r}. Use a path to a model file or one of: {known}")
