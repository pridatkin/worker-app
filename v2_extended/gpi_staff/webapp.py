# -*- coding: utf-8 -*-
"""Модуль webapp.py — веб-интерфейс подсистемы учёта кадров.

Интерфейс реализован на модуле http.server стандартной библиотеки и не
требует установки внешних пакетов, что существенно при развёртывании во
внутреннем контуре организации, где доступ в интернет ограничен.

Модуль, как и cli.py, относится к слою представления: он разбирает запросы,
формирует HTML-страницы и не содержит бизнес-логики. Все расчёты и выборки
выполняются теми же классами Worker, Researcher, Engineer, AdminStaff,
Postgraduate и Staff, что и в консольном интерфейсе. Это наглядно
подтверждает, что предметная область отделена от способа взаимодействия
с пользователем.

Запуск:  python run_web.py    затем открыть http://127.0.0.1:8000
"""

import html
import threading
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from .demo_data import build_demo_staff
from .exceptions import StaffError
from .nomenclature import Degree, Department, Position
from .roles import AdminStaff, Engineer, Postgraduate, Researcher

#: единственный экземпляр штата, разделяемый обработчиками запросов
STAFF = None
LOCK = threading.Lock()

CATEGORY_CLASSES = {
    "Researcher": Researcher,
    "Engineer": Engineer,
    "AdminStaff": AdminStaff,
    "Postgraduate": Postgraduate,
}

CATEGORY_TITLES = {
    "Researcher": "Научный сотрудник",
    "Engineer": "Инженерно-технический работник",
    "AdminStaff": "Административный работник",
    "Postgraduate": "Аспирант",
}

STYLE = """
:root { color-scheme: light; }
* { box-sizing: border-box; }
body { margin: 0; background: #f4f5f7; color: #1c1f23;
       font: 15px/1.55 "Segoe UI", Roboto, Helvetica, Arial, sans-serif; }
header { background: #14304f; color: #fff; padding: 22px 32px; }
header h1 { margin: 0; font-size: 20px; font-weight: 600; letter-spacing: .2px; }
header p { margin: 4px 0 0; font-size: 13px; color: #a8c0d8; }
main { max-width: 1180px; margin: 0 auto; padding: 24px 32px 64px; }
section { background: #fff; border: 1px solid #e1e4e8; border-radius: 8px;
          padding: 20px 24px; margin-bottom: 20px; }
h2 { margin: 0 0 14px; font-size: 15px; text-transform: uppercase;
     letter-spacing: .6px; color: #55606b; font-weight: 600; }
.cards { display: flex; gap: 16px; flex-wrap: wrap; }
.card { flex: 1 1 200px; background: #fff; border: 1px solid #e1e4e8;
        border-radius: 8px; padding: 16px 20px; }
.card .value { font-size: 24px; font-weight: 600; color: #14304f; }
.card .label { font-size: 12px; color: #6b7681; text-transform: uppercase;
               letter-spacing: .5px; margin-top: 2px; }
table { width: 100%; border-collapse: collapse; font-size: 14px; }
th { text-align: left; font-size: 12px; text-transform: uppercase;
     letter-spacing: .5px; color: #6b7681; border-bottom: 2px solid #e1e4e8;
     padding: 8px 10px; }
td { padding: 9px 10px; border-bottom: 1px solid #eef0f2; vertical-align: top; }
tr:hover td { background: #f8fafc; }
td.num { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
.tag { display: inline-block; font-size: 11px; padding: 2px 8px; border-radius: 10px;
       background: #eaf1f8; color: #14304f; white-space: nowrap; }
.tag.dismissed { background: #fbeaea; color: #922; }
form.inline { display: flex; gap: 12px; align-items: flex-end; flex-wrap: wrap; }
label { display: block; font-size: 12px; color: #55606b; margin-bottom: 4px; }
input, select { font: inherit; padding: 7px 10px; border: 1px solid #cdd3d9;
                border-radius: 6px; background: #fff; min-width: 150px; }
button { font: inherit; padding: 8px 18px; border: 0; border-radius: 6px;
         background: #14304f; color: #fff; cursor: pointer; }
button:hover { background: #1d4470; }
button.link { background: none; color: #a33; padding: 2px 6px; font-size: 13px; }
button.link:hover { background: #fbeaea; }
.grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr));
        gap: 14px; margin-bottom: 16px; }
.notice { padding: 12px 16px; border-radius: 6px; font-size: 14px; margin-bottom: 16px; }
.notice.empty { background: #fff8e6; border: 1px solid #f0dca8; color: #7a5c12; }
.notice.error { background: #fbeaea; border: 1px solid #eec4c4; color: #922; }
.notice.ok { background: #eaf6ed; border: 1px solid #bfe0c8; color: #245b33; }
details summary { cursor: pointer; font-size: 15px; text-transform: uppercase;
                  letter-spacing: .6px; color: #55606b; font-weight: 600; }
footer { text-align: center; color: #8b949e; font-size: 12px; padding-bottom: 32px; }
"""

