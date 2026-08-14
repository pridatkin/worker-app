# -*- coding: utf-8 -*-
"""Исключения предметной области.

Собственная иерархия исключений позволяет отделить ошибки бизнес-логики
от системных ошибок Python и обрабатывать их на уровне интерфейса
(консольного или веб-), не раскрывая деталей реализации.
"""

from datetime import date
from decimal import Decimal


class StaffError(Exception):
    """Базовое исключение подсистемы учёта кадров."""


def format_value(value):
    """Представить значение в виде, пригодном для показа пользователю.

    Внутреннее представление Python (Decimal('500'), datetime.date(2030, 1, 1))
    в сообщениях об ошибках не показывается: сообщение адресовано
    пользователю, а не разработчику.
    """
    if value is None:
        return "не задано"
    if isinstance(value, date):
        return value.strftime("%d.%m.%Y")
    if isinstance(value, Decimal):
        return format(value.normalize(), "f")
    text = str(value).strip()
    return text if text else "пустое значение"


class ValidationError(StaffError):
    """Значение поля не удовлетворяет ограничениям предметной области."""

    def __init__(self, field, value, reason):
        self.field = field
        self.value = value
        self.reason = reason
        super().__init__(
            "Поле «%s»: недопустимое значение «%s» — %s"
            % (field, format_value(value), reason)
        )


class WorkerNotFoundError(StaffError):
    """Работник с указанным идентификатором отсутствует в списке."""

    def __init__(self, key):
        self.key = key
        super().__init__("Работник «%s» не найден" % key)


class DuplicateWorkerError(StaffError):
    """Работник с таким табельным номером уже есть в списке."""

    def __init__(self, key):
        self.key = key
        super().__init__("Работник с табельным номером «%s» уже зарегистрирован" % key)
