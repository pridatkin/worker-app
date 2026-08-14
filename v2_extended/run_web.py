# -*- coding: utf-8 -*-
"""Запуск веб-интерфейса подсистемы учёта научных кадров.

Использование:
    python run_web.py [порт]

После запуска откройте в браузере http://127.0.0.1:8000
Внешние библиотеки не требуются — используется только стандартный
модуль http.server.
"""

import sys

from gpi_staff.webapp import run

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    run(port=port)
