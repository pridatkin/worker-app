# -*- coding: utf-8 -*-
"""Пакет gpi_staff — подсистема учёта научных кадров.

Версия 2 (расширенная) — итерация 2 учебного проекта, выполненного
в рамках производственной практики на базе ИОФ РАН.

Состав пакета:
    exceptions.py   — исключения предметной области;
    validators.py   — проверка корректности данных;
    nomenclature.py — справочники должностей, подразделений и учёных степеней;
    person.py       — абстрактный базовый класс PERSON;
    worker.py       — класс WORKER;
    roles.py        — специализации класса WORKER (полиморфизм);
    staff.py        — класс-контейнер STAFF;
    demo_data.py    — демонстрационный набор данных;
    cli.py          — консольный интерфейс;
    webapp.py       — веб-интерфейс.
"""

from .exceptions import (
    DuplicateWorkerError,
    StaffError,
    ValidationError,
    WorkerNotFoundError,
)
from .nomenclature import Degree, Department, Position
from .person import Person
from .roles import AdminStaff, Engineer, Postgraduate, Researcher, create_worker
from .staff import Staff
from .worker import Worker

__all__ = [
    "AdminStaff", "Degree", "Department", "DuplicateWorkerError", "Engineer",
    "Person", "Position", "Postgraduate", "Researcher", "Staff", "StaffError",
    "ValidationError", "Worker", "WorkerNotFoundError", "create_worker",
]

__version__ = "2.0"
