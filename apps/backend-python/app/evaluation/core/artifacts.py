from __future__ import annotations

import hashlib
import shutil
from pathlib import Path
from typing import Iterable


REPORT_MANIFEST_SCHEMA_VERSION = "1.0"


def reset_run_targets(targets: Iterable[Path]) -> list[Path]:
    """Validate all run targets, then remove complete existing runs."""

    unique_targets = list(dict.fromkeys(Path(target) for target in targets))
    existing = [target for target in unique_targets if target.exists()]
    invalid = [target for target in existing if not target.is_dir()]
    if invalid:
        formatted = "\n".join(f"- {target}" for target in invalid)
        raise ValueError(f"Evaluation run targets must be directories:\n{formatted}")
    for target in existing:
        shutil.rmtree(target)
    return unique_targets


def prepare_run_directory(target: Path) -> Path:
    reset_run_targets([target])
    target.mkdir(parents=True, exist_ok=False)
    return target


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def artifact_descriptor(path: Path) -> dict[str, str | int]:
    return {
        "path": str(path.resolve()),
        "sha256": sha256_file(path),
        "bytes": path.stat().st_size,
    }
