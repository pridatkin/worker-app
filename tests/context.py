# -*- coding: utf-8 -*-
"""Настройка путей импорта для тестов.

Модуль добавляет в sys.path каталоги обеих версий проекта, чтобы тесты
можно было запускать как из каталога tests, так и из корня репозитория.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

for folder in ("v2_extended", "v1_minimal"):
    path = str(ROOT / folder)
    if path not in sys.path:
        sys.path.insert(0, path)
