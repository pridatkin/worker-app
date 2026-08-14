# -*- coding: utf-8 -*-
"""Запуск всех тестов проекта.

Используется модуль unittest стандартной библиотеки — установка внешних
пакетов не требуется.

Использование:
    python run_tests.py
"""

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TESTS = ROOT / "tests"

for folder in ("v2_extended", "v1_minimal"):
    sys.path.insert(0, str(ROOT / folder))
sys.path.insert(0, str(TESTS))

if __name__ == "__main__":
    suite = unittest.TestLoader().discover(str(TESTS), pattern="test_*.py")
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
