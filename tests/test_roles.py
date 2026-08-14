# -*- coding: utf-8 -*-
"""Тесты полиморфизма: специализации класса WORKER."""

import unittest
from datetime import date
from decimal import Decimal

import context  # noqa: F401  — настройка путей импорта

from gpi_staff import (
    AdminStaff,
    Degree,
    Department,
    Engineer,
    Position,
    Postgraduate,
    Researcher,
    ValidationError,
    Worker,
    create_worker,
)


class TestResearcher(unittest.TestCase):
    """Научный сотрудник: надбавки за степень и публикации."""

    def setUp(self):
        self.worker = Researcher(
            surname="Верещагин", name="Николай", patronymic="Игоревич",
            position=Position.LEADING_RESEARCHER, department=Department.LASER_MATERIALS,
            base_salary=Decimal("100000"), hire_date="2010-01-01",
            degree=Degree.CANDIDATE, publications=4, hirsch_index=15,
        )

    def test_total_salary_includes_allowances(self):
        # 100000 + 25 % за степень + 4 x 1500 за публикации
        self.assertEqual(self.worker.total_salary(), Decimal("131000.00"))

    def test_breakdown_sums_to_total(self):
        total = sum(amount for _, amount in self.worker.salary_breakdown())
        self.assertEqual(total, self.worker.total_salary())

    def test_role_title_mentions_degree(self):
        self.assertIn("кандидат наук", self.worker.role_title())

    def test_defending_thesis_raises_salary(self):
        before = self.worker.total_salary()
        self.worker.defend_thesis(Degree.DOCTOR)
        self.assertGreater(self.worker.total_salary(), before)

    def test_publication_count_validated(self):
        with self.assertRaises(ValidationError):
            self.worker.publications = -3

    def test_unknown_degree_rejected(self):
        with self.assertRaises(ValidationError):
            self.worker.degree = "почётный физик"


class TestEngineer(unittest.TestCase):
    """Инженер: надбавки за категорию и допуск к оборудованию ЦКП."""

    def setUp(self):
        self.worker = Engineer(
            surname="Кузьмичёв", name="Денис", patronymic="Станиславович",
            position=Position.ELECTRONICS_ENGINEER, department=Department.INSTRUMENTATION,
            base_salary=Decimal("80000"), hire_date="2015-06-01",
            grade=3, shared_facility_access=True,
        )

    def test_total_salary(self):
        # 80000 + 15 % за 3-ю категорию + 8000 за допуск к ЦКП
        self.assertEqual(self.worker.total_salary(), Decimal("100000.00"))

    def test_access_affects_salary(self):
        self.worker.shared_facility_access = False
        self.assertEqual(self.worker.total_salary(), Decimal("92000.00"))

    def test_grade_upper_bound(self):
        with self.assertRaises(ValidationError):
            self.worker.grade = 7


class TestAdminStaff(unittest.TestCase):
    """Административный персонал: надбавка за выслугу лет."""

    def setUp(self):
        self.worker = AdminStaff(
            surname="Ремизова", name="Людмила", patronymic="Андреевна",
            position=Position.ACCOUNTANT, department=Department.ADMINISTRATION,
            base_salary=Decimal("100000"), hire_date="2000-01-01",
        )

    def test_seniority_allowance(self):
        # 26 полных лет — пять шагов по 3 %, итого 15 %
        on_date = date(2026, 1, 1)
        self.assertEqual(self.worker.seniority_rate(on_date), Decimal("0.15"))

    def test_allowance_grows_with_seniority(self):
        """С момента основания института (1982 г.) надбавка достигает 24 %."""
        self.worker.hire_date = "1982-01-01"
        self.assertEqual(self.worker.seniority_rate(date(2026, 1, 1)), Decimal("0.24"))

    def test_allowance_is_capped(self):
        """Надбавка не превышает 30 % даже при очень большом стаже.

        Предельное значение достигается при стаже 50 лет, то есть за
        пределами текущего срока существования института; расчёт проверяется
        на перспективную дату.
        """
        self.worker.hire_date = "1982-01-01"
        self.assertEqual(self.worker.seniority_rate(date(2045, 1, 1)), Decimal("0.30"))

    def test_total_salary_uses_seniority_rate(self):
        on_date = date(2026, 1, 1)
        expected = Decimal("100000") * (Decimal("1") + self.worker.seniority_rate(on_date))
        self.assertEqual(self.worker.total_salary(on_date), expected.quantize(Decimal("0.01")))