PAGE = """<!DOCTYPE html>
<html lang="ru"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Учёт научных кадров — ИОФ РАН</title>
<style>%(style)s</style></head>
<body>
<header>
  <h1>Подсистема учёта научных кадров</h1>
  <p>ИОФ РАН &middot; версия 2 (расширенная) &middot; %(today)s</p>
</header>
<main>
%(notice)s
<section>
  <h2>Сводные показатели</h2>
  <div class="cards">%(cards)s</div>
</section>

<section>
  <h2>Отбор работников по стажу</h2>
  <form class="inline" method="get" action="/">
    <div>
      <label for="years">Стаж работы в организации превышает, лет</label>
      <input type="number" id="years" name="years" min="0" max="100" value="%(years_value)s">
    </div>
    <button type="submit">Отобрать</button>
    <a href="/"><button type="button">Сбросить</button></a>
  </form>
</section>

<section>
  <h2>%(table_title)s</h2>
  %(table)s
</section>

<section>
  <details%(form_open)s>
    <summary>Добавить работника</summary>
    <form method="post" action="/add" style="margin-top:18px">
      <div class="grid">
        <div><label>Категория персонала</label><select name="category">%(categories)s</select></div>
        <div><label>Фамилия</label><input name="surname" required></div>
        <div><label>Имя</label><input name="name" required></div>
        <div><label>Отчество</label><input name="patronymic"></div>
        <div><label>Должность</label><select name="position">%(positions)s</select></div>
        <div><label>Подразделение</label><select name="department">%(departments)s</select></div>
        <div><label>Должностной оклад, руб.</label><input name="base_salary" required></div>
        <div><label>Дата приёма</label><input type="date" name="hire_date" value="%(today_iso)s"></div>
        <div><label>Учёная степень (для научных сотрудников)</label><select name="degree">%(degrees)s</select></div>
        <div><label>Публикаций за год</label><input type="number" name="publications" value="0" min="0"></div>
        <div><label>Квалификационная категория (для инженеров)</label><input type="number" name="grade" value="1" min="0" max="3"></div>
        <div><label>Год обучения (для аспирантов)</label><input type="number" name="study_year" value="1" min="1" max="4"></div>
      </div>
      <button type="submit">Добавить запись</button>
    </form>
  </details>
</section>
</main>
<footer>Учебный проект производственной практики. Персональные данные вымышлены.</footer>
</body></html>
"""


def get_staff():
    """Получить разделяемый экземпляр штата."""
    global STAFF
    if STAFF is None:
        STAFF = build_demo_staff()
    return STAFF


def esc(value):
    """Экранировать значение для вставки в HTML."""
    return html.escape(str(value), quote=True)


