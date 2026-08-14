# -*- coding: utf-8 -*-
"""Модуль worker.py — класс WORKER.

Класс WORKER наследуется от абстрактного класса PERSON и дополняет его
сведениями, относящимися к трудовой деятельности: должность, подразделение,
оклад, даты приёма и увольнения.

Все поля, предусмотренные заданием, присутствуют:
    фамилия и инициалы работника — свойство short_name (наследуется от Person);
    название занимаемой должности — свойство position;
    зарплата                      — свойство base_salary и метод total_salary();
    год поступления на работу     — свойство hire_year (производное от hire_date).
"""

from datetime import date
from decimal import Decimal

from .exceptions import ValidationError
from .nomenclature import Department, Position
from .person import Person
from .validators import validate_dismissal_date, validate_hire_date, validate_salary

#: точность денежных величин — копейки
MONEY = Decimal("0.01")


def money(value):
    """Округлить денежную величину до копеек."""
    return Decimal(value).quantize(MONEY)


class Worker(Person):
    """Работник организации.

    Объекты класса неизменяемыми не являются: предусмотрены методы изменения
    полей, однако любое изменение проходит через проверку корректности.
    """

    #: наименование категории персонала для сводных отчётов; подклассы
    #: переопределяют это значение, поэтому класс-контейнер не содержит
    #: перечня категорий и не требует правки при добавлении новой
    CATEGORY_TITLE = "Прочие категории"

    #: число существующих объектов класса (для демонстрации работы
    #: конструкторов и деструктора)
    _instances = 0

    #: счётчик для автоматической генерации табельных номеров
    _last_number = 0

    # ------------------------------------------------------------------
    # Конструкторы
    # ------------------------------------------------------------------

    def __init__(self, surname, name, position, department,
                 base_salary=Decimal("0"), hire_date=None, patronymic="",
                 birth_year=None, dismissal_date=None, personnel_number=None):
        """Основной конструктор с параметрами.

        Обязательными являются фамилия, имя, должность и подразделение —
        без них запись о работнике не имеет смысла. Прочие параметры
        необязательны и имеют значения по умолчанию.
        """
        super().__init__(surname, name, patronymic, birth_year)
        self._position = self._check_position(position)
        self._department = self._check_department(department)
        self._base_salary = validate_salary(base_salary)
        self._hire_date = validate_hire_date(hire_date or date.today())
        self._dismissal_date = validate_dismissal_date(dismissal_date, self._hire_date)
        Worker._last_number += 1
        self._personnel_number = personnel_number or "T-%05d" % Worker._last_number
        Worker._instances += 1

    @classmethod
    def default(cls):
        """Конструктор по умолчанию.

        Создаёт запись о вакансии — объект-заготовку с заполненными
        значениями по умолчанию, которую предполагается доработать
        методами изменения полей.
        """
        return cls(
            surname="Вакансия",
            name="Открыта",
            position=Position.RESEARCHER,
            department=Department.ADMINISTRATION,
            base_salary=Decimal("0"),
            hire_date=date.today(),
        )

    @classmethod
    def hire(cls, surname, name, position, department, base_salary, patronymic=""):
        """Конструктор с параметрами: приём на работу текущей датой."""
        return cls(surname, name, position, department, base_salary,
                   hire_date=date.today(), patronymic=patronymic)

    @classmethod
    def from_string(cls, line, sep=";"):
        """Конструктор с параметрами: разбор строки.

        Формат: 'Фамилия;Имя;Отчество;должность;подразделение;оклад;ГГГГ-ММ-ДД'
        """
        parts = [part.strip() for part in line.split(sep)]
        if len(parts) != 7:
            raise ValidationError("строка", line, "ожидалось 7 полей, получено %d" % len(parts))
        return cls(
            surname=parts[0], name=parts[1], patronymic=parts[2],
            position=cls._check_position(parts[3]),
            department=cls._check_department(parts[4]),
            base_salary=parts[5], hire_date=parts[6],
        )

    @classmethod
    def base_kwargs(cls, data):
        """Извлечь из словаря параметры, общие для всех работников.

        Метод используется подклассами, чтобы не дублировать разбор общей
        части словаря при восстановлении объекта из файла.
        """
        return {
            "surname": data["surname"],
            "name": data["name"],
            "patronymic": data.get("patronymic", ""),
            "birth_year": data.get("birth_year"),
            "position": cls._check_position(data["position"]),
            "department": cls._check_department(data["department"]),
            "base_salary": data.get("base_salary", 0),
            "hire_date": data.get("hire_date"),
            "dismissal_date": data.get("dismissal_date"),
            "personnel_number": data.get("personnel_number"),
        }

    @classmethod
    def from_dict(cls, data):
        """Конструктор с параметрами: восстановление объекта из словаря."""
        return cls(**cls.base_kwargs(data))

    # ------------------------------------------------------------------
    # Деструктор
    # ------------------------------------------------------------------

    def __del__(self):
        """Деструктор: уменьшает счётчик существующих объектов.

        В языке со сборкой мусора момент вызова деструктора не определён,
        поэтому освобождение внешних ресурсов на него возлагать нельзя
        (см. кейс-задачу № 5). Здесь он выполняет только учётную функцию.
        """
        try:
            Worker._instances -= 1
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Свойства (инкапсуляция)
    # ------------------------------------------------------------------

    @property
    def personnel_number(self):
        """Табельный номер — неизменяемый идентификатор записи."""
        return self._personnel_number

    @property
    def position(self):
        """Занимаемая должность."""
        return self._position

    @position.setter
    def position(self, value):
        """Установить должность; строка приводится к элементу Position."""
        self._position = self._check_position(value)

    @property
    def department(self):
        """Подразделение института."""
        return self._department

    @department.setter
    def department(self, value):
        """Установить подразделение; строка приводится к элементу Department."""
        self._department = self._check_department(value)

    @property
    def base_salary(self):
        """Должностной оклад, руб."""
        return self._base_salary

    @base_salary.setter
    def base_salary(self, value):
        """Установить оклад с проверкой границ (МРОТ и верхний предел)."""
        self._base_salary = validate_salary(value)

    @property
    def hire_date(self):
        """Дата приёма на работу."""
        return self._hire_date

    @hire_date.setter
    def hire_date(self, value):
        """Установить дату приёма, не нарушая порядок дат приёма и увольнения."""
        new_date = validate_hire_date(value)
        if self._dismissal_date and new_date > self._dismissal_date:
            raise ValidationError("дата приёма", new_date, "дата приёма позже даты увольнения")
        self._hire_date = new_date

    @property
    def hire_year(self):
        """Год поступления на работу (поле, предусмотренное заданием)."""
        return self._hire_date.year

    @property
    def dismissal_date(self):
        """Дата увольнения либо None, если работник продолжает работать."""
        return self._dismissal_date

    @property
    def is_active(self):
        """Работает ли сотрудник в организации в настоящее время."""
        return self._dismissal_date is None

    # ------------------------------------------------------------------
    # Методы изменения полей
    # ------------------------------------------------------------------

    def update(self, **fields):
        """Изменить произвольный набор полей.

        Изменяются только те поля, которые переданы явно. Все изменения
        проходят через свойства, а значит — через проверку корректности.
        """
        allowed = {"surname", "name", "patronymic", "birth_year",
                   "position", "department", "base_salary", "hire_date"}
        unknown = set(fields) - allowed
        if unknown:
            raise ValidationError("поле", ", ".join(sorted(unknown)), "неизвестное поле")
        for key, value in fields.items():
            setattr(self, key, value)
        return self

    def promote(self, new_position, new_salary=None):
        """Перевести работника на другую должность."""
        self.position = new_position
        if new_salary is not None:
            self.base_salary = new_salary
        return self

    def raise_salary(self, percent):
        """Повысить оклад на заданный процент."""
        factor = Decimal("1") + Decimal(str(percent)) / Decimal("100")
        self.base_salary = money(self._base_salary * factor)
        return self

    def dismiss(self, when=None):
        """Уволить работника указанной датой (по умолчанию — текущей)."""
        self._dismissal_date = validate_dismissal_date(when or date.today(), self._hire_date)
        return self

    # ------------------------------------------------------------------
    # Методы согласно заданию
    # ------------------------------------------------------------------

    def experience_years(self, on_date=None):
        """Стаж работы в организации в полных годах.

        Отсчёт ведётся от даты приёма до указанной даты (по умолчанию
        текущей). Для уволенного работника стаж перестаёт расти в день
        увольнения, поэтому концом периода принимается более ранняя из
        двух дат: дата увольнения либо дата, на которую ведётся расчёт.
        """
        on_date = on_date or date.today()
        end = min(self._dismissal_date, on_date) if self._dismissal_date else on_date
        if end < self._hire_date:
            return 0
        years = end.year - self._hire_date.year
        if (end.month, end.day) < (self._hire_date.month, self._hire_date.day):
            years -= 1
        return max(years, 0)

    def has_experience_over(self, years, on_date=None, strict=True):
        """Превышает ли стаж работника заданное значение.

        :param strict: при True (по умолчанию) сравнение строгое — работник
                       со стажем, в точности равным заданному, в выборку
                       не попадает, что соответствует формулировке задания
                       «стаж... превышает значение».
        """
        actual = self.experience_years(on_date)
        return actual > years if strict else actual >= years

    # ------------------------------------------------------------------
    # Полиморфные методы
    # ------------------------------------------------------------------

    def role_title(self):
        """Наименование должности работника."""
        return str(self._position)

    def total_salary(self, on_date=None):
        """Начисленная заработная плата с учётом надбавок.

        В базовом классе надбавки не предусмотрены — метод возвращает оклад.
        Подклассы переопределяют его в соответствии со своей спецификой.
        """
        return money(self._base_salary)

    def salary_breakdown(self, on_date=None):
        """Расшифровка начислений: список пар (наименование, сумма)."""
        return [("Должностной оклад", money(self._base_salary))]

    # ------------------------------------------------------------------
    # Сериализация
    # ------------------------------------------------------------------

    def to_dict(self):
        """Представить объект в виде словаря (для сохранения в JSON)."""
        return {
            "type": type(self).__name__,
            "personnel_number": self._personnel_number,
            "surname": self.surname,
            "name": self.name,
            "patronymic": self.patronymic,
            "birth_year": self.birth_year,
            "position": self._position.value,
            "department": self._department.value,
            "base_salary": str(self._base_salary),
            "hire_date": self._hire_date.isoformat(),
            "dismissal_date": self._dismissal_date.isoformat() if self._dismissal_date else None,
        }

    # ------------------------------------------------------------------
    # Методы отображения
    # ------------------------------------------------------------------

    def display(self):
        """Вывести сведения о работнике на дисплей."""
        print(self.describe())

    def describe(self):
        """Подробное описание работника в виде многострочного текста."""
        lines = [
            "Табельный номер : %s" % self._personnel_number,
            "Работник        : %s (%s)" % (self.short_name, self.full_name),
            "Должность       : %s" % self.role_title(),
            "Подразделение   : %s" % self._department,
            "Принят          : %s (стаж %d л.)" % (
                self._hire_date.isoformat(), self.experience_years()),
        ]
        if not self.is_active:
            lines.append("Уволен          : %s" % self._dismissal_date.isoformat())
        lines.append("Начисления      :")
        for title, amount in self.salary_breakdown():
            lines.append("    %-32s %12s руб." % (title, amount))
        lines.append("    %-32s %12s руб." % ("ИТОГО", self.total_salary()))
        return "\n".join(lines)

    def __str__(self):
        """Строка табличного вида — используется при выводе списков."""
        return "%-20s %-28s %-12s %10s руб.  стаж %2d л." % (
            self.short_name, self.role_title(), self._personnel_number,
            self.total_salary(), self.experience_years(),
        )

    def __repr__(self):
        """Служебное представление для отладки и протоколов тестирования."""
        return "%s(%r, %r, %s, %s)" % (
            type(self).__name__, self.surname, self.name,
            self._position, self._personnel_number,
        )

    # ------------------------------------------------------------------
    # Сравнение и сортировка
    # ------------------------------------------------------------------

    def __eq__(self, other):
        """Работники равны, если совпадают их табельные номера.

        Правило сравнения переопределено относительно класса Person:
        для работника уникальным признаком служит табельный номер,
        а не сочетание имени и года рождения.
        """
        if not isinstance(other, Worker):
            return NotImplemented
        return self._personnel_number == other._personnel_number

    def __hash__(self):
        """Хеш согласован с __eq__ и вычисляется по табельному номеру."""
        return hash(self._personnel_number)

    def __lt__(self, other):
        """Упорядочение по алфавиту — используется функцией sorted()."""
        if not isinstance(other, Worker):
            return NotImplemented
        return self.full_name < other.full_name

    # ------------------------------------------------------------------
    # Служебные проверки
    # ------------------------------------------------------------------

    @staticmethod
    def _check_position(value):
        """Привести значение к элементу перечисления Position."""
        if isinstance(value, Position):
            return value
        try:
            return Position(str(value).strip())
        except ValueError:
            raise ValidationError(
                "должность", value,
                "должность отсутствует в номенклатуре должностей института"
            )

    @staticmethod
    def _check_department(value):
        """Привести значение к элементу перечисления Department."""
        if isinstance(value, Department):
            return value
        try:
            return Department(str(value).strip())
        except ValueError:
            raise ValidationError(
                "подразделение", value,
                "подразделение отсутствует в структуре института"
            )
