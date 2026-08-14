# -*- coding: utf-8 -*-
"""Модуль staff.py — класс-контейнер STAFF.

Класс инкапсулирует хранение объектов класса WORKER в стандартном списке
(List) и предоставляет операции над коллекцией: добавление, удаление,
поиск, сортировку, расчёт фонда оплаты труда и сохранение в файл.

Выделение контейнера в самостоятельный класс освобождает интерфейс
(консольный или веб-) от знания о внутреннем устройстве хранилища:
замена списка на базу данных потребует изменений только в этом модуле.
"""

import json
from datetime import date
from decimal import Decimal
from pathlib import Path

from .exceptions import DuplicateWorkerError, WorkerNotFoundError
from .nomenclature import Department, Position
from .roles import create_worker
from .worker import Worker, money


class Staff:
    """Штат организации — коллекция работников."""

    def __init__(self, workers=None, title="ИОФ РАН"):
        """Создать штат, при необходимости заполнив его готовым списком.

        Работники добавляются через метод add(), поэтому проверка
        на совпадение табельных номеров выполняется и при создании.
        """
        self.title = title
        #: для хранения объектов класса используется стандартный список List
        self._workers = []
        for worker in workers or []:
            self.add(worker)

    # ------------------------------------------------------------------
    # Операции над коллекцией
    # ------------------------------------------------------------------

    def add(self, worker):
        """Добавить работника в список."""
        if not isinstance(worker, Worker):
            raise TypeError("Ожидался объект класса Worker, получен %s" % type(worker).__name__)
        if any(w.personnel_number == worker.personnel_number for w in self._workers):
            raise DuplicateWorkerError(worker.personnel_number)
        self._workers.append(worker)
        return worker

    def remove(self, personnel_number):
        """Удалить работника по табельному номеру."""
        worker = self.get(personnel_number)
        self._workers.remove(worker)
        return worker

    def get(self, personnel_number):
        """Получить работника по табельному номеру."""
        for worker in self._workers:
            if worker.personnel_number == personnel_number:
                return worker
        raise WorkerNotFoundError(personnel_number)

    def clear(self):
        """Очистить список."""
        self._workers.clear()

    # ------------------------------------------------------------------
    # Поддержка стандартных операций языка
    # ------------------------------------------------------------------

    def __len__(self):
        """Число записей в штате — позволяет писать len(staff)."""
        return len(self._workers)

    def __iter__(self):
        """Обход работников — позволяет писать «for w in staff»."""
        return iter(self._workers)

    def __getitem__(self, index):
        """Доступ по индексу и срезу — позволяет писать staff[0]."""
        return self._workers[index]

    def __contains__(self, item):
        """Проверка вхождения по объекту или по табельному номеру.

        Позволяет писать «if number in staff», не раскрывая вызывающему
        коду внутреннее устройство хранилища.
        """
        key = item.personnel_number if isinstance(item, Worker) else item
        return any(w.personnel_number == key for w in self._workers)

    def __str__(self):
        """Краткая характеристика штата: наименование и число записей."""
        return "Штат «%s»: %d работник(ов)" % (self.title, len(self._workers))

    # ------------------------------------------------------------------
    # Выборки
    # ------------------------------------------------------------------

    def find_by_experience(self, years, strict=True, on_date=None, only_active=True):
        """Отобрать работников, чей стаж превышает заданное значение.

        Основная выборка, предусмотренная заданием. Возвращает список,
        который может быть пустым — обработка пустого результата возложена
        на вызывающий код (интерфейс).
        """
        return [
            w for w in self._workers
            if (w.is_active or not only_active)
            and w.has_experience_over(years, on_date=on_date, strict=strict)
        ]

    def find_by_department(self, department):
        """Отобрать работников указанного подразделения."""
        if not isinstance(department, Department):
            department = Department(str(department))
        return [w for w in self._workers if w.department is department]

    def find_by_position(self, position):
        """Отобрать работников, занимающих указанную должность."""
        if not isinstance(position, Position):
            position = Position(str(position))
        return [w for w in self._workers if w.position is position]

    def search(self, text):
        """Найти работников по фрагменту фамилии, имени или табельного номера."""
        text = str(text).strip().casefold()
        if not text:
            return list(self._workers)
        return [
            w for w in self._workers
            if text in w.full_name.casefold() or text in w.personnel_number.casefold()
        ]

    def active(self):
        """Работающие сотрудники."""
        return [w for w in self._workers if w.is_active]

    def sorted_by(self, key="name", reverse=False):
        """Отсортировать список по заданному признаку.

        Допустимые значения key: name, salary, experience, department, position.
        """
        keys = {
            "name": lambda w: w.full_name,
            "salary": lambda w: w.total_salary(),
            "experience": lambda w: w.experience_years(),
            "department": lambda w: str(w.department),
            "position": lambda w: str(w.position),
        }
        if key not in keys:
            raise ValueError("Недопустимый признак сортировки: %s" % key)
        return sorted(self._workers, key=keys[key], reverse=reverse)

    # ------------------------------------------------------------------
    # Аналитика
    # ------------------------------------------------------------------

    def payroll_total(self, on_date=None, only_active=True):
        """Фонд оплаты труда — сумма начислений по всем работникам.

        Расчёт выполняется полиморфно: для каждого работника вызывается
        метод total_salary() его собственного класса.
        """
        source = self.active() if only_active else self._workers
        return money(sum((w.total_salary(on_date) for w in source), Decimal("0")))

    def average_experience(self, on_date=None):
        """Средний стаж работающих сотрудников, лет."""
        source = self.active()
        if not source:
            return 0.0
        return round(sum(w.experience_years(on_date) for w in source) / len(source), 1)

    def headcount_by_department(self):
        """Численность работающих сотрудников по подразделениям."""
        result = {}
        for worker in self.active():
            result[str(worker.department)] = result.get(str(worker.department), 0) + 1
        return dict(sorted(result.items(), key=lambda pair: -pair[1]))

    def headcount_by_category(self):
        """Численность работающих сотрудников по категориям персонала.

        Наименование категории берётся из атрибута CATEGORY_TITLE класса
        самого работника, поэтому перечень категорий в контейнере не
        хранится: добавление новой категории персонала сводится
        к объявлению нового подкласса и не затрагивает этот модуль.
        """
        result = {}
        for worker in self.active():
            title = type(worker).CATEGORY_TITLE
            result[title] = result.get(title, 0) + 1
        return dict(sorted(result.items(), key=lambda pair: -pair[1]))

    def summary(self, on_date=None):
        """Сводные показатели по штату."""
        return {
            "Всего записей": len(self._workers),
            "Работают": len(self.active()),
            "Средний стаж, лет": self.average_experience(on_date),
            "Фонд оплаты труда, руб.": self.payroll_total(on_date),
        }

    # ------------------------------------------------------------------
    # Сохранение и загрузка
    # ------------------------------------------------------------------

    def to_list(self):
        """Представить штат в виде списка словарей."""
        return [w.to_dict() for w in self._workers]

    def save(self, path):
        """Сохранить штат в файл формата JSON."""
        path = Path(path)
        payload = {
            "title": self.title,
            "saved_at": date.today().isoformat(),
            "workers": self.to_list(),
        }
        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return path

    @classmethod
    def load(cls, path):
        """Загрузить штат из файла формата JSON."""
        path = Path(path)
        payload = json.loads(path.read_text(encoding="utf-8"))
        staff = cls(title=payload.get("title", "ИОФ РАН"))
        for item in payload.get("workers", []):
            staff.add(create_worker(item))
        return staff

    # ------------------------------------------------------------------
    # Отображение
    # ------------------------------------------------------------------

    def display(self, workers=None):
        """Вывести список работников в виде таблицы."""
        rows = self._workers if workers is None else workers
        if not rows:
            print("  Список пуст.")
            return
        for worker in rows:
            print("  %s" % worker)
