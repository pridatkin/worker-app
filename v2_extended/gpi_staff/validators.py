# -*- coding: utf-8 -*-
"""Проверка корректности данных предметной области.

Вынесение проверок в отдельный модуль позволяет использовать одни и те же
правила и в консольном интерфейсе, и в веб-интерфейсе, и в модулях импорта
данных, исключая расхождение правил между слоями приложения.
"""

import re
from datetime import date
from decimal import Decimal, InvalidOperation

from .exceptions import ValidationError

#: год основания ИОФ РАН — более ранняя дата приёма на работу невозможна
FOUNDATION_YEAR = 1982
FOUNDATION_DATE = date(FOUNDATION_YEAR, 1, 1)

#: минимальный размер оплаты труда, руб. (модельное значение)
MIN_SALARY = Decimal("22440")

#: верхняя граница оклада, руб. — защита от опечаток при вводе
MAX_SALARY = Decimal("1000000")

_NAME_RE = re.compile(r"^[А-ЯЁ][а-яё]+(?:[- ][А-ЯЁ]?[а-яё]+)*$")


def validate_name_part(value, field):
    """Проверить фамилию, имя или отчество.

    Допускаются кириллические слова с заглавной буквы, в том числе
    двойные через дефис (Римская-Корсакова) и с приставкой (Ван Дер Берг).
    """
    if value is None:
        raise ValidationError(field, value, "значение не задано")
    value = str(value).strip()
    if not value:
        raise ValidationError(field, value, "пустая строка")
    if len(value) > 60:
        raise ValidationError(field, value, "длина превышает 60 символов")
    if not _NAME_RE.match(value):
        raise ValidationError(
            field, value,
            "допускаются только кириллические буквы, первая — заглавная"
        )
    return value


def validate_optional_patronymic(value):
    """Отчество не является обязательным (его может не быть у иностранцев)."""
    if value is None or str(value).strip() == "":
        return ""
    return validate_name_part(value, "отчество")


def validate_birth_year(value, today=None):
    """Проверить год рождения: работник должен быть совершеннолетним."""
    today = today or date.today()
    try:
        year = int(value)
    except (TypeError, ValueError):
        raise ValidationError("год рождения", value, "не является целым числом")
    if year < 1930:
        raise ValidationError("год рождения", year, "значение слишком мало")
    if today.year - year < 18:
        raise ValidationError("год рождения", year, "работник несовершеннолетний")
    return year


def validate_salary(value):
    """Проверить размер оклада и привести его к денежному типу Decimal."""
    try:
        amount = Decimal(str(value).replace(",", ".").replace(" ", ""))
    except (InvalidOperation, TypeError, ValueError):
        raise ValidationError("оклад", value, "не является числом")
    if amount < 0:
        raise ValidationError("оклад", amount, "оклад не может быть отрицательным")
    if 0 < amount < MIN_SALARY:
        raise ValidationError(
            "оклад", amount,
            "оклад ниже МРОТ (%s руб.)" % MIN_SALARY
        )
    if amount > MAX_SALARY:
        raise ValidationError(
            "оклад", amount,
            "оклад превышает допустимый максимум (%s руб.)" % MAX_SALARY
        )
    return amount.quantize(Decimal("0.01"))


def validate_hire_date(value, today=None):
    """Проверить дату приёма на работу.

    Принимается объект date либо строка в формате ГГГГ-ММ-ДД.
    Дата не может быть раньше года основания института и позже текущей даты.
    """
    today = today or date.today()
    hire = _to_date(value, "дата приёма")
    if hire < FOUNDATION_DATE:
        raise ValidationError(
            "дата приёма", hire,
            "институт основан в %d году" % FOUNDATION_YEAR
        )
    if hire > today:
        raise ValidationError("дата приёма", hire, "дата в будущем")
    return hire


def validate_dismissal_date(value, hire_date, today=None):
    """Проверить дату увольнения (может отсутствовать у работающих)."""
    if value is None or value == "":
        return None
    today = today or date.today()
    dismissal = _to_date(value, "дата увольнения")
    if dismissal < hire_date:
        raise ValidationError(
            "дата увольнения", dismissal,
            "дата увольнения раньше даты приёма (%s)" % hire_date.isoformat()
        )
    if dismissal > today:
        raise ValidationError("дата увольнения", dismissal, "дата в будущем")
    return dismissal


def validate_non_negative_int(value, field, maximum=None):
    """Проверить целое неотрицательное значение (публикации, индекс Хирша и т.п.)."""
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise ValidationError(field, value, "не является целым числом")
    if number < 0:
        raise ValidationError(field, number, "значение не может быть отрицательным")
    if maximum is not None and number > maximum:
        raise ValidationError(field, number, "значение превышает допустимое (%d)" % maximum)
    return number


def _to_date(value, field):
    """Привести значение к типу date."""
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value).strip())
    except (TypeError, ValueError):
        raise ValidationError(field, value, "ожидается дата в формате ГГГГ-ММ-ДД")
