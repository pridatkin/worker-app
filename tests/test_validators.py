# -*- coding: utf-8 -*-
"""Тесты модуля проверки корректности данных."""

import unittest
from datetime import date
from decimal import Decimal

import context  # noqa: F401  — настройка путей импорта

from gpi_staff.exceptions import ValidationError
from gpi_staff.validators import (
    FOUNDATION_YEAR,
    MIN_SALARY,
    validate_birth_year,
    validate_dismissal_date,
    validate_hire_date,
    validate_name_part,
    validate_non_negative_int,
    validate_optional_patronymic,
    validate_salary,
)


class TestNameValidation(unittest.TestCase):
    """Проверка фамилии, имени и отчества."""

    def test_correct_name_accepted(self):
        self.assertEqual(validate_name_part("Иванцов", "фамилия"), "Иванцов")

    def test_double_surname_accepted(self):
        self.assertEqual(validate_name_part("Римская-Корсакова", "фамилия"),
                         "Римская-Корсакова")

    def test_surrounding_spaces_are_trimmed(self):
        self.assertEqual(validate_name_part("  Иванцов  ", "фамилия"), "Иванцов")

    def test_lowercase_rejected(self):
        with self.assertRaises(ValidationError):
            validate_name_part("иванцов", "фамилия")

    def test_empty_rejected(self):
        with self.assertRaises(ValidationError):
            validate_name_part("   ", "фамилия")

    def test_digits_rejected(self):
        with self.assertRaises(ValidationError):
            validate_name_part("Иванцов2", "фамилия")

    def test_patronymic_may_be_absent(self):
        self.assertEqual(validate_optional_patronymic(""), "")
        self.assertEqual(validate_optional_patronymic(None), "")


class TestSalaryValidation(unittest.TestCase):
    """Проверка размера оклада."""

    def test_returns_decimal(self):
        result = validate_salary("85000")
        self.assertIsInstance(result, Decimal)
        self.assertEqual(result, Decimal("85000.00"))

    def test_comma_separator_accepted(self):
        self.assertEqual(validate_salary("85000,50"), Decimal("85000.50"))

    def test_zero_accepted_for_vacancy(self):
        self.assertEqual(validate_salary(0), Decimal("0.00"))

    def test_negative_rejected(self):
        with self.assertRaises(ValidationError):
            validate_salary(-1000)

    def test_below_minimum_wage_rejected(self):
        with self.assertRaises(ValidationError):
            validate_salary(MIN_SALARY - Decimal("1"))

    def test_absurdly_large_rejected(self):
        with self.assertRaises(ValidationError):
            validate_salary(Decimal("99000000"))

    def test_text_rejected(self):
        with self.assertRaises(ValidationError):
            validate_salary("сто тысяч")


class TestDateValidation(unittest.TestCase):
    """Проверка дат приёма и увольнения."""

    def test_iso_string_accepted(self):
        self.assertEqual(validate_hire_date("2015-06-01"), date(2015, 6, 1))

    def test_before_foundation_rejected(self):
        with self.assertRaises(ValidationError):
            validate_hire_date("%d-12-31" % (FOUNDATION_YEAR - 1))

    def test_future_date_rejected(self):
        with self.assertRaises(ValidationError):
            validate_hire_date("2090-01-01")

    def test_malformed_date_rejected(self):
        with self.assertRaises(ValidationError):
            validate_hire_date("01.06.2015")

    def test_dismissal_before_hire_rejected(self):
        with self.assertRaises(ValidationError):
            validate_dismissal_date("2010-01-01", date(2015, 6, 1))

    def test_dismissal_may_be_absent(self):
        self.assertIsNone(validate_dismissal_date(None, date(2015, 6, 1)))


class TestOtherValidation(unittest.TestCase):
    """Проверка прочих числовых полей."""

    def test_birth_year_of_minor_rejected(self):
        with self.assertRaises(ValidationError):
            validate_birth_year(date.today().year - 10)

    def test_negative_count_rejected(self):
        with self.assertRaises(ValidationError):
            validate_non_negative_int(-1, "публикации")

    def test_maximum_enforced(self):
        with self.assertRaises(ValidationError):
            validate_non_negative_int(5, "категория", maximum=3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
