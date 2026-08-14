# -*- coding: utf-8 -*-
"""Модуль roles.py — специализации класса WORKER.

Модуль реализует полиморфизм: подклассы переопределяют методы
total_salary() и salary_breakdown(), поэтому один и тот же вызов
w.total_salary() в цикле по разнородному списку работников выполняется
по правилам, соответствующим категории конкретного работника.

Категории персонала соответствуют структуре ИОФ РАН, описанной
в кейс-задаче № 2: научные сотрудники, инженерно-технический персонал,
административно-управленческий персонал и аспиранты.

Все значения надбавок являются модельными и приведены в учебных целях.
"""

from decimal import Decimal

from .exceptions import ValidationError
from .nomenclature import (
    POSTGRADUATE_ALLOWANCE,
    PUBLICATION_BONUS,
    SENIORITY_MAX_RATE,
    SENIORITY_STEP_RATE,
    SHARED_FACILITY_BONUS,
    Degree,
)
from .validators import validate_non_negative_int
from .worker import Worker, money


class Researcher(Worker):
    """Научный сотрудник.

    Дополнительные атрибуты: учёная степень, число публикаций
    в рецензируемых журналах за год, индекс Хирша.
    """

    CATEGORY_TITLE = "Научные сотрудники"

    def __init__(self, *args, degree=Degree.NONE, publications=0, hirsch_index=0, **kwargs):
        """Создать научного сотрудника.

        Позиционные и прочие именованные аргументы передаются базовому
        классу Worker; здесь добавляются наукометрические атрибуты.
        """
        super().__init__(*args, **kwargs)
        self._degree = self._check_degree(degree)
        self._publications = validate_non_negative_int(publications, "публикации", maximum=200)
        self._hirsch_index = validate_non_negative_int(hirsch_index, "индекс Хирша", maximum=200)

    @property
    def degree(self):
        """Учёная степень."""
        return self._degree

    @degree.setter
    def degree(self, value):
        """Установить учёную степень с проверкой допустимости значения."""
        self._degree = self._check_degree(value)

    @property
    def publications(self):
        """Число публикаций в рецензируемых журналах за год."""
        return self._publications

    @publications.setter
    def publications(self, value):
        """Установить число публикаций с проверкой диапазона."""
        self._publications = validate_non_negative_int(value, "публикации", maximum=200)

    @property
    def hirsch_index(self):
        """Индекс Хирша."""
        return self._hirsch_index

    @hirsch_index.setter
    def hirsch_index(self, value):
        """Установить индекс Хирша с проверкой диапазона."""
        self._hirsch_index = validate_non_negative_int(value, "индекс Хирша", maximum=200)

    def defend_thesis(self, degree):
        """Присвоить учёную степень (защита диссертации)."""
        self.degree = degree
        return self

    def add_publication(self, count=1):
        """Учесть новые публикации."""
        self.publications = self._publications + count
        return self

    # --- переопределение полиморфных методов ---

    def role_title(self):
        """Должность с указанием учёной степени.

        Переопределяет метод базового класса: для научного сотрудника
        степень является частью служебного наименования.
        """
        if self._degree is Degree.NONE:
            return str(self.position)
        return "%s, %s" % (self.position, self._degree)

    def salary_breakdown(self, on_date=None):
        """Расшифровка начислений научного сотрудника.

        К окладу добавляются надбавка за учёную степень и выплата
        за публикационную активность. Возвращает список пар
        «наименование начисления — сумма».
        """
        rows = [("Должностной оклад", money(self.base_salary))]
        if self._degree.bonus_rate:
            rows.append((
                "Надбавка за степень (%s, %d%%)" % (
                    self._degree, int(self._degree.bonus_rate * 100)),
                money(self.base_salary * self._degree.bonus_rate),
            ))
        if self._publications:
            rows.append((
                "Публикационная активность (%d публ.)" % self._publications,
                money(PUBLICATION_BONUS * self._publications),
            ))
        return rows

    def total_salary(self, on_date=None):
        """Итоговое начисление — сумма строк расшифровки salary_breakdown()."""
        return money(sum(amount for _, amount in self.salary_breakdown(on_date)))

    def to_dict(self):
        """Представить научного сотрудника словарём для сохранения в файл."""
        data = super().to_dict()
        data.update({
            "degree": self._degree.name,
            "publications": self._publications,
            "hirsch_index": self._hirsch_index,
        })
        return data

    @classmethod
    def from_dict(cls, data):
        """Восстановить научного сотрудника из словаря."""
        return cls(
            degree=data.get("degree", "NONE"),
            publications=data.get("publications", 0),
            hirsch_index=data.get("hirsch_index", 0),
            **cls.base_kwargs(data)
        )

    @staticmethod
    def _check_degree(value):
        """Привести значение к элементу перечисления Degree."""
        if isinstance(value, Degree):
            return value
        text = str(value).strip()
        for item in Degree:
            if text in (item.name, item.title):
                return item
        raise ValidationError("учёная степень", value, "неизвестная учёная степень")


