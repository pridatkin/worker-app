# -*- coding: utf-8 -*-
"""Модуль cli.py — консольный интерфейс.

Модуль отвечает только за диалог с пользователем: он не выполняет расчётов
и не знает о внутреннем устройстве хранилища. Вся содержательная работа
делегируется классам Worker, его подклассам и контейнеру Staff.

Такое разделение позволяет использовать одну и ту же бизнес-логику и в
консольном интерфейсе, и в веб-интерфейсе (модуль webapp.py).
"""

from datetime import date
from decimal import Decimal

from .demo_data import build_demo_staff
from .exceptions import StaffError, ValidationError
from .nomenclature import Degree, Department, Position
from .roles import AdminStaff, Engineer, Postgraduate, Researcher
from .staff import Staff

LINE = "=" * 78
THIN = "-" * 78

CATEGORIES = [
    ("Научный сотрудник", Researcher),
    ("Инженерно-технический работник", Engineer),
    ("Административный работник", AdminStaff),
    ("Аспирант", Postgraduate),
]


# ----------------------------------------------------------------------
# Функции ввода с проверкой
# ----------------------------------------------------------------------

def ask_str(prompt, default=None, allow_empty=False):
    """Запросить строку. Ввод повторяется, пока значение не будет получено."""
    hint = " [%s]" % default if default is not None else ""
    while True:
        value = input("  %s%s: " % (prompt, hint)).strip()
        if not value and default is not None:
            return default
        if value or allow_empty:
            return value
        print("     ! Значение не может быть пустым.")


def ask_int(prompt, default=None, minimum=None, maximum=None):
    """Запросить целое число с проверкой диапазона."""
    hint = " [%s]" % default if default is not None else ""
    while True:
        raw = input("  %s%s: " % (prompt, hint)).strip()
        if not raw and default is not None:
            return default
        try:
            value = int(raw)
        except ValueError:
            print("     ! Требуется целое число.")
            continue
        if minimum is not None and value < minimum:
            print("     ! Значение не может быть меньше %d." % minimum)
            continue
        if maximum is not None and value > maximum:
            print("     ! Значение не может быть больше %d." % maximum)
            continue
        return value


def ask_decimal(prompt, default=None):
    """Запросить денежную величину."""
    hint = " [%s]" % default if default is not None else ""
    while True:
        raw = input("  %s%s: " % (prompt, hint)).strip().replace(",", ".")
        if not raw and default is not None:
            return Decimal(str(default))
        try:
            return Decimal(raw)
        except Exception:
            print("     ! Требуется число, например 85000 или 85000.50")


def ask_date(prompt, default=None):
    """Запросить дату в формате ГГГГ-ММ-ДД."""
    hint = " [%s]" % default if default is not None else ""
    while True:
        raw = input("  %s%s: " % (prompt, hint)).strip()
        if not raw and default is not None:
            return default
        try:
            return date.fromisoformat(raw)
        except ValueError:
            print("     ! Требуется дата в формате ГГГГ-ММ-ДД, например 2015-06-01.")


def ask_choice(prompt, options, formatter=str):
    """Выбрать один вариант из списка по номеру."""
    print("\n  %s:" % prompt)
    for index, option in enumerate(options, 1):
        print("    %2d) %s" % (index, formatter(option)))
    number = ask_int("Номер варианта", minimum=1, maximum=len(options))
    return options[number - 1]


def ask_yes_no(prompt, default=False):
    """Запросить подтверждение."""
    hint = "Д/н" if default else "д/Н"
    raw = input("  %s (%s): " % (prompt, hint)).strip().lower()
    if not raw:
        return default
    return raw[0] in ("д", "y", "1")


# ----------------------------------------------------------------------
# Операции меню
# ----------------------------------------------------------------------

def show_all(staff):
    """Вывести список всех работников."""
    print("\n%s" % THIN)
    print("Список работников (%d записей)" % len(staff))
    print(THIN)
    staff.display(staff.sorted_by("name"))
    print(THIN)


