# -*- coding: utf-8 -*-
"""Модуль person.py — абстрактный базовый класс PERSON.

Класс выделяет то общее, что присуще любому физическому лицу в системе
(фамилия, имя, отчество, год рождения), независимо от того, является оно
работником, соискателем или внешним экспертом. Класс WORKER наследуется
от PERSON, что соответствует пункту «Наследование» кейс-задачи № 4.

Класс объявлен абстрактным: создать объект «просто человек» нельзя,
поскольку метод role_title() не имеет содержательной реализации на этом
уровне абстракции.
"""

from abc import ABC, abstractmethod
from datetime import date

from .validators import validate_birth_year, validate_name_part, validate_optional_patronymic


class Person(ABC):
    """Физическое лицо.

    Атрибуты хранятся в защищённых полях (префикс подчёркивания) и доступны
    только через свойства, что исключает присвоение некорректных значений
    в обход проверок.
    """

    def __init__(self, surname, name, patronymic="", birth_year=None):
        """Создать физическое лицо, проверив все переданные значения.

        Проверки выполняются до присваивания, поэтому объект не может
        существовать в состоянии, нарушающем ограничения предметной
        области.
        """
        self._surname = validate_name_part(surname, "фамилия")
        self._name = validate_name_part(name, "имя")
        self._patronymic = validate_optional_patronymic(patronymic)
        self._birth_year = validate_birth_year(birth_year) if birth_year is not None else None

    # ------------------------------------------------------------------
    # Свойства (инкапсуляция)
    # ------------------------------------------------------------------

    @property
    def surname(self):
        """Фамилия."""
        return self._surname

    @surname.setter
    def surname(self, value):
        """Установить фамилию с проверкой допустимости значения."""
        self._surname = validate_name_part(value, "фамилия")

    @property
    def name(self):
        """Имя."""
        return self._name

    @name.setter
    def name(self, value):
        """Установить имя с проверкой допустимости значения."""
        self._name = validate_name_part(value, "имя")

    @property
    def patronymic(self):
        """Отчество (может отсутствовать)."""
        return self._patronymic

    @patronymic.setter
    def patronymic(self, value):
        """Установить отчество; пустое значение допускается."""
        self._patronymic = validate_optional_patronymic(value)

    @property
    def birth_year(self):
        """Год рождения (может не указываться)."""
        return self._birth_year

    @birth_year.setter
    def birth_year(self, value):
        """Установить год рождения; None означает, что год не указан."""
        self._birth_year = validate_birth_year(value) if value is not None else None

    # ------------------------------------------------------------------
    # Вычисляемые свойства
    # ------------------------------------------------------------------

    @property
    def full_name(self):
        """Полное имя: «Иванцов Артём Петрович»."""
        return " ".join(part for part in (self._surname, self._name, self._patronymic) if part)

    @property
    def short_name(self):
        """Фамилия и инициалы: «Иванцов А.П.».

        Поле, которое задание требует хранить в классе WORKER, здесь не
        хранится, а вычисляется. Это исключает рассогласование между полным
        именем и инициалами при изменении фамилии.
        """
        initials = "".join("%s." % part[0] for part in (self._name, self._patronymic) if part)
        return "%s %s" % (self._surname, initials) if initials else self._surname

    def age(self, on_date=None):
        """Полное число лет на указанную дату (None, если год рождения не задан)."""
        if self._birth_year is None:
            return None
        on_date = on_date or date.today()
        return on_date.year - self._birth_year

    # ------------------------------------------------------------------
    # Абстрактный интерфейс
    # ------------------------------------------------------------------

    @abstractmethod
    def role_title(self):
        """Наименование роли лица в системе. Определяется в подклассах."""

    # ------------------------------------------------------------------
    # Служебные методы
    # ------------------------------------------------------------------

    def __str__(self):
        """Строковое представление: фамилия с инициалами и наименование роли."""
        return "%s — %s" % (self.short_name, self.role_title())

    def __eq__(self, other):
        """Сравнение по полному имени и году рождения.

        Именно эта пара значений считается в системе признаком одного
        и того же физического лица, поэтому по ней же определяется
        совпадение записей при добавлении работника.
        """
        if not isinstance(other, Person):
            return NotImplemented
        return (self.full_name, self._birth_year) == (other.full_name, other._birth_year)

    def __hash__(self):
        """Хеш согласован с __eq__ — объекты можно хранить в множествах."""
        return hash((self.full_name, self._birth_year))