def render_options(items, formatter=str, values=None):
    """Сформировать набор элементов <option>."""
    values = values or [str(item) for item in items]
    return "".join(
        '<option value="%s">%s</option>' % (esc(value), esc(formatter(item)))
        for item, value in zip(items, values)
    )


def render_cards(staff):
    """Сформировать карточки со сводными показателями."""
    cards = [
        ("Работают", len(staff.active())),
        ("Всего записей", len(staff)),
        ("Средний стаж, лет", staff.average_experience()),
        ("Фонд оплаты труда, руб.", "{:,.2f}".format(staff.payroll_total()).replace(",", " ")),
    ]
    return "".join(
        '<div class="card"><div class="value">%s</div><div class="label">%s</div></div>'
        % (esc(value), esc(label)) for label, value in cards
    )


def render_table(workers):
    """Сформировать таблицу работников."""
    if not workers:
        return ('<div class="notice empty">Работников, удовлетворяющих условию отбора, '
                'не найдено.</div>')
    rows = []
    for worker in workers:
        status = ('<span class="tag">работает</span>' if worker.is_active
                  else '<span class="tag dismissed">уволен %s</span>'
                       % esc(worker.dismissal_date.isoformat()))
        rows.append(
            "<tr><td>%s</td><td><strong>%s</strong><br><span style='color:#8b949e;font-size:12px'>%s</span></td>"
            "<td>%s</td><td>%s</td><td class='num'>%d</td><td class='num'>%s</td><td>%s</td>"
            "<td><form method='post' action='/delete' onsubmit=\"return confirm('Удалить запись?')\">"
            "<input type='hidden' name='number' value='%s'>"
            "<button class='link' type='submit'>удалить</button></form></td></tr>"
            % (
                esc(worker.personnel_number),
                esc(worker.short_name),
                esc(CATEGORY_TITLES.get(type(worker).__name__, "Работник")),
                esc(worker.role_title()),
                esc(worker.department),
                worker.experience_years(),
                "{:,.2f}".format(worker.total_salary()).replace(",", " "),
                status,
                esc(worker.personnel_number),
            )
        )
    return (
        "<table><thead><tr><th>Таб. №</th><th>Работник</th><th>Должность</th>"
        "<th>Подразделение</th><th>Стаж</th><th>Начислено, руб.</th>"
        "<th>Статус</th><th></th></tr></thead><tbody>%s</tbody></table>"
        % "".join(rows)
    )


def render_page(staff, years=None, notice="", form_open=False):
    """Сформировать HTML-страницу целиком."""
    if years is None:
        workers = staff.sorted_by("name")
        table_title = "Работники института"
    else:
        workers = sorted(staff.find_by_experience(years),
                         key=lambda w: -w.experience_years())
        table_title = "Работники со стажем более %d л. — найдено: %d" % (years, len(workers))

    return PAGE % {
        "style": STYLE,
        "today": date.today().strftime("%d.%m.%Y"),
        "today_iso": date.today().isoformat(),
        "notice": notice,
        "cards": render_cards(staff),
        "years_value": "" if years is None else years,
        "table_title": esc(table_title),
        "table": render_table(workers),
        "categories": render_options(
            list(CATEGORY_CLASSES), formatter=lambda key: CATEGORY_TITLES[key],
            values=list(CATEGORY_CLASSES)),
        "positions": render_options(list(Position)),
        "departments": render_options(list(Department)),
        "degrees": render_options(list(Degree), values=[item.name for item in Degree]),
        "form_open": " open" if form_open else "",
    }


