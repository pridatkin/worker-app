# -*- coding: utf-8 -*-
"""
Модуль main.py — программа, использующая класс WORKER.

Версия 1 (минимальная) — итерация 1 учебного проекта.

Программа выполняет действия, предусмотренные заданием:
  * ввод с клавиатуры данных класса типа WORKER;
  * вывод на дисплей фамилий работников, чей стаж работы в организации
    превышает значение, введённое с клавиатуры;
  * если таких работников нет — вывод соответствующего сообщения.

Запуск:  python main.py
"""

from worker import Worker, select_by_experience, CURRENT_YEAR


def input_worker(number):
    """Ввести с клавиатуры данные одного работника."""
    print("\nРаботник №%d" % number)
    surname = input("  Фамилия и инициалы : ")
    position = input("  Должность          : ")
    salary = float(input("  Оклад, руб.        : "))
    hire_year = int(input("  Год поступления    : "))
    return Worker(surname, position, salary, hire_year)


def main():
    print("=" * 72)
    print("Учёт сотрудников ИОФ РАН — версия 1 (минимальная)")
    print("Текущий год: %d" % CURRENT_YEAR)
    print("=" * 72)

    total = int(input("\nВведите количество работников: "))

    # для хранения объектов класса используется стандартный список List
    workers = []
    for i in range(1, total + 1):
        workers.append(input_worker(i))

    print("\nВведено объектов класса Worker: %d" % Worker.count)
    print("\nСписок всех работников:")
    print("-" * 72)
    for w in workers:
        w.display()
    print("-" * 72)

    threshold = int(input("\nВведите стаж работы для отбора, лет: "))
    selected = select_by_experience(workers, threshold)

    print("\nРаботники, чей стаж превышает %d л.:" % threshold)
    print("-" * 72)
    if selected:
        for w in selected:
            print("  %s" % w.surname)
        print("-" * 72)
        print("Найдено работников: %d" % len(selected))
    else:
        print("  Работников со стажем более %d л. в организации не найдено." % threshold)
        print("-" * 72)


if __name__ == "__main__":
    main()
