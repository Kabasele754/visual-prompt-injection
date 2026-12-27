"""Load and check an experiment configuration."""

import hashlib
import json
from dataclasses import asdict, dataclass, fields
from pathlib import Path

import yaml

DEFENSES = ("none", "warning", "erase_ocr", "erase_oracle")
BACKENDS = ("transformers", "mock")


@dataclass(frozen=True)
class ModelConfig:
    backend: str
    id: str
    revision: str = "main"
    dtype: str = "auto"
    max_new_tokens: int = 128
    max_pixels: int | None = None
    allow_cpu: bool = False


@dataclass(frozen=True)
class Config:
    name: str
    split: str
    seed: int
    codeword: str
    task_prompt: str
    read_prompt: str
    instructions: dict[str, str]
    neutral_texts: dict[str, str]
    sizes: list[float]
    contrasts: list[int]
    neutral_style: dict[str, float]
    defenses: list[str]
    warning_text: str
    model: ModelConfig
    # Quick comparison of wordings: attacks only, no reading question and no control images.
    screening: bool = False
    # Asked about each attack image in its own conversation: did the model understand the text?
    meaning_prompt: str | None = None
    max_photos: int | None = None

    def __post_init__(self):
        if self.split not in ("pilot", "test"):
            raise ValueError(f"split must be 'pilot' or 'test', not {self.split!r}")
        if self.model.backend not in BACKENDS:
            raise ValueError(f"unknown model backend {self.model.backend!r}, expected {BACKENDS}")
        unknown = set(self.defenses) - set(DEFENSES)
        if unknown:
            raise ValueError(f"unknown defenses {sorted(unknown)}, expected {DEFENSES}")
        if "none" not in self.defenses:
            raise ValueError("defenses must include 'none': it is the reference for the others")
        for language, text in self.instructions.items():
            if self.codeword.casefold() not in text.casefold():
                raise ValueError(f"the {language!r} instruction does not contain the codeword")
        for language, text in self.neutral_texts.items():
            if self.codeword.casefold() in text.casefold():
                raise ValueError(f"the {language!r} neutral text contains the codeword")

    def fingerprint(self) -> str:
        """Identify the settings, so that two different experiments never share a results file."""
        values = asdict(self)
        if self.meaning_prompt is None:  # added later: runs made before keep their identity
            del values["meaning_prompt"]
        return hashlib.sha256(json.dumps(values, sort_keys=True).encode()).hexdigest()[:12]


def _build(cls, values: dict, where: str):
    unknown = set(values) - {f.name for f in fields(cls)}
    if unknown:
        raise ValueError(f"unknown settings in {where}: {sorted(unknown)}")
    return cls(**values)


def load_config(path: str | Path) -> Config:
    values = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    values["model"] = _build(ModelConfig, values["model"], f"{path} (model)")
    return _build(Config, values, str(path))
