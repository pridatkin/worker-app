# -*- coding: utf-8 -*-
"""
Модуль worker.py — описание класса WORKER.

Версия 1 (минимальная) — итерация 1 учебного проекта.
Предметная область: учёт сотрудников ИОФ РАН.

Согласно заданию описание класса и его методов вынесено в отдельный
модуль; программа, использующая класс, находится в модуле main.py.
"""

from datetime import date

CURRENT_YEAR = date.today().year
FOUNDATION_YEAR = 1982  # год основания ИОФ РАН


class Worker:
    """Работник организации.

    Поля класса (в объёме, предусмотренном заданием):
        surname   — фамилия и инициалы работника;
        position  — название занимаемой должности;
        salary    — заработная плата (оклад), руб.;
        hire_year — год поступления на работу.
    """

    #: счётчик существующих объектов класса (изменяется конструктором
    #: и деструктором, используется для демонстрации их работы)
    count = 0

    # ------------------------------------------------------------------
    # Конструкторы
    # ------------------------------------------------------------------

    def __init__(self, surname="Фамилия И.О.", position="должность не указана",
                 salary=0.0, hire_year=CURRENT_YEAR):
        """Основной конструктор.

        Вызванный без аргументов, работает как конструктор по умолчанию:
            w = Worker()
        Вызванный с аргументами — как конструктор с параметрами:
            w = Worker("Иванов И.И.", "с.н.с.", 85000, 2015)
        """
        self.surname = surname
        self.position = position
        self.salary = float(salary)
        self.hire_year = int(hire_year)
        Worker.count += 1

    @classmethod
    def from_string(cls, line, sep=";"):
        """Альтернативный конструктор: разбор строки.

        Формат строки: 'Иванов И.И.;с.н.с.;85000;2015'
        """
        parts = [part.strip() for part in line.split(sep)]
        if len(parts) != 4:
            raise ValueError(
                "Ожидалось 4 поля, разделённых '%s', получено %d" % (sep, len(parts))
            )
        return cls(parts[0], parts[1], float(parts[2]), int(parts[3]))

    @classmethod
    def from_dict(cls, data):
        """Альтернативный конструктор: создание объекта из словаря."""
        return cls(
            data.get("surname", "Фамилия И.О."),
            data.get("position", "должность не указана"),
            data.get("salary", 0.0),
            data.get("hire_year", CURRENT_YEAR),
        )

    @classmethod
    def newcomer(cls, surname, position):
        """Альтернативный конструктор: сотрудник, принятый в текущем году."""
        return cls(surname, position, 0.0, CURRENT_YEAR)

    # ------------------------------------------------------------------
    # Деструктор
    # ------------------------------------------------------------------

    def __del__(self):
        """Деструктор. Уменьшает счётчик существующих объектов.

        Момент вызова деструктора в Python не определён: объект
        уничтожается сборщиком мусора, а при завершении работы
        интерпретатора имена в модуле могут быть уже удалены — поэтому
        обращение к классу защищено обработчиком исключений.
        """
        try:
            Worker.count -= 1
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Методы изменения полей
    # ------------------------------------------------------------------

    def set_data(self, surname=None, position=None, salary=None, hire_year=None):
        """Изменить одно или несколько полей объекта.

        Незаданные (None) параметры оставляют соответствующее поле без изменений.
        """
        if surname is not None:
            self.surname = surname
        if position is not None:
            self.position = position
        if salary is not None:
            self.salary = float(salary)
        if hire_year is not None:
            self.hire_year = int(hire_year)

    def set_salary(self, salary):
        """Изменить оклад работника."""
        self.salary = float(salary)

    def set_position(self, position):
        """Изменить должность работника."""
        self.position = position

    # ------------------------------------------------------------------
    # Методы согласно заданию
    # ------------------------------------------------------------------

    def experience(self, year=CURRENT_YEAR):
        """Стаж работы в организации в годах (по состоянию на год year)."""
        return year - self.hire_year

    def has_experience_over(self, years, year=CURRENT_YEAR):
        """Превышает ли стаж работника заданное значение.

        Сравнение строгое: работник со стажем, в точности равным
        заданному значению, в выборку не попадает.
        """
        return self.experience(year) > years

    # ------------------------------------------------------------------
    # Методы отображения
    # ------------------------------------------------------------------

    def display(self):
        """Вывести сведения о работнике на дисплей."""
        print(self)

    def __str__(self):
        return "%-22s %-28s %10.2f руб.  с %d г. (стаж %d л.)" % (
            self.surname, self.position, self.salary,
            self.hire_year, self.experience(),
        )

    def __repr__(self):
        return "Worker(%r, %r, %r, %r)" % (
            self.surname, self.position, self.salary, self.hire_year
        )


def select_by_experience(workers, years, year=CURRENT_YEAR):
    """Отобрать работников, чей стаж превышает заданное значение.

    :param workers: список объектов Worker
    :param years:   пороговое значение стажа
    :return:        список отобранных объектов (возможно, пустой)
    """
    return [w for w in workers if w.has_experience_over(years, year)]
