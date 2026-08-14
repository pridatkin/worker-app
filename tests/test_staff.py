# -*- coding: utf-8 -*-
"""Тесты класса-контейнера STAFF: выборки, аналитика, сохранение."""

import tempfile
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

import context  # noqa: F401  — настройка путей импорта

from gpi_staff import (
    Department,
    DuplicateWorkerError,
    Position,
    Researcher,
    Staff,
    Worker,
    WorkerNotFoundError,
)
from gpi_staff.demo_data import build_demo_staff

TODAY = date(2026, 8, 11)


def researcher(surname, hire_date, salary="80000"):
    return Researcher(
        surname=surname, name="Иван", patronymic="Иванович",
        position=Position.RESEARCHER, department=Department.THEORY,
        base_salary=Decimal(salary), hire_date=hire_date,
    )


class TestCollectionOperations(unittest.TestCase):
    """Добавление, удаление и поиск записей."""

    def setUp(self):
        self.staff = Staff(title="Тестовый штат")
        self.first = self.staff.add(researcher("Иванцов", "2010-01-01"))
        self.second = self.staff.add(researcher("Березина", "2022-01-01"))

    def test_length(self):
        self.assertEqual(len(self.staff), 2)

    def test_iteration(self):
        self.assertEqual(len(list(self.staff)), 2)

    def test_get_by_personnel_number(self):
        found = self.staff.get(self.first.personnel_number)
        self.assertIs(found, self.first)

    def test_missing_worker_raises(self):
        with self.assertRaises(WorkerNotFoundError):
            self.staff.get("T-99999")

    def test_duplicate_rejected(self):
        with self.assertRaises(DuplicateWorkerError):
            self.staff.add(self.first)

    def test_remove(self):
        self.staff.remove(self.second.personnel_number)
        self.assertEqual(len(self.staff), 1)
        self.assertNotIn(self.second, self.staff)

    def test_only_workers_accepted(self):
        with self.assertRaises(TypeError):
            self.staff.add("Иванцов А.И.")

    def test_search_by_name_fragment(self):
        self.assertEqual(len(self.staff.search("берез")), 1)

    def test_search_with_empty_query_returns_all(self):
        self.assertEqual(len(self.staff.search("  ")), 2)


class TestExperienceSelection(unittest.TestCase):
    """Основная выборка, предусмотренная заданием."""

    def setUp(self):
        self.staff = Staff()
        self.veteran = self.staff.add(researcher("Гладышев", "1990-01-01"))
        self.middle = self.staff.add(researcher("Верещагин", "2016-08-11"))
        self.novice = self.staff.add(researcher("Березина", "2024-01-01"))

    def test_selection_returns_matching_workers(self):
        found = self.staff.find_by_experience(20, on_date=TODAY)
        self.assertEqual([w.surname for w in found], ["Гладышев"])

    def test_empty_selection_returns_empty_list(self):
        """Если подходящих работников нет, возвращается пустой список."""
        found = self.staff.find_by_experience(90, on_date=TODAY)
        self.assertEqual(found, [])
        self.assertFalse(found)

    def test_boundary_value_excluded_when_strict(self):
        """Стаж ровно 10 лет не превышает порог 10 лет."""
        self.assertEqual(self.middle.experience_years(TODAY), 10)
        found = self.staff.find_by_experience(10, on_date=TODAY)
        self.assertNotIn(self.middle, found)

    def test_boundary_value_included_when_not_strict(self):
        found = self.staff.find_by_experience(10, strict=False, on_date=TODAY)
        self.assertIn(self.middle, found)

    def test_zero_threshold_selects_everyone_with_experience(self):
        found = self.staff.find_by_experience(0, on_date=TODAY)
        self.assertEqual(len(found), 3)

    def test_dismissed_worker_excluded_by_default(self):
        self.veteran.dismiss(date(2025, 1, 1))
        found = self.staff.find_by_experience(20, on_date=TODAY)
        self.assertNotIn(self.veteran, found)

    def test_dismissed_worker_included_when_requested(self):
        self.veteran.dismiss(date(2025, 1, 1))
        found = self.staff.find_by_experience(20, on_date=TODAY, only_active=False)
        self.assertIn(self.veteran, found)


class TestAnalytics(unittest.TestCase):
    """Аналитические показатели по штату."""

    def setUp(self):
        self.staff = build_demo_staff()

    def test_payroll_equals_sum_of_salaries(self):
        expected = sum(w.total_salary() for w in self.staff.active())
        self.assertEqual(self.staff.payroll_total(), expected)

    def test_payroll_excludes_dismissed(self):
        self.assertLess(self.staff.payroll_total(),
                        self.staff.payroll_total(only_active=False))

    def test_headcount_by_category_matches_active_count(self):
        self.assertEqual(sum(self.staff.headcount_by_category().values()),
                         len(self.staff.active()))

    def test_headcount_by_department_matches_active_count(self):
        self.assertEqual(sum(self.staff.headcount_by_department().values()),
                         len(self.staff.active()))

    def test_sorting_by_salary_is_descending(self):
        ordered = self.staff.sorted_by("salary", reverse=True)
        salaries = [w.total_salary() for w in ordered]
        self.assertEqual(salaries, sorted(salaries, reverse=True))

    def test_unknown_sort_key_rejected(self):
        with self.assertRaises(ValueError):
            self.staff.sorted_by("рост")

    def test_average_experience_of_empty_staff_is_zero(self):
        self.assertEqual(Staff().average_experience(), 0.0)

    def test_department_filter(self):
        found = self.staff.find_by_department(Department.ADMINISTRATION)
        self.assertTrue(all(w.department is Department.ADMINISTRATION for w in found))


class TestPersistence(unittest.TestCase):
    """Сохранение штата в файл и восстановление из файла."""

    def test_save_and_load_roundtrip(self):
        original = build_demo_staff()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "staff.json"
            original.save(path)
            self.assertTrue(path.exists())
            restored = Staff.load(path)

        self.assertEqual(len(restored), len(original))
        self.assertEqual(restored.payroll_total(), original.payroll_total())
        for source, target in zip(original.sorted_by("name"), restored.sorted_by("name")):
            self.assertEqual(type(source), type(target))
            self.assertEqual(source.short_name, target.short_name)
            self.assertEqual(source.total_salary(), target.total_salary())

    def test_dismissal_date_survives_roundtrip(self):
        original = build_demo_staff()
        dismissed = [w for w in original if not w.is_active]
        self.assertTrue(dismissed, "в демонстрационных данных должен быть уволенный работник")
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "staff.json"
            original.save(path)
            restored = Staff.load(path)
        self.assertEqual(len([w for w in restored if not w.is_active]), len(dismissed))


class TestDemoData(unittest.TestCase):
    """Демонстрационные данные корректны."""

    def setUp(self):
        self.staff = build_demo_staff()

    def test_demo_staff_is_not_empty(self):
        self.assertGreaterEqual(len(self.staff), 15)

    def test_all_records_are_workers(self):
        self.assertTrue(all(isinstance(w, Worker) for w in self.staff))

    def test_all_hire_dates_after_foundation(self):
        self.assertTrue(all(w.hire_year >= 1982 for w in self.staff))



if __name__ == "__main__":
    unittest.main(verbosity=2)
