# -*- coding: utf-8 -*-
"""Тесты класса WORKER: конструкторы, инкапсуляция, расчёт стажа."""

import gc
import unittest
from datetime import date
from decimal import Decimal

import context  # noqa: F401  — настройка путей импорта

from gpi_staff import Department, Position, ValidationError, Worker


def make_worker(**overrides):
    """Вспомогательная функция: типовой работник для тестов."""
    fields = dict(
        surname="Иванцов", name="Артём", patronymic="Петрович",
        position=Position.SENIOR_RESEARCHER, department=Department.NCVO,
        base_salary=Decimal("85000"), hire_date="2016-06-15",
    )
    fields.update(overrides)
    return Worker(**fields)


class TestConstructors(unittest.TestCase):
    """Конструктор по умолчанию и конструкторы с параметрами."""

    def test_default_constructor_creates_vacancy(self):
        worker = Worker.default()
        self.assertEqual(worker.surname, "Вакансия")
        self.assertEqual(worker.base_salary, Decimal("0.00"))
        self.assertTrue(worker.is_active)

    def test_constructor_with_parameters(self):
        worker = make_worker()
        self.assertEqual(worker.short_name, "Иванцов А.П.")
        self.assertEqual(worker.position, Position.SENIOR_RESEARCHER)
        self.assertEqual(worker.hire_year, 2016)

    def test_from_string_constructor(self):
        worker = Worker.from_string(
            "Березина;Марина;Константиновна;научный сотрудник;"
            "Теоретический отдел;74000;2020-09-01"
        )
        self.assertEqual(worker.short_name, "Березина М.К.")
        self.assertEqual(worker.base_salary, Decimal("74000.00"))

    def test_from_string_rejects_wrong_field_count(self):
        with self.assertRaises(ValidationError):
            Worker.from_string("Березина;Марина;74000")

    def test_hire_constructor_uses_today(self):
        worker = Worker.hire("Ярцева", "Ольга", Position.ENGINEER,
                             Department.IT, Decimal("70000"))
        self.assertEqual(worker.hire_date, date.today())

    def test_personnel_numbers_are_unique(self):
        first, second = make_worker(), make_worker()
        self.assertNotEqual(first.personnel_number, second.personnel_number)

    def test_unknown_position_rejected(self):
        with self.assertRaises(ValidationError):
            make_worker(position="великий учёный")

    def test_unknown_department_rejected(self):
        with self.assertRaises(ValidationError):
            make_worker(department="Отдел телепортации")


class TestConstructorAndDestructorCounter(unittest.TestCase):
    """Счётчик объектов, изменяемый конструктором и деструктором."""

    def test_counter_changes(self):
        gc.collect()
        before = Worker._instances
        worker = make_worker()
        self.assertEqual(Worker._instances, before + 1)
        del worker
        gc.collect()
        self.assertEqual(Worker._instances, before)


class TestEncapsulation(unittest.TestCase):
    """Доступ к полям осуществляется только через свойства с проверкой."""

    def test_salary_setter_validates(self):
        worker = make_worker()
        with self.assertRaises(ValidationError):
            worker.base_salary = -5000
        self.assertEqual(worker.base_salary, Decimal("85000.00"))

    def test_hire_date_setter_validates(self):
        worker = make_worker()
        with self.assertRaises(ValidationError):
            worker.hire_date = "1975-01-01"

    def test_personnel_number_is_read_only(self):
        worker = make_worker()
        with self.assertRaises(AttributeError):
            worker.personnel_number = "T-00000"

    def test_short_name_follows_surname_change(self):
        worker = make_worker()
        worker.surname = "Соколовская"
        self.assertEqual(worker.short_name, "Соколовская А.П.")

    def test_update_rejects_unknown_field(self):
        worker = make_worker()
        with self.assertRaises(ValidationError):
            worker.update(зарплата=100000)

    def test_update_changes_several_fields(self):
        worker = make_worker()
        worker.update(position=Position.LEADING_RESEARCHER, base_salary=Decimal("99000"))
        self.assertEqual(worker.position, Position.LEADING_RESEARCHER)
        self.assertEqual(worker.base_salary, Decimal("99000.00"))


class TestExperience(unittest.TestCase):
    """Расчёт стажа работы в организации."""

    def test_full_years_before_anniversary(self):
        worker = make_worker(hire_date="2016-06-15")
        self.assertEqual(worker.experience_years(date(2026, 6, 14)), 9)

    def test_full_years_on_anniversary(self):
        worker = make_worker(hire_date="2016-06-15")
        self.assertEqual(worker.experience_years(date(2026, 6, 15)), 10)

    def test_experience_in_hire_year_is_zero(self):
        worker = make_worker(hire_date="2026-01-10")
        self.assertEqual(worker.experience_years(date(2026, 8, 1)), 0)

    def test_experience_stops_at_dismissal(self):
        worker = make_worker(hire_date="2010-03-01", dismissal_date="2020-03-01")
        self.assertEqual(worker.experience_years(date(2026, 8, 1)), 10)
        self.assertFalse(worker.is_active)

    def test_strict_comparison_excludes_equal_experience(self):
        """Работник со стажем, равным порогу, в выборку не попадает."""
        worker = make_worker(hire_date="2016-06-15")
        on_date = date(2026, 6, 15)
        self.assertFalse(worker.has_experience_over(10, on_date=on_date))
        self.assertTrue(worker.has_experience_over(9, on_date=on_date))

    def test_non_strict_comparison_includes_equal_experience(self):
        worker = make_worker(hire_date="2016-06-15")
        on_date = date(2026, 6, 15)
        self.assertTrue(worker.has_experience_over(10, on_date=on_date, strict=False))


class TestOperations(unittest.TestCase):
    """Методы изменения состояния работника."""

    def test_promote(self):
        worker = make_worker()
        worker.promote(Position.LEADING_RESEARCHER, Decimal("110000"))
        self.assertEqual(worker.position, Position.LEADING_RESEARCHER)
        self.assertEqual(worker.base_salary, Decimal("110000.00"))

    def test_raise_salary_by_percent(self):
        worker = make_worker(base_salary=Decimal("100000"))
        worker.raise_salary(10)
        self.assertEqual(worker.base_salary, Decimal("110000.00"))

    def test_dismiss(self):
        worker = make_worker()
        worker.dismiss(date(2025, 12, 31))
        self.assertFalse(worker.is_active)
        self.assertEqual(worker.dismissal_date, date(2025, 12, 31))

    def test_dismissal_before_hire_rejected(self):
        worker = make_worker(hire_date="2016-06-15")
        with self.assertRaises(ValidationError):
            worker.dismiss(date(2010, 1, 1))


class TestComparison(unittest.TestCase):
    """Сравнение и сортировка объектов."""

    def test_equality_by_personnel_number(self):
        worker = make_worker()
        self.assertEqual(worker, worker)
        self.assertNotEqual(worker, make_worker())

    def test_sorting_is_alphabetical(self):
        first = make_worker(surname="Ярцева", name="Ольга", patronymic="Романовна")
        second = make_worker(surname="Березина", name="Марина", patronymic="Константиновна")
        self.assertEqual([w.surname for w in sorted([first, second])],
                         ["Березина", "Ярцева"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
