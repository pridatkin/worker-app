# -*- coding: utf-8 -*-
"""Тесты веб-интерфейса.

Проверяется формирование страниц и обработка данных форм. Классы слоя
представления тестируются без запуска сетевого сервера: функции
формирования HTML вызываются напрямую.
"""

import unittest

import context  # noqa: F401  — настройка путей импорта

from gpi_staff import webapp
from gpi_staff.demo_data import build_demo_staff


class TestRendering(unittest.TestCase):
    """Формирование HTML-страницы."""

    def setUp(self):
        self.staff = build_demo_staff()

    def test_page_is_valid_html_document(self):
        page = webapp.render_page(self.staff)
        self.assertTrue(page.startswith("<!DOCTYPE html>"))
        self.assertIn("</html>", page)
        self.assertIn('lang="ru"', page)

    def test_page_lists_all_workers(self):
        page = webapp.render_page(self.staff)
        for worker in self.staff:
            self.assertIn(worker.personnel_number, page)

    def test_filtered_page_shows_found_count(self):
        page = webapp.render_page(self.staff, years=20)
        expected = len(self.staff.find_by_experience(20))
        self.assertIn("найдено: %d" % expected, page)

    def test_empty_selection_shows_message(self):
        """При пустой выборке выводится сообщение, а не пустая таблица."""
        page = webapp.render_page(self.staff, years=90)
        self.assertIn("не найдено", page)
        self.assertNotIn("<tbody>", page)

    def test_special_characters_are_escaped(self):
        """Данные пользователя экранируются — внедрение разметки невозможно."""
        self.assertEqual(webapp.esc("<script>alert(1)</script>"),
                         "&lt;script&gt;alert(1)&lt;/script&gt;")

    def test_style_has_no_unresolved_placeholders(self):
        page = webapp.render_page(self.staff)
        self.assertIn("width: 100%;", page)
        self.assertNotIn("%(", page)


class TestFormHandling(unittest.TestCase):
    """Обработка данных, поступивших из форм."""

    def setUp(self):
        self.staff = build_demo_staff()

    @staticmethod
    def value_getter(data):
        return lambda key, default="": str(data.get(key, default)).strip()

    def test_add_valid_worker(self):
        before = len(self.staff)
        notice, form_open = webapp.StaffRequestHandler._add(
            self.staff, self.value_getter({
                "category": "Researcher", "surname": "Астафьева", "name": "Ксения",
                "patronymic": "Олеговна", "position": "старший научный сотрудник",
                "department": "Центр биофотоники", "base_salary": "91000",
                "hire_date": "2013-04-01", "degree": "CANDIDATE", "publications": "4",
            }))
        self.assertIn("добавлен", notice)
        self.assertFalse(form_open)
        self.assertEqual(len(self.staff), before + 1)

    def test_invalid_salary_rejected_and_form_stays_open(self):
        before = len(self.staff)
        notice, form_open = webapp.StaffRequestHandler._add(
            self.staff, self.value_getter({
                "category": "Engineer", "surname": "Пробный", "name": "Тест",
                "position": "инженер", "department": "Тарусский филиал",
                "base_salary": "500", "hire_date": "2020-01-01",
            }))
        self.assertIn("Запись не создана", notice)
        self.assertTrue(form_open)
        self.assertEqual(len(self.staff), before)

    def test_error_message_hides_internal_representation(self):
        """Пользователю не показывается внутреннее представление Python."""
        notice, _ = webapp.StaffRequestHandler._add(
            self.staff, self.value_getter({
                "category": "Engineer", "surname": "Пробный", "name": "Тест",
                "position": "инженер", "department": "Тарусский филиал",
                "base_salary": "500", "hire_date": "2020-01-01",
            }))
        self.assertNotIn("Decimal(", notice)
        self.assertNotIn("datetime.date(", notice)

    def test_delete_existing_worker(self):
        worker = self.staff[0]
        notice = webapp.StaffRequestHandler._delete(self.staff, worker.personnel_number)
        self.assertIn("удалена", notice)
        self.assertNotIn(worker, self.staff)

    def test_delete_missing_worker_reports_error(self):
        notice = webapp.StaffRequestHandler._delete(self.staff, "T-99999")
        self.assertIn("не найден", notice)


if __name__ == "__main__":
    unittest.main(verbosity=2)