class Engineer(Worker):
    """Инженерно-технический работник.

    Дополнительные атрибуты: квалификационная категория и допуск к работе
    на оборудовании Центра коллективного пользования.
    """

    CATEGORY_TITLE = "Инженерно-технический персонал"

    MAX_GRADE = 3

    def __init__(self, *args, grade=1, shared_facility_access=False,
                 equipment="", **kwargs):
        """Создать инженерно-технического работника.

        Помимо аргументов базового класса принимает квалификационную
        категорию, признак допуска к оборудованию ЦКП и наименование
        закреплённого оборудования.
        """
        super().__init__(*args, **kwargs)
        self._grade = self._check_grade(grade)
        self._shared_facility_access = bool(shared_facility_access)
        self._equipment = str(equipment or "")

    @property
    def grade(self):
        """Квалификационная категория (1 — низшая, 3 — высшая)."""
        return self._grade

    @grade.setter
    def grade(self, value):
        """Установить квалификационную категорию с проверкой диапазона."""
        self._grade = self._check_grade(value)

    @property
    def shared_facility_access(self):
        """Наличие допуска к оборудованию ЦКП."""
        return self._shared_facility_access

    @shared_facility_access.setter
    def shared_facility_access(self, value):
        """Установить или снять допуск к оборудованию ЦКП."""
        self._shared_facility_access = bool(value)

    @property
    def equipment(self):
        """Закреплённое оборудование."""
        return self._equipment

    @equipment.setter
    def equipment(self, value):
        """Установить наименование закреплённого оборудования."""
        self._equipment = str(value or "")

    # --- переопределение полиморфных методов ---

    def role_title(self):
        """Должность с указанием квалификационной категории."""
        return "%s %d кат." % (self.position, self._grade)

    def salary_breakdown(self, on_date=None):
        """Расшифровка начислений инженерно-технического работника.

        К окладу добавляются надбавка за квалификационную категорию
        (5 % за категорию) и, при наличии допуска, доплата за работу
        на оборудовании ЦКП.
        """
        rows = [("Должностной оклад", money(self.base_salary))]
        rate = Decimal("0.05") * self._grade
        rows.append((
            "Надбавка за категорию (%d кат., %d%%)" % (self._grade, int(rate * 100)),
            money(self.base_salary * rate),
        ))
        if self._shared_facility_access:
            rows.append(("Допуск к оборудованию ЦКП", money(SHARED_FACILITY_BONUS)))
        return rows

    def total_salary(self, on_date=None):
        """Итоговое начисление — сумма строк расшифровки salary_breakdown()."""
        return money(sum(amount for _, amount in self.salary_breakdown(on_date)))

    def to_dict(self):
        """Представить инженера словарём для сохранения в файл."""
        data = super().to_dict()
        data.update({
            "grade": self._grade,
            "shared_facility_access": self._shared_facility_access,
            "equipment": self._equipment,
        })
        return data

    @classmethod
    def from_dict(cls, data):
        """Восстановить инженера из словаря."""
        return cls(
            grade=data.get("grade", 1),
            shared_facility_access=data.get("shared_facility_access", False),
            equipment=data.get("equipment", ""),
            **cls.base_kwargs(data)
        )

    @classmethod
    def _check_grade(cls, value):
        """Проверить квалификационную категорию (от 0 до MAX_GRADE)."""
        return validate_non_negative_int(value, "квалификационная категория",
                                         maximum=cls.MAX_GRADE)


