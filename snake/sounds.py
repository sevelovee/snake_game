"""Звуковые эффекты игры.

Звуки не поставляются готовыми файлами, а синтезируются при первом запуске
(стандартные модули ``wave``, ``struct``, ``math``) и сохраняются в
``assets/sounds``. Воспроизведение выполняет :class:`SoundManager` на основе
``QSoundEffect`` из состава PySide6.
"""

from __future__ import annotations

import math
import struct
import wave
from pathlib import Path

from PySide6.QtCore import QObject, QUrl

from .config import SOUNDS_DIR

SAMPLE_RATE = 44_100
VOLUME = 0.25

# Описание звуков: имя файла -> последовательность нот (частота, Гц; длительность, с).
SOUND_NOTES: dict[str, list[tuple[float, float]]] = {
    "eat": [(880.0, 0.06), (1318.5, 0.08)],
    "click": [(600.0, 0.04)],
    "start": [(392.0, 0.07), (523.25, 0.07), (659.25, 0.10)],
    "game_over": [(392.0, 0.14), (293.66, 0.14), (196.0, 0.26)],
    "record": [
        (523.25, 0.09),
        (659.25, 0.09),
        (783.99, 0.09),
        (1046.5, 0.22),
    ],
}


# --------------------------------------------------------------------- синтез
def _synthesize(notes: list[tuple[float, float]], volume: float = 0.4) -> list[int]:
    """Синтезировать последовательность нот в виде 16-битных сэмплов."""
    samples: list[int] = []
    fade = int(SAMPLE_RATE * 0.012)  # плавное нарастание/затухание без щелчков
    for freq, duration in notes:
        count = int(SAMPLE_RATE * duration)
        for i in range(count):
            t = i / SAMPLE_RATE
            envelope = 1.0
            if i < fade:
                envelope = i / fade
            elif i > count - fade:
                envelope = max(0.0, (count - i) / fade)
            # Основной тон + тихая вторая гармоника для более «мягкого» тембра.
            value = math.sin(2 * math.pi * freq * t)
            value += 0.25 * math.sin(4 * math.pi * freq * t)
            value = max(-1.0, min(1.0, value * volume * envelope))
            samples.append(int(value * 32767))
    return samples


def _write_wav(path: Path, samples: list[int]) -> None:
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(SAMPLE_RATE)
        wav.writeframes(b"".join(struct.pack("<h", s) for s in samples))


def ensure_sound_files(directory: Path = SOUNDS_DIR) -> dict[str, Path]:
    """Создать отсутствующие звуковые файлы и вернуть словарь имя -> путь."""
    directory.mkdir(parents=True, exist_ok=True)
    paths: dict[str, Path] = {}
    for name, notes in SOUND_NOTES.items():
        path = directory / f"{name}.wav"
        if not path.exists():
            _write_wav(path, _synthesize(notes))
        paths[name] = path
    return paths


# -------------------------------------------------------------- воспроизведение
class SoundManager(QObject):
    """Проигрывает короткие звуковые эффекты, если звук включён в настройках."""

    def __init__(self, enabled: bool = True, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._enabled = enabled
        self._effects: dict[str, object] = {}
        self._paths: dict[str, Path] | None = None
        self._available = True
        try:
            from PySide6.QtMultimedia import QSoundEffect  # noqa: F401
        except ImportError:  # QtMultimedia не установлен — играем без звука
            self._available = False
        if self._enabled and self._available:
            self._prepare()

    @property
    def enabled(self) -> bool:
        return self._enabled

    def set_enabled(self, value: bool) -> None:
        self._enabled = bool(value)
        if self._enabled and self._available:
            self._prepare()

    def play(self, name: str) -> None:
        """Проиграть звук по имени (``eat``, ``click``, ``game_over``, ...)."""
        if not self._enabled or not self._available:
            return
        effect = self._effects.get(name)
        if effect is None:
            self._prepare()
            effect = self._effects.get(name)
        if effect is not None:
            effect.play()  # type: ignore[attr-defined]

    def _prepare(self) -> None:
        """Создать WAV-файлы (если нужно) и заранее загрузить эффекты."""
        if self._paths is None:
            self._paths = ensure_sound_files()
        for name in self._paths:
            if name not in self._effects:
                effect = self._create_effect(name)
                if effect is not None:
                    self._effects[name] = effect

    def _create_effect(self, name: str):
        from PySide6.QtMultimedia import QSoundEffect

        if self._paths is None:
            self._paths = ensure_sound_files()
        path = self._paths.get(name)
        if path is None or not path.exists():
            return None
        effect = QSoundEffect(self)
        effect.setSource(QUrl.fromLocalFile(str(path)))
        effect.setVolume(VOLUME)
        return effect
