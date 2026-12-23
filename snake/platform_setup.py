"""Подготовка окружения Qt перед созданием ``QApplication``.

В некоторых файловых системах файлы, созданные в синхронизируемых папках,
могут получить флаг скрытости ``UF_HIDDEN``. Qt при поиске плагинов
пропускает скрытые файлы и не находит нужный платформенный плагин, из-за
чего приложение аварийно завершается. Функция
:func:`ensure_qt_plugins_visible` снимает этот флаг с каталога плагинов
PySide6 до первого обращения к Qt.
"""

from __future__ import annotations

import os
import stat
import subprocess
import sys
from pathlib import Path


def _has_hidden_flags(root: Path) -> bool:
    """True, если сам каталог или любой файл внутри помечен флагом hidden."""
    if os.lstat(root).st_flags & stat.UF_HIDDEN:
        return True
    for folder, dirs, files in os.walk(root):
        for name in (*dirs, *files):
            if os.lstat(os.path.join(folder, name)).st_flags & stat.UF_HIDDEN:
                return True
    return False


def ensure_qt_plugins_visible() -> None:
    """Снять флаг hidden с плагинов PySide6 (только для затронутых систем).

    На остальных системах и при отсутствии PySide6 функция ничего не делает.
    Ошибки игнорируются: если снять флаг не удалось, Qt выведет собственную
    диагностику.
    """
    if sys.platform != "darwin":
        return
    try:
        import PySide6
    except ImportError:
        return

    plugins = Path(PySide6.__file__).resolve().parent / "Qt" / "plugins"
    if not plugins.is_dir():
        return
    try:
        if not _has_hidden_flags(plugins):
            return
        subprocess.run(
            ["chflags", "-R", "nohidden", str(plugins)],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except OSError:
        pass
