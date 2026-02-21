from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from aiogram.types import FSInputFile


_INVALID_FILENAME_CHARS_RE = re.compile(r"[\\/:*?\"<>|]+")


def _sanitize_path_part(value: str) -> str:
    sanitized = _INVALID_FILENAME_CHARS_RE.sub("_", value.strip())
    sanitized = re.sub(r"\s+", "_", sanitized)
    sanitized = re.sub(r"_+", "_", sanitized)
    sanitized = sanitized.strip(" ._")
    return sanitized or "_"


@dataclass(frozen=True)
class LocalWordImageStore:
    base_dir: Path

    def ensure_dirs(self) -> None:
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def word_dir(self, level_id: int, category_id: int) -> Path:
        return self.base_dir / str(level_id) / str(category_id)

    def image_path_png(self, level_id: int, category_id: int, word: str) -> Path:
        filename = f"{_sanitize_path_part(word)}.png"
        return self.word_dir(level_id, category_id) / filename

    def image_path_jpg(self, level_id: int, category_id: int, word: str) -> Path:
        filename = f"{_sanitize_path_part(word)}.jpg"
        return self.word_dir(level_id, category_id) / filename

    def image_path_jpeg(self, level_id: int, category_id: int, word: str) -> Path:
        filename = f"{_sanitize_path_part(word)}.jpeg"
        return self.word_dir(level_id, category_id) / filename

    def find_existing_path(self, level_id: int, category_id: int, word: str) -> Optional[Path]:
        png_path = self.image_path_png(level_id, category_id, word)
        if png_path.exists():
            return png_path

        jpg_path = self.image_path_jpg(level_id, category_id, word)
        if jpg_path.exists():
            return jpg_path

        jpeg_path = self.image_path_jpeg(level_id, category_id, word)
        if jpeg_path.exists():
            return jpeg_path

        return None

    def get_input_file(self, level_id: int, category_id: int, word: str) -> Optional[FSInputFile]:
        path = self.find_existing_path(level_id, category_id, word)
        if path is None:
            return None
        return FSInputFile(path)
