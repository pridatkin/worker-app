# -*- coding: utf-8 -*-
"""Запуск консольного интерфейса подсистемы учёта научных кадров.

Использование:
    python run_cli.py
"""

import sys

from gpi_staff.cli import run

if __name__ == "__main__":
    try:
        run()
    except (KeyboardInterrupt, EOFError):
        print("\nРабота прервана пользователем.")
        sys.exit(0)