def add_worker(staff):
    """Ввести с клавиатуры данные нового работника."""
    print("\n%s\nВвод данных нового работника\n%s" % (THIN, THIN))
    title, worker_class = ask_choice(
        "Категория персонала", CATEGORIES, formatter=lambda item: item[0])

    fields = {
        "surname": ask_str("Фамилия"),
        "name": ask_str("Имя"),
        "patronymic": ask_str("Отчество", default="", allow_empty=True),
        "birth_year": ask_int("Год рождения", default=None) if ask_yes_no(
            "Указать год рождения?", default=False) else None,
        "position": ask_choice("Должность", list(Position)),
        "department": ask_choice("Подразделение", list(Department)),
        "base_salary": ask_decimal("Должностной оклад, руб."),
        "hire_date": ask_date("Дата приёма (ГГГГ-ММ-ДД)",
                              default=date.today().isoformat()),
    }

    extra = {}
    if worker_class is Researcher:
        extra["degree"] = ask_choice("Учёная степень", list(Degree))
        extra["publications"] = ask_int("Публикаций за год", default=0, minimum=0)
        extra["hirsch_index"] = ask_int("Индекс Хирша", default=0, minimum=0)
    elif worker_class is Engineer:
        extra["grade"] = ask_int("Квалификационная категория (0-3)",
                                 default=1, minimum=0, maximum=3)
        extra["shared_facility_access"] = ask_yes_no("Допуск к оборудованию ЦКП?")
        extra["equipment"] = ask_str("Закреплённое оборудование",
                                     default="", allow_empty=True)
    elif worker_class is AdminStaff:
        extra["unit"] = ask_str("Служба (бухгалтерия, канцелярия...)",
                                default="", allow_empty=True)
    elif worker_class is Postgraduate:
        extra["supervisor"] = ask_str("Научный руководитель",
                                      default="", allow_empty=True)
        extra["study_year"] = ask_int("Год обучения (1-4)", default=1,
                                      minimum=1, maximum=4)

    try:
        worker = staff.add(worker_class(**fields, **extra))
    except StaffError as error:
        print("\n  ! Запись не создана. %s" % error)
        return
    print("\n  Работник добавлен, табельный номер %s." % worker.personnel_number)
    print()
    worker.display()


def select_by_experience(staff):
    """Отобрать работников, чей стаж превышает введённое значение.

    Основная операция, предусмотренная кейс-задачей № 3.
    """
    print("\n%s\nОтбор работников по стажу\n%s" % (THIN, THIN))
    years = ask_int("Стаж работы в организации, лет", minimum=0, maximum=100)
    selected = staff.find_by_experience(years)

    print("\nРаботники, чей стаж работы в организации превышает %d л.:" % years)
    print(THIN)
    if not selected:
        print("  Работников со стажем более %d л. в организации не найдено." % years)
        print(THIN)
        return

    for worker in sorted(selected, key=lambda w: -w.experience_years()):
        print("  %-24s стаж %2d л.   %s" % (
            worker.short_name, worker.experience_years(), worker.department))
    print(THIN)
    print("Найдено работников: %d из %d" % (len(selected), len(staff.active())))


def show_by_department(staff):
    """Вывести работников выбранного подразделения."""
    department = ask_choice("Подразделение", list(Department))
    found = staff.find_by_department(department)
    print("\n%s\n%s\n%s" % (THIN, department, THIN))
    staff.display(found)
    print(THIN)


def edit_worker(staff):
    """Изменить поля существующей записи."""
    number = ask_str("Табельный номер работника")
    try:
        worker = staff.get(number)
    except StaffError as error:
        print("  ! %s" % error)
        return

    print()
    worker.display()
    print()
    actions = [
        ("Изменить должность", "position"),
        ("Изменить оклад", "salary"),
        ("Повысить оклад на процент", "raise"),
        ("Изменить подразделение", "department"),
        ("Уволить", "dismiss"),
    ]
    action = ask_choice("Действие", actions, formatter=lambda item: item[0])[1]

    try:
        if action == "position":
            worker.position = ask_choice("Новая должность", list(Position))
        elif action == "salary":
            worker.base_salary = ask_decimal("Новый оклад, руб.")
        elif action == "raise":
            worker.raise_salary(ask_int("Процент повышения", minimum=0, maximum=100))
        elif action == "department":
            worker.department = ask_choice("Новое подразделение", list(Department))
        elif action == "dismiss":
            worker.dismiss(ask_date("Дата увольнения", default=date.today().isoformat()))
    except ValidationError as error:
        print("\n  ! Изменение отклонено. %s" % error)
        return

    print("\n  Изменения сохранены.\n")
    worker.display()


