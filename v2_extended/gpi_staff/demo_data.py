# -*- coding: utf-8 -*-
"""Модуль demo_data.py — демонстрационный набор данных.

Подразделения и должности соответствуют реальной структуре ИОФ РАН,
описанной в кейс-задаче № 2. Фамилии, имена, отчества, оклады и прочие
персональные сведения являются вымышленными: сведения о заработной плате
конкретных лиц относятся к персональным данным, поэтому использование
подлинных фамилий сотрудников института в учебном примере недопустимо.
Любые совпадения с реальными людьми случайны.
"""

from decimal import Decimal

from .nomenclature import Degree, Department, Position
from .roles import AdminStaff, Engineer, Postgraduate, Researcher
from .staff import Staff


def build_demo_staff():
    """Сформировать демонстрационный штат организации."""
    workers = [
        Researcher(
            surname="Иванцов", name="Артём", patronymic="Петрович", birth_year=1968,
            position=Position.CHIEF_RESEARCHER, department=Department.NCVO,
            base_salary=Decimal("142000"), hire_date="1994-09-01",
            degree=Degree.DOCTOR, publications=11, hirsch_index=34,
        ),
        Researcher(
            surname="Соколовская", name="Татьяна", patronymic="Владимировна", birth_year=1975,
            position=Position.LAB_HEAD, department=Department.BIOPHOTONICS,
            base_salary=Decimal("128000"), hire_date="1999-03-15",
            degree=Degree.DOCTOR, publications=8, hirsch_index=27,
        ),
        Researcher(
            surname="Верещагин", name="Николай", patronymic="Игоревич", birth_year=1981,
            position=Position.LEADING_RESEARCHER, department=Department.LASER_MATERIALS,
            base_salary=Decimal("104000"), hire_date="2006-10-02",
            degree=Degree.CANDIDATE, publications=6, hirsch_index=15,
        ),
        Researcher(
            surname="Панкратова", name="Елена", patronymic="Сергеевна", birth_year=1987,
            position=Position.SENIOR_RESEARCHER, department=Department.OPTICAL_SPECTROSCOPY,
            base_salary=Decimal("92000"), hire_date="2012-04-09",
            degree=Degree.CANDIDATE, publications=5, hirsch_index=11,
        ),
        Researcher(
            surname="Мельниченко", name="Игорь", patronymic="Дмитриевич", birth_year=1993,
            position=Position.RESEARCHER, department=Department.PLASMA_PHYSICS,
            base_salary=Decimal("74000"), hire_date="2018-08-20",
            degree=Degree.CANDIDATE, publications=3, hirsch_index=6,
        ),
        Researcher(
            surname="Березина", name="Марина", patronymic="Константиновна", birth_year=1998,
            position=Position.JUNIOR_RESEARCHER, department=Department.THEORY,
            base_salary=Decimal("58000"), hire_date="2022-09-01",
            degree=Degree.NONE, publications=2, hirsch_index=2,
        ),
        Researcher(
            surname="Гладышев", name="Пётр", patronymic="Аркадьевич", birth_year=1959,
            position=Position.DEPARTMENT_HEAD, department=Department.LOW_TEMPERATURES,
            base_salary=Decimal("136000"), hire_date="1986-02-17",
            degree=Degree.DOCTOR, publications=4, hirsch_index=41,
        ),
        Engineer(
            surname="Кузьмичёв", name="Денис", patronymic="Станиславович", birth_year=1984,
            position=Position.ELECTRONICS_ENGINEER, department=Department.INSTRUMENTATION,
            base_salary=Decimal("78000"), hire_date="2015-06-01",
            grade=3, shared_facility_access=True,
            equipment="Сканирующий туннельный микроскоп",
        ),
        Engineer(
            surname="Одинцов", name="Валерий", patronymic="Львович", birth_year=1971,
            position=Position.ENGINEER, department=Department.TARUSA,
            base_salary=Decimal("66000"), hire_date="2003-11-11",
            grade=2, shared_facility_access=True,
            equipment="Ультразвуковой лазерный дефектоскоп",
        ),
        Engineer(
            surname="Ярцева", name="Ольга", patronymic="Романовна", birth_year=1990,
            position=Position.SOFTWARE_ENGINEER, department=Department.IT,
            base_salary=Decimal("97000"), hire_date="2019-02-04",
            grade=2, shared_facility_access=False,
            equipment="Серверная инфраструктура, система резервного копирования",
        ),
        AdminStaff(
            surname="Ремизова", name="Людмила", patronymic="Андреевна", birth_year=1966,
            position=Position.ACCOUNTANT, department=Department.ADMINISTRATION,
            base_salary=Decimal("88000"), hire_date="1992-07-06",
            unit="Бухгалтерия",
        ),
        AdminStaff(
            surname="Захарьин", name="Михаил", patronymic="Юрьевич", birth_year=1979,
            position=Position.LAWYER, department=Department.ADMINISTRATION,
            base_salary=Decimal("95000"), hire_date="2011-01-17",
            unit="Юридический отдел",
        ),
        AdminStaff(
            surname="Лаврентьева", name="Анна", patronymic="Викторовна", birth_year=1995,
            position=Position.HR_SPECIALIST, department=Department.ADMINISTRATION,
            base_salary=Decimal("72000"), hire_date="2021-03-22",
            unit="Отдел кадров",
        ),
        Postgraduate(
            surname="Бокарев", name="Кирилл", patronymic="Алексеевич", birth_year=2001,
            position=Position.POSTGRADUATE, department=Department.LASER_PHYSICS,
            base_salary=Decimal("34000"), hire_date="2024-09-01",
            supervisor="Иванцов А.П.", study_year=2,
        ),
        Postgraduate(
            surname="Тихомиров", name="Егор", patronymic="Витальевич", birth_year=2000,
            position=Position.POSTGRADUATE, department=Department.WAVE_RESEARCH,
            base_salary=Decimal("34000"), hire_date="2023-09-01",
            supervisor="Соколовская Т.В.", study_year=3,
        ),
    ]

    # уволенный сотрудник — для проверки того, что выборки учитывают
    # прекращение трудовых отношений
    dismissed = Researcher(
        surname="Нечаева", name="Вера", patronymic="Ильинична", birth_year=1970,
        position=Position.SENIOR_RESEARCHER, department=Department.NATURAL_SCIENCES,
        base_salary=Decimal("90000"), hire_date="1997-05-05",
        dismissal_date="2024-12-30", degree=Degree.CANDIDATE, publications=0,
    )
    workers.append(dismissed)

    return Staff(workers, title="ИОФ РАН (демонстрационные данные)")
