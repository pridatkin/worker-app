# -*- coding: utf-8 -*-
"""Тесты версии 1 (минимальной).

Версия 1 сохранена в проекте как первая итерация решения; тесты
подтверждают, что она корректно выполняет требования кейс-задачи № 3.
"""

import unittest

import context  # noqa: F401  — настройка путей импорта

from worker import CURRENT_YEAR, Worker, select_by_experience


class TestMinimalWorker(unittest.TestCase):
    """Класс WORKER версии 1."""

    def test_default_constructor(self):
        worker = Worker()
        self.assertEqual(worker.salary, 0.0)
        self.assertEqual(worker.hire_year, CURRENT_YEAR)

    def test_constructor_with_parameters(self):
        worker = Worker("Иванцов А.П.", "с.н.с.", 85000, 2015)
        self.assertEqual(worker.surname, "Иванцов А.П.")
        self.assertEqual(worker.experience(2026), 11)

    def test_from_string_constructor(self):
        worker = Worker.from_string("Березина М.К.;м.н.с.;62000;2022")
        self.assertEqual(worker.surname, "Березина М.К.")
        self.assertEqual(worker.salary, 62000.0)

    def test_from_string_rejects_wrong_field_count(self):
        with self.assertRaises(ValueError):
            Worker.from_string("Березина М.К.;м.н.с.")

    def test_newcomer_constructor(self):
        worker = Worker.newcomer("Бокарев К.А.", "аспирант")
        self.assertEqual(worker.experience(CURRENT_YEAR), 0)

    def test_set_data_changes_only_given_fields(self):
        worker = Worker("Иванцов А.П.", "с.н.с.", 85000, 2015)
        worker.set_data(salary=95000)
        self.assertEqual(worker.salary, 95000.0)
        self.assertEqual(worker.position, "с.н.с.")


class TestMinimalSelection(unittest.TestCase):
    """Отбор работников по стажу в версии 1."""

    def setUp(self):
        self.workers = [
            Worker("Гладышев П.А.", "зав. отделом", 136000, 1990),
            Worker("Верещагин Н.И.", "в.н.с.", 104000, 2016),
            Worker("Березина М.К.", "м.н.с.", 62000, 2022),
        ]

    def test_selection(self):
        found = select_by_experience(self.workers, 20, year=2026)
        self.assertEqual([w.surname for w in found], ["Гладышев П.А."])

    def test_empty_selection(self):
        self.assertEqual(select_by_experience(self.workers, 90, year=2026), [])

    def test_boundary_value_excluded(self):
        """Стаж ровно 10 лет не превышает порог 10 лет."""
        found = select_by_experience(self.workers, 10, year=2026)
        self.assertNotIn(self.workers[1], found)

    def test_year_precision_limitation(self):
        """Версия 1 считает стаж по годам, а не по датам.

        Работник, принятый 31 декабря 2025 года, уже в январе 2026 года
        получает стаж один год. Это ограничение устранено в версии 2
        (см. кейс-задачу № 5).
        """
        worker = Worker("Пробный Т.Т.", "инженер", 60000, 2025)
        self.assertEqual(worker.experience(2026), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