def remove_worker(staff):
    """Удалить запись о работнике."""
    number = ask_str("Табельный номер работника")
    try:
        worker = staff.remove(number)
    except StaffError as error:
        print("  ! %s" % error)
        return
    print("  Запись о работнике %s удалена." % worker.short_name)


def show_summary(staff):
    """Вывести сводные показатели по штату."""
    print("\n%s\nСводные показатели\n%s" % (THIN, THIN))
    for key, value in staff.summary().items():
        print("  %-32s %s" % (key, value))
    print("\n  Численность по категориям персонала:")
    for key, value in staff.headcount_by_category().items():
        print("    %-36s %3d" % (key, value))
    print("\n  Численность по подразделениям:")
    for key, value in staff.headcount_by_department().items():
        print("    %-52s %3d" % (key[:52], value))
    print(THIN)


def save_staff(staff):
    """Сохранить штат в файл."""
    path = ask_str("Имя файла", default="staff.json")
    try:
        saved = staff.save(path)
    except OSError as error:
        print("  ! Не удалось сохранить файл: %s" % error)
        return
    print("  Сохранено записей: %d, файл %s" % (len(staff), saved))


def load_staff():
    """Загрузить штат из файла."""
    path = ask_str("Имя файла", default="staff.json")
    try:
        loaded = Staff.load(path)
    except (OSError, ValueError, StaffError) as error:
        print("  ! Не удалось загрузить файл: %s" % error)
        return None
    print("  Загружено записей: %d" % len(loaded))
    return loaded


# ----------------------------------------------------------------------
# Главный цикл
# ----------------------------------------------------------------------

MENU = [
    ("Показать список работников", show_all),
    ("Добавить работника (ввод с клавиатуры)", add_worker),
    ("Отобрать работников по стажу", select_by_experience),
    ("Показать работников подразделения", show_by_department),
    ("Изменить данные работника", edit_worker),
    ("Удалить работника", remove_worker),
    ("Сводные показатели", show_summary),
    ("Сохранить в файл", save_staff),
]


def run(staff=None):
    """Запустить консольный интерфейс."""
    if staff is None:
        staff = Staff(title="ИОФ РАН")

    print(LINE)
    print("Подсистема учёта научных кадров ИОФ РАН — версия 2 (расширенная)")
    print("Текущая дата: %s" % date.today().isoformat())
    print(LINE)

    if not len(staff) and ask_yes_no("\nЗагрузить демонстрационные данные?", default=True):
        staff = build_demo_staff()
        print("  Загружено записей: %d" % len(staff))

    while True:
        print("\n%s" % LINE)
        print("ГЛАВНОЕ МЕНЮ   (записей в базе: %d)" % len(staff))
        print(LINE)
        for index, (title, _) in enumerate(MENU, 1):
            print("  %d. %s" % (index, title))
        print("  9. Загрузить из файла")
        print("  0. Выход")

        choice = input("\nВыберите пункт меню: ").strip()

        if choice == "0":
            print("\nЗавершение работы.")
            break
        if choice == "9":
            loaded = load_staff()
            if loaded is not None:
                staff = loaded
            continue
        if not choice.isdigit() or not 1 <= int(choice) <= len(MENU):
            print("  ! Нет такого пункта меню.")
            continue

        handler = MENU[int(choice) - 1][1]
        try:
            if handler is save_staff:
                handler(staff)
            elif handler.__code__.co_argcount == 0:
                handler()
            else:
                handler(staff)
        except (KeyboardInterrupt, EOFError):
            print("\n  Операция прервана пользователем.")
        except StaffError as error:
            print("\n  ! %s" % error)