class AdminStaff(Worker):
    """Административно-управленческий и вспомогательный персонал.

    Надбавка начисляется за выслугу лет: 3 % за каждые полные пять лет
    работы в организации, но не более 30 %.
    """

    CATEGORY_TITLE = "Административный персонал"

    def __init__(self, *args, unit="", **kwargs):
        """Создать работника административного персонала.

        Дополнительно к аргументам базового класса принимает
        наименование службы (канцелярия, бухгалтерия и т. п.).
        """
        super().__init__(*args, **kwargs)
        self._unit = str(unit or "")

    @property
    def unit(self):
        """Наименование службы (канцелярия, бухгалтерия и т. п.)."""
        return self._unit

    @unit.setter
    def unit(self, value):
        """Установить наименование службы."""
        self._unit = str(value or "")

    def seniority_rate(self, on_date=None):
        """Действующая ставка надбавки за выслугу лет."""
        steps = self.experience_years(on_date) // 5
        return min(SENIORITY_STEP_RATE * steps, SENIORITY_MAX_RATE)

    # --- переопределение полиморфных методов ---

    def salary_breakdown(self, on_date=None):
        """Расшифровка начислений административного работника.

        К окладу добавляется надбавка за выслугу лет, размер которой
        зависит от стажа работы в организации на указанную дату.
        """
        rows = [("Должностной оклад", money(self.base_salary))]
        rate = self.seniority_rate(on_date)
        if rate:
            rows.append((
                "Надбавка за выслугу лет (%d%%)" % int(rate * 100),
                money(self.base_salary * rate),
            ))
        return rows

    def total_salary(self, on_date=None):
        """Итоговое начисление — сумма строк расшифровки salary_breakdown()."""
        return money(sum(amount for _, amount in self.salary_breakdown(on_date)))

    def to_dict(self):
        """Представить административного работника словарём."""
        data = super().to_dict()
        data["unit"] = self._unit
        return data

    @classmethod
    def from_dict(cls, data):
        """Восстановить административного работника из словаря."""
        return cls(unit=data.get("unit", ""), **cls.base_kwargs(data))


class Postgraduate(Worker):
    """Аспирант.

    Помимо оклада получает стипендиальную составляющую; сведения о научном
    руководителе и годе обучения хранятся в дополнительных атрибутах.
    """

    CATEGORY_TITLE = "Аспиранты"

    MAX_YEAR = 4

    def __init__(self, *args, supervisor="", study_year=1, **kwargs):
        """Создать аспиранта.

        Дополнительно к аргументам базового класса принимает сведения
        о научном руководителе и годе обучения в аспирантуре.
        """
        super().__init__(*args, **kwargs)
        self._supervisor = str(supervisor or "")
        self._study_year = validate_non_negative_int(study_year, "год обучения",
                                                     maximum=self.MAX_YEAR)

    @property
    def supervisor(self):
        """Научный руководитель."""
        return self._supervisor

    @supervisor.setter
    def supervisor(self, value):
        """Установить научного руководителя."""
        self._supervisor = str(value or "")

    @property
    def study_year(self):
        """Год обучения в аспирантуре."""
        return self._study_year

    @study_year.setter
    def study_year(self, value):
        """Установить год обучения с проверкой диапазона."""
        self._study_year = validate_non_negative_int(value, "год обучения",
                                                     maximum=self.MAX_YEAR)

    # --- переопределение полиморфных методов ---

    def role_title(self):
        """Должность с указанием года обучения и научного руководителя."""
        if self._supervisor:
            return "%s %d г. об. (науч. рук. %s)" % (
                self.position, self._study_year, self._supervisor)
        return "%s %d г. об." % (self.position, self._study_year)

    def salary_breakdown(self, on_date=None):
        """Расшифровка начислений аспиранта: оклад и стипендия.

        Надбавки за стаж и учёную степень к аспирантам не применяются,
        поэтому расшифровка не зависит от даты расчёта.
        """
        return [
            ("Должностной оклад", money(self.base_salary)),
            ("Стипендиальная составляющая", money(POSTGRADUATE_ALLOWANCE)),
        ]

    def total_salary(self, on_date=None):
        """Итоговое начисление — сумма строк расшифровки salary_breakdown()."""
        return money(sum(amount for _, amount in self.salary_breakdown(on_date)))

    def to_dict(self):
        """Представить аспиранта словарём для сохранения в файл."""
        data = super().to_dict()
        data.update({"supervisor": self._supervisor, "study_year": self._study_year})
        return data

    @classmethod
    def from_dict(cls, data):
        """Восстановить аспиранта из словаря."""
        return cls(
            supervisor=data.get("supervisor", ""),
            study_year=data.get("study_year", 1),
            **cls.base_kwargs(data)
        )


#: реестр типов работников для восстановления объектов из файла
WORKER_TYPES = {
    "Worker": Worker,
    "Researcher": Researcher,
    "Engineer": Engineer,
    "AdminStaff": AdminStaff,
    "Postgraduate": Postgraduate,
}


def create_worker(data):
    """Фабричная функция: создать объект нужного класса по словарю.

    Тип объекта определяется значением ключа «type». Такой подход позволяет
    сохранять и восстанавливать разнородный список работников без потери
    информации о категории персонала.
    """
    type_name = data.get("type", "Worker")
    worker_class = WORKER_TYPES.get(type_name)
    if worker_class is None:
        raise ValidationError("type", type_name, "неизвестная категория персонала")
    return worker_class.from_dict(data)
