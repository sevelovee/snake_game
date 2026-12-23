"""Сохранение настроек пользователя между запусками (QSettings)."""

from __future__ import annotations

from PySide6.QtCore import QSettings

from .config import (
    APP_ID,
    DEFAULT_DIFFICULTY,
    DEFAULT_MODE,
    DIFFICULTIES,
    MODES,
    ORG_NAME,
)


class SettingsStore:
    """Обёртка над QSettings с проверкой значений по умолчанию.

    QSettings сам выбирает подходящее хранилище для операционной системы
    (реестр Windows или ini-файл Linux).
    """

    def __init__(self, qsettings: QSettings | None = None) -> None:
        self._s = qsettings or QSettings(ORG_NAME, APP_ID)

    # --- имя игрока -----------------------------------------------------
    @property
    def player_name(self) -> str:
        return str(self._s.value("player/name", "", type=str))

    @player_name.setter
    def player_name(self, value: str) -> None:
        self._s.setValue("player/name", value.strip()[:24])

    # --- сложность ------------------------------------------------------
    @property
    def difficulty(self) -> str:
        value = str(self._s.value("game/difficulty", DEFAULT_DIFFICULTY, type=str))
        return value if value in DIFFICULTIES else DEFAULT_DIFFICULTY

    @difficulty.setter
    def difficulty(self, value: str) -> None:
        if value in DIFFICULTIES:
            self._s.setValue("game/difficulty", value)

    # --- режим поля -----------------------------------------------------
    @property
    def mode(self) -> str:
        value = str(self._s.value("game/mode", DEFAULT_MODE, type=str))
        return value if value in MODES else DEFAULT_MODE

    @mode.setter
    def mode(self, value: str) -> None:
        if value in MODES:
            self._s.setValue("game/mode", value)

    # --- звук -----------------------------------------------------------
    @property
    def sound_enabled(self) -> bool:
        return bool(self._s.value("sound/enabled", True, type=bool))

    @sound_enabled.setter
    def sound_enabled(self, value: bool) -> None:
        self._s.setValue("sound/enabled", bool(value))

    def sync(self) -> None:
        self._s.sync()