class StaffRequestHandler(BaseHTTPRequestHandler):
    """Обработчик HTTP-запросов."""

    server_version = "GpiStaff/2.0"

    def do_GET(self):
        """Отобразить главную страницу, при необходимости отфильтровав список.

        Порог стажа передаётся параметром запроса years. Нечисловое
        значение не приводит к ошибке сервера: страница выводится
        целиком, а пользователь получает поясняющее сообщение.
        """
        parsed = urlparse(self.path)
        if parsed.path not in ("/", "/index.html"):
            self.send_error(404, "Not Found")
            return
        params = parse_qs(parsed.query)
        raw_years = (params.get("years") or [""])[0].strip()
        years, notice = None, ""
        if raw_years:
            try:
                years = max(0, int(raw_years))
            except ValueError:
                notice = '<div class="notice error">Стаж должен быть целым числом.</div>'
        with LOCK:
            body = render_page(get_staff(), years=years, notice=notice)
        self._respond(body)

    def do_POST(self):
        """Обработать добавление (/add) или удаление (/delete) записи.

        Изменение общего списка выполняется под блокировкой, поскольку
        сервер обслуживает запросы в нескольких потоках.
        """
        length = int(self.headers.get("Content-Length") or 0)
        form = parse_qs(self.rfile.read(length).decode("utf-8"))
        value = lambda key, default="": (form.get(key) or [default])[0].strip()

        with LOCK:
            staff = get_staff()
            if self.path == "/delete":
                notice = self._delete(staff, value("number"))
                form_open = False
            elif self.path == "/add":
                notice, form_open = self._add(staff, value)
            else:
                self.send_error(404, "Not Found")
                return
            body = render_page(staff, notice=notice, form_open=form_open)
        self._respond(body)

    # --- операции ---

    @staticmethod
    def _delete(staff, number):
        """Удалить работника по табельному номеру и вернуть текст сообщения."""
        try:
            worker = staff.remove(number)
        except StaffError as error:
            return '<div class="notice error">%s</div>' % esc(error)
        return '<div class="notice ok">Запись о работнике %s удалена.</div>' % esc(worker.short_name)

    @staticmethod
    def _add(staff, value):
        """Создать работника по данным формы.

        Возвращает пару «сообщение, признак раскрытия формы»: при ошибке
        форма остаётся раскрытой, чтобы пользователь мог исправить ввод.
        Проверка значений выполняется классами предметной области —
        обработчик лишь передаёт им полученные строки.
        """
        worker_class = CATEGORY_CLASSES.get(value("category"), Researcher)
        fields = {
            "surname": value("surname"),
            "name": value("name"),
            "patronymic": value("patronymic"),
            "position": value("position"),
            "department": value("department"),
            "base_salary": value("base_salary", "0"),
            "hire_date": value("hire_date") or date.today().isoformat(),
        }
        if worker_class is Researcher:
            fields["degree"] = value("degree", "NONE")
            fields["publications"] = value("publications", "0") or "0"
        elif worker_class is Engineer:
            fields["grade"] = value("grade", "1") or "1"
        elif worker_class is Postgraduate:
            fields["study_year"] = value("study_year", "1") or "1"

        try:
            worker = staff.add(worker_class(**fields))
        except (StaffError, TypeError, ValueError) as error:
            return ('<div class="notice error">Запись не создана. %s</div>' % esc(error), True)
        return ('<div class="notice ok">Работник %s добавлен, табельный номер %s.</div>'
                % (esc(worker.short_name), esc(worker.personnel_number)), False)

    # --- служебное ---

    def _respond(self, body, status=200):
        """Отправить HTML-страницу в кодировке UTF-8."""
        payload = body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, fmt, *args):
        """Сокращённый журнал обращений."""
        print("  [web] %s — %s" % (self.address_string(), fmt % args))


def run(host="127.0.0.1", port=8000, staff=None):
    """Запустить веб-сервер."""
    global STAFF
    if staff is not None:
        STAFF = staff
    else:
        get_staff()

    server = ThreadingHTTPServer((host, port), StaffRequestHandler)
    print("=" * 78)
    print("Веб-интерфейс подсистемы учёта научных кадров ИОФ РАН")
    print("Откройте в браузере:  http://%s:%d" % (host, port))
    print("Остановка сервера — Ctrl+C")
    print("=" * 78)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nОстановка сервера.")
    finally:
        server.server_close()