class TestPostgraduate(unittest.TestCase):
    """Аспирант: стипендиальная составляющая."""

    def test_total_salary(self):
        worker = Postgraduate(
            surname="Бокарев", name="Кирилл", patronymic="Алексеевич",
            position=Position.POSTGRADUATE, department=Department.LASER_PHYSICS,
            base_salary=Decimal("34000"), hire_date="2024-09-01",
            supervisor="Иванцов А.П.", study_year=2,
        )
        self.assertEqual(worker.total_salary(), Decimal("43000.00"))
        self.assertIn("науч. рук.", worker.role_title())


class TestPolymorphism(unittest.TestCase):
    """Один вызов — разное поведение в зависимости от класса объекта."""

    def setUp(self):
        self.workers = [
            Worker(surname="Базовый", name="Работник", position=Position.ENGINEER,
                   department=Department.IT, base_salary=Decimal("50000"),
                   hire_date="2020-01-01"),
            Researcher(surname="Панкратова", name="Елена", position=Position.SENIOR_RESEARCHER,
                       department=Department.OPTICAL_SPECTROSCOPY,
                       base_salary=Decimal("50000"), hire_date="2020-01-01",
                       degree=Degree.CANDIDATE, publications=0),
            Engineer(surname="Одинцов", name="Валерий", position=Position.ENGINEER,
                     department=Department.TARUSA, base_salary=Decimal("50000"),
                     hire_date="2020-01-01", grade=2),
            Postgraduate(surname="Тихомиров", name="Егор", position=Position.POSTGRADUATE,
                         department=Department.WAVE_RESEARCH, base_salary=Decimal("50000"),
                         hire_date="2020-01-01", study_year=1),
        ]

    def test_same_call_gives_different_results(self):
        """При одинаковом окладе начисления различаются по категориям персонала."""
        totals = [w.total_salary() for w in self.workers]
        self.assertEqual(totals, [
            Decimal("50000.00"),   # базовый класс — только оклад
            Decimal("62500.00"),   # + 25 % за степень
            Decimal("55000.00"),   # + 10 % за 2-ю категорию
            Decimal("59000.00"),   # + стипендиальная составляющая
        ])
        self.assertEqual(len(set(totals)), 4)

    def test_all_are_workers(self):
        for worker in self.workers:
            self.assertIsInstance(worker, Worker)


class TestSerialization(unittest.TestCase):
    """Сохранение и восстановление объектов разных классов."""

    def test_roundtrip_preserves_class_and_values(self):
        original = Researcher(
            surname="Соколовская", name="Татьяна", patronymic="Владимировна",
            position=Position.LAB_HEAD, department=Department.BIOPHOTONICS,
            base_salary=Decimal("128000"), hire_date="1999-03-15",
            degree=Degree.DOCTOR, publications=8, hirsch_index=27,
        )
        restored = create_worker(original.to_dict())
        self.assertIsInstance(restored, Researcher)
        self.assertEqual(restored.personnel_number, original.personnel_number)
        self.assertEqual(restored.total_salary(), original.total_salary())
        self.assertEqual(restored.degree, Degree.DOCTOR)

    def test_unknown_type_rejected(self):
        with self.assertRaises(ValidationError):
            create_worker({"type": "Astronaut"})


if __name__ == "__main__":
    unittest.main(verbosity=2)
