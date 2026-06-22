# План выполнения демо-экзамена (КОД 1.1, ориентир — Вариант №1)

> Лимит времени: **5 часов**.
> Стек: **Python 3.10+, wxPython, psycopg2 (PostgreSQL)**, для модуля 3 — **qrcode**, **pyzbar**, **opencv-python**, **Pillow**.
> Печать — стандартный диалог Windows через `wx.html.HtmlEasyPrinting`.
> UML-диаграммы — **PlantUML на [planttext.com](https://www.planttext.com)** (готовый код вставляется в редактор и экспортируется в PNG/SVG).

---

## Контекст для исполнителя (читать обязательно)

Этот README — **самодостаточная инструкция**. Работу может выполнять как человек, так и LLM (Claude / DeepSeek / GPT) без доступа к исходному чату.

### Что есть в репозитории на старте
- `laba_21.py` — пример CLI-приложения на `psycopg2` (показывает стиль работы с БД: `get_connection()`, `RealDictCursor`, вызовы хранимых функций). **Не образец архитектуры**, но образец стиля.
- `Laba_22.py` — пример десктоп-приложения на `wxPython + psycopg2` (показывает `wx.Notebook` с вкладками, `wx.grid.Grid` для вывода данных, `FlexGridSizer` для форм). **Базируйся на нём как на каркасе.**
- `КР1_РПР_Ипатова_Васлиса_151415_КОНЕЦ (3).docx` и `КР2 РПР Ипатова Василиса 151415 (1).docx` — примеры курсовых работ. Содержат: бизнес-требования, Use Case, Activity Diagram, Class Diagram, описание БД. **Используй их как шаблон оформления документации Модуля 1 и Модуля 5**.

### Кто исполнитель
Второкурсник направления «Информатика и вычислительная техника». Код должен быть **простой, понятный, без излишеств** — не Senior-уровня. Главное — рабочий функционал, а не красота.

### Жёсткие правила
1. **Никаких комментариев в коде** (требование команды).
2. **PEP8** обязателен. Перед сдачей прогнать `black app/` (форматтер сам всё причешет).
3. **Git — один итоговый коммит в самом конце** (`git add . && git commit -m "выполнено" && git push`). По ходу работы не коммитим. Детали — раздел 6.
4. **UML — только в PlantUML**, рендер на planttext.com, экспорт PNG в `docs/uml/`.
5. **Документация Модуля 5 — краткая**, цель — чтобы незнакомый эксперт за 5 минут запустил приложение и проверил функции.

### Описание предметной области (Вариант №1, кратко)
Локальный офис курьерской службы. Три роли:
- **Водитель-экспедитор** — привозит посылки в офис, забирает возвраты на склад.
- **Менеджер** — принимает посылки, присваивает внутренний номер, формирует ежедневные накладные курьеру, генерирует QR.
- **Курьер** — развозит посылки, отмечает результат (доставлено / не доставлено / перенесено).

Жизненный цикл посылки:
`in_office` (привёз водитель) → `ready` (менеджер принял) → `on_delivery` (попала в накладную курьеру) → `delivered` / `failed`. Дважды `failed` → возврат на склад → `returned`.

Ключевые бизнес-правила:
- трек-номер формата `RU-NN-NNNNNNNNN`;
- внутренний номер `ДДММ-NNNNN`, счётчик сбрасывается 1-го числа;
- ежедневная накладная — ровно 30 посылок: до 5 «провалившихся» (failed_attempts=1) + остаток из «готовых», FIFO по `ready_at`;
- кнопка формирования накладной активна **только после 17:00 и при отсутствии посылок в статусе `in_office`**;
- через 14 дней без доставки — возврат отправителю.

**ВНИМАНИЕ:** реальный экзаменационный вариант будет похож, но с другой предметной областью (см. раздел 8 — «Поправки под свой вариант»).

---

## 0. Подготовка окружения (≈ 10 мин, ДО экзамена)

```bash
python -m venv venv
venv\Scripts\activate
pip install wxPython psycopg2-binary qrcode[pil] pyzbar opencv-python Pillow black
```

Сохранить в `requirements.txt`:

```
wxPython
psycopg2-binary
qrcode[pil]
pyzbar
opencv-python
Pillow
black
```

> **`black`** — автоформаттер кода под PEP8. Перед сдачей запустить `black app/` — он сам выровняет отступы, кавычки и длину строк. Возможно, эксперт прогонит код через `black --check`, поэтому важно, чтобы форматирование уже было применено.

Дополнительно:
- PostgreSQL запущен локально. По умолчанию `postgres / 1933` (как в `laba_21.py`), либо изменить `CONN_STR` в `app/db.py`.
- На Windows для `pyzbar` может понадобиться [vcredist](https://learn.microsoft.com/cpp/windows/latest-supported-vc-redist).
- Репозиторий получаем по инструкции экзамена (см. раздел 6 — «Git»). Никаких локальных `git init` делать не нужно.

---

## 1. Тайминг (общая раскладка 5 часов)

| Блок | Время | Что делаем |
|---|---|---|
| Модуль 1 — проектирование | 45 мин | Бизнес-требования, Use Case, Activity, Class Diagram (PlantUML) |
| Модуль 2 — ядро приложения | 2 ч 15 мин | БД + авторизация + 3 экрана (водитель / менеджер / курьер) |
| Модуль 3 — QR / CV | 1 ч | Генерация и распознавание QR, привязка к функциям |
| Модуль 5 — документация | 25 мин | Протокол верификации + краткая инструкция |
| Резерв / `black` / git push / печать | 35 мин | Финальная проверка, форматирование, один итоговый коммит, печать |

Если на экзамене будет **Модуль 4 (ML)** — снять 20–25 мин с резерва и 10 мин с QR, сделать простейшую модель на `sklearn` с готовым CSV.

---

## 2. Модуль 1. Проектирование (≈ 45 мин)

### 2.1 Бизнес-требования (10 мин)

Создать `docs/module1/requirements.md` или `.docx`. Структура (минимум):

1. **Назначение системы** — 2–3 предложения.
2. **Заинтересованные лица** — водитель, менеджер, курьер, центральный склад.
3. **Функциональные требования** (10–15 нумерованных пунктов, по 3–5 на роль). Формулировка: *«Система должна позволять менеджеру …»*.
4. **Нефункциональные требования** — десктоп, авторизация, БД PostgreSQL, печать, QR.
5. **Бизнес-правила** (вынести в отдельный список):
   - формат трек-номера `RU-NN-NNNNNNNNN`;
   - формат внутреннего номера `ДДММ-NNNNN`, сброс счётчика 1-го числа;
   - FIFO по `ready_at`;
   - правило «5 + 25 = 30» для накладной;
   - кнопка накладной — только после 17:00 и при отсутствии `in_office`;
   - 2 неудачные доставки → возврат;
   - 14 дней → возврат отправителю.

Каждое требование должно быть **проверяемым** (есть критерий «выполнено / не выполнено»).

### 2.2 Use Case Diagram (10 мин)

Открыть [planttext.com](https://www.planttext.com), вставить, экспортировать PNG в `docs/uml/usecase.png`:

```plantuml
@startuml
left to right direction
skinparam packageStyle rectangle

actor "Водитель-\nэкспедитор" as Driver
actor "Менеджер" as Manager
actor "Курьер" as Courier

rectangle "Система курьерской доставки" {
  usecase "Авторизация" as UC_Auth
  usecase "Просмотр накладных" as UC_View
  usecase "Печать накладной" as UC_Print

  usecase "Ввод доставленных посылок" as UC_Driver_In
  usecase "Сверка возврата по QR" as UC_Driver_Return

  usecase "Приём посылок в доставку" as UC_Mgr_Accept
  usecase "Генерация QR-кодов" as UC_Mgr_QR
  usecase "Формирование накладной курьеру" as UC_Mgr_Build
  usecase "Регистрация возврата" as UC_Mgr_Return

  usecase "Отметка выдачи посылки" as UC_Cour_Mark
  usecase "Перенос даты доставки" as UC_Cour_Reschedule
  usecase "Сканирование QR посылки" as UC_Cour_Scan
}

Driver --> UC_Auth
Manager --> UC_Auth
Courier --> UC_Auth

Driver --> UC_View
Driver --> UC_Print
Driver --> UC_Driver_In
Driver --> UC_Driver_Return

Manager --> UC_View
Manager --> UC_Print
Manager --> UC_Mgr_Accept
Manager --> UC_Mgr_QR
Manager --> UC_Mgr_Build
Manager --> UC_Mgr_Return

Courier --> UC_View
Courier --> UC_Print
Courier --> UC_Cour_Mark
Courier --> UC_Cour_Reschedule
Courier --> UC_Cour_Scan

UC_Mgr_Accept ..> UC_Mgr_QR : <<include>>
UC_Cour_Scan ..> UC_Cour_Mark : <<include>>
@enduml
```

### 2.3 Activity Diagram (10 мин)

Минимум **две** диаграммы — самые важные сценарии.

**`docs/uml/activity_accept.png` — приём посылок менеджером:**

```plantuml
@startuml
start
:Менеджер открывает список\nпосылок со статусом 'in_office';
:Проверка по электронной накладной;
if (Все ли посылки на месте?) then (нет)
  :Отметить статус 'missing'\nдля недостающих;
  :Добавить в накладную 'missing';
endif
if (Есть ли ошибки в данных?) then (да)
  :Отредактировать отправителя/\nполучателя вручную;
endif
:Подтвердить список;
:Каждой посылке присвоить\ninternal_number = ДДММ-NNNNN;
:Установить status = 'ready',\nready_at = now();
:Открыть диалог генерации QR;
stop
@enduml
```

**`docs/uml/activity_build_waybill.png` — формирование накладной:**

```plantuml
@startuml
start
:Менеджер нажимает\n"Сформировать накладную на завтра";
if (Сейчас >= 17:00?) then (нет)
  :Показать ошибку:\n"Доступно только после 17:00";
  stop
endif
if (Есть посылки 'in_office'?) then (да)
  :Показать ошибку:\n"Сначала примите все посылки";
  stop
endif
:Выбрать до 5 посылок\n(status='failed', failed_attempts=1)\nORDER BY ready_at;
:Выбрать 25-30 посылок\n(status='ready') ORDER BY ready_at;
if (Всего < 1 посылки?) then (да)
  :Показать "Нет посылок";
  stop
endif
:Создать waybill\n(type='delivery_out', date=tomorrow);
:Вставить waybill_items;
:Обновить посылки:\nstatus='on_delivery',\ndelivery_date=tomorrow;
stop
@enduml
```

### 2.4 Class Diagram (10 мин)

`docs/uml/class.png`:

```plantuml
@startuml
hide circle
skinparam classAttributeIconSize 0

class User {
  +id : int
  +login : str
  +password : str
  +role : str
}

class Parcel {
  +id : int
  +track_number : str
  +internal_number : str
  +sender : str
  +receiver : str
  +status : str
  +accepted_at : datetime
  +ready_at : datetime
  +delivery_date : date
  +failed_attempts : int
  +created_at : datetime
}

class Waybill {
  +id : int
  +type : str
  +waybill_date : date
  +created_by : int
}

class WaybillItem {
  +waybill_id : int
  +parcel_id : int
}

User "1" --> "0..*" Waybill : создаёт
Waybill "1" *-- "0..*" WaybillItem
WaybillItem "0..*" --> "1" Parcel

note right of Parcel
  Статусы:
  in_office, ready, missing,
  on_delivery, delivered,
  failed, returned
end note

note right of Waybill
  Типы:
  delivery_in  — приём от водителя
  delivery_out — выдача курьеру
  return       — возврат на склад
  missing      — отсутствующие
end note
@enduml
```

### 2.5 Сохранение (5 мин)

- Все PNG — в `docs/uml/`.
- Исходники PlantUML — в `docs/uml/src/*.puml` (на случай правок).
- Документ требований — в `docs/module1/requirements.md`.

---

## 3. Модуль 2. Ядро приложения (≈ 2 ч 15 мин)

### 3.1 Структура файлов

```
app/
  __init__.py
  main.py                 # точка входа, запуск login_frame
  db.py                   # CONN_STR, get_connection()
  models.py               # CRUD-функции (parcels, waybills, users)
  printing.py             # обёртка над wx.html.HtmlEasyPrinting
  qr_utils.py             # модуль 3
  ui/
    __init__.py
    login_frame.py
    driver_frame.py
    manager_frame.py
    courier_frame.py
    common.py             # ResultGrid (взять из Laba_22.py)
schema.sql
requirements.txt
README.md
docs/
  uml/                    # PNG + .puml
  module1/requirements.md
  module5/manual.md
qr_in/                    # источник QR для сканирования
qr_out/                   # выгрузка сгенерированных QR
```

### 3.2 База данных (20 мин) — `schema.sql`

```sql
DROP TABLE IF EXISTS waybill_items, waybills, parcels, users CASCADE;

CREATE TABLE users (
    id       SERIAL PRIMARY KEY,
    login    TEXT UNIQUE NOT NULL,
    password TEXT NOT NULL,
    role     TEXT NOT NULL CHECK (role IN ('driver','manager','courier'))
);

CREATE TABLE parcels (
    id              SERIAL PRIMARY KEY,
    track_number    TEXT UNIQUE NOT NULL,
    internal_number TEXT UNIQUE,
    sender          TEXT NOT NULL,
    receiver        TEXT NOT NULL,
    status          TEXT NOT NULL,
    accepted_at     TIMESTAMP,
    ready_at        TIMESTAMP,
    delivery_date   DATE,
    failed_attempts INT DEFAULT 0,
    created_at      TIMESTAMP DEFAULT now()
);

CREATE TABLE waybills (
    id           SERIAL PRIMARY KEY,
    type         TEXT NOT NULL,
    waybill_date DATE NOT NULL DEFAULT current_date,
    created_by   INT REFERENCES users(id)
);

CREATE TABLE waybill_items (
    waybill_id INT REFERENCES waybills(id) ON DELETE CASCADE,
    parcel_id  INT REFERENCES parcels(id),
    PRIMARY KEY (waybill_id, parcel_id)
);

INSERT INTO users(login, password, role) VALUES
    ('driver',  '1', 'driver'),
    ('manager', '1', 'manager'),
    ('courier', '1', 'courier');
```

Запуск: `psql -U postgres -f schema.sql`.

### 3.3 `app/db.py`

```python
import psycopg2
from psycopg2.extras import RealDictCursor

CONN_STR = (
    "host='localhost' dbname='postgres' "
    "user='postgres' password='1933'"
)


def get_connection():
    return psycopg2.connect(CONN_STR)


def query(sql, params=None):
    with get_connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(sql, params or ())
        if cur.description:
            return cur.fetchall()
        return []
```

### 3.4 Авторизация (`app/ui/login_frame.py`, 15 мин)

```python
import wx
from app.db import query
from app.ui.driver_frame import DriverFrame
from app.ui.manager_frame import ManagerFrame
from app.ui.courier_frame import CourierFrame


class LoginFrame(wx.Frame):
    def __init__(self):
        super().__init__(None, title="Вход", size=(320, 200))
        panel = wx.Panel(self)
        vbox = wx.BoxSizer(wx.VERTICAL)
        self.login = wx.TextCtrl(panel)
        self.pwd = wx.TextCtrl(panel, style=wx.TE_PASSWORD)
        btn = wx.Button(panel, label="Войти")
        btn.Bind(wx.EVT_BUTTON, self.on_login)
        for label, ctrl in (("Логин:", self.login), ("Пароль:", self.pwd)):
            vbox.Add(wx.StaticText(panel, label=label), 0, wx.ALL, 5)
            vbox.Add(ctrl, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)
        vbox.Add(btn, 0, wx.ALL | wx.CENTER, 10)
        panel.SetSizer(vbox)
        self.Centre()

    def on_login(self, _):
        rows = query(
            "SELECT id, role FROM users WHERE login=%s AND password=%s",
            (self.login.GetValue(), self.pwd.GetValue()),
        )
        if not rows:
            wx.MessageBox("Неверные данные", "Ошибка", wx.ICON_ERROR)
            return
        role = rows[0]["role"]
        user_id = rows[0]["id"]
        frames = {
            "driver": DriverFrame,
            "manager": ManagerFrame,
            "courier": CourierFrame,
        }
        frames[role](user_id).Show()
        self.Destroy()
```

### 3.5 Экран водителя (`driver_frame.py`, 20 мин)

`wx.Notebook` с тремя вкладками:

1. **Накладные на доставку** — `wx.DatePickerCtrl` фильтр + таблица + «Печать».
2. **Накладные на возврат** — то же, тип `'return'`.
3. **Ввод посылок** — редактируемый `wx.grid.Grid`:
   - столбцы: «Трек», «Отправитель», «Получатель»;
   - кнопка «+ строка»;
   - кнопка «Подтвердить» → валидация регуляркой `^RU-\d{2}-\d{9}$`, `INSERT` в одной транзакции:
     ```python
     INSERT INTO parcels(track_number, sender, receiver, status, accepted_at)
     VALUES (%s, %s, %s, 'in_office', now())
     ```

### 3.6 Экран менеджера (`manager_frame.py`, 35 мин)

Четыре вкладки:

1. **Накладные** (просмотр + печать, фильтр по дате).
2. **Приём посылок:**
   - таблица `SELECT * FROM parcels WHERE status='in_office'`;
   - редактирование sender/receiver;
   - «Подтвердить» — присвоить `internal_number`, статус, ready_at:
     ```python
     SELECT COALESCE(MAX(SUBSTRING(internal_number FROM 6)::int), 0) + 1
     FROM parcels
     WHERE internal_number LIKE TO_CHAR(now(), 'DDMM') || '-%'
     ```
     Затем `UPDATE … SET internal_number = TO_CHAR(now(),'DDMM') || '-' || lpad(n::text,5,'0'), status='ready', ready_at=now()`.
   - «Посылка отсутствует» — `status='missing'`, добавить в накладную `'missing'`.
3. **Формирование накладной на завтра** — кнопка с проверками:
   ```python
   if datetime.now().hour < 17:
       wx.MessageBox("Доступно только после 17:00")
       return
   if query("SELECT COUNT(*) AS n FROM parcels WHERE status='in_office'")[0]["n"]:
       wx.MessageBox("Есть необработанные посылки")
       return
   ```
   Затем:
   ```sql
   (SELECT id FROM parcels
    WHERE status='failed' AND failed_attempts=1
    ORDER BY ready_at LIMIT 5)
   UNION ALL
   (SELECT id FROM parcels
    WHERE status='ready'
    ORDER BY ready_at LIMIT 25);
   ```
   Создать `waybill(type='delivery_out', waybill_date=tomorrow)`, заполнить `waybill_items`, `UPDATE parcels SET status='on_delivery', delivery_date=tomorrow`.
4. **Возврат на склад** (модуль 3) — сканирование QR, формирование `waybill('return')`.

### 3.7 Экран курьера (`courier_frame.py`, 25 мин)

Две вкладки:

1. **Накладная на сегодня** — `SELECT … WHERE delivery_date = current_date`, если пусто — последняя по `waybill_date DESC`. Фильтр по дате, «Печать».
2. **Отметка выдачи** — выбор строки + три кнопки:
   - **Доставлено** → `UPDATE parcels SET status='delivered' WHERE id=%s`.
   - **Не доставлено** →
     ```sql
     UPDATE parcels
     SET failed_attempts = failed_attempts + 1,
         status = 'failed',
         ready_at = CASE WHEN failed_attempts + 1 >= 2 THEN now() ELSE ready_at END
     WHERE id=%s
     ```
   - **Перенести дату** → `wx.DatePickerCtrl` → `UPDATE parcels SET delivery_date=%s WHERE id=%s`.
3. (Модуль 3) **Сканировать QR** — `wx.FileDialog`, распознать → найти посылку → открыть форму отметки.

### 3.8 Печать (`printing.py`, 10 мин)

```python
import wx
import wx.html


def print_html(parent, html):
    printer = wx.html.HtmlEasyPrinting("Накладная", parent)
    printer.PreviewText(html)
```

Генерация HTML — простая таблица:

```python
def waybill_html(rows, title):
    head = f"<h2>{title}</h2><table border=1 cellpadding=4>"
    head += "<tr><th>№</th><th>Трек</th><th>Внутренний</th><th>Получатель</th></tr>"
    body = "".join(
        f"<tr><td>{i+1}</td><td>{r['track_number']}</td>"
        f"<td>{r['internal_number'] or ''}</td><td>{r['receiver']}</td></tr>"
        for i, r in enumerate(rows)
    )
    return head + body + "</table>"
```

### 3.9 `app/main.py`

```python
import wx
from app.ui.login_frame import LoginFrame


def main():
    app = wx.App(False)
    LoginFrame().Show()
    app.MainLoop()


if __name__ == "__main__":
    main()
```


---

## 4. Модуль 3. QR-коды (≈ 1 час)

### 4.1 `app/qr_utils.py` (15 мин)

```python
import os
import cv2
import qrcode
from pyzbar.pyzbar import decode

IMAGE_EXT = ('.png', '.jpg', '.jpeg', '.tiff')


def generate_qr(text, out_path):
    img = qrcode.make(text)
    img.save(out_path)


def scan_directory(path):
    results = []
    for name in os.listdir(path):
        if not name.lower().endswith(IMAGE_EXT):
            continue
        img = cv2.imread(os.path.join(path, name))
        if img is None:
            continue
        for code in decode(img):
            results.append(code.data.decode('utf-8'))
    return results


def scan_file(path):
    img = cv2.imread(path)
    if img is None:
        return []
    return [c.data.decode('utf-8') for c in decode(img)]
```

В QR кодируем `track_number` (он уникален, по нему находим посылку).

### 4.2 Менеджер — генерация QR (15 мин)

После приёмки открыть диалог с двумя кнопками:
- «Выгрузить в папку» (`wx.DirDialog`) — на каждую посылку из последнего accepted-батча:
  ```python
  generate_qr(p['track_number'], f"{dir_path}/{p['track_number']}.png")
  ```
- «Печать» — собрать HTML с тегами `<img>` на сохранённые PNG, передать в `print_html`.

### 4.3 Менеджер — регистрация возврата (10 мин)

`wx.DirDialog` → `scan_directory` → `SELECT * FROM parcels WHERE track_number = ANY(%s)` → создать `waybill(type='return')` + `waybill_items` → `UPDATE parcels SET status='returned'`.

### 4.4 Водитель — сверка возврата по QR (10 мин)

Аналогично, но дополнительно:
- если есть накладная `return` на сегодня — сравнить со списком QR;
- подсветить расхождения (`grid.SetCellBackgroundColour(row, col, wx.RED)` для лишних, `wx.YELLOW` для недостающих);
- после подтверждения — `UPDATE parcels SET status='returned'`.

### 4.5 Курьер — фото QR (10 мин)

```python
with wx.FileDialog(self, "Выбрать фото QR",
                   wildcard="Images|*.png;*.jpg;*.jpeg;*.tiff") as dlg:
    if dlg.ShowModal() != wx.ID_OK:
        return
    codes = scan_file(dlg.GetPath())
```

Найти посылку по коду → открыть форму «Отметка выдачи» с предзаполненными полями.


---

## 5. Модуль 5. Документация (≈ 25 мин)

Один файл `docs/module5/manual.md`.

### 5.1 Протокол верификации (10 мин)

Таблица из 3 столбцов:

| Требование | Способ проверки | Результат |
|---|---|---|
| Авторизация по логину/паролю | Войти под каждой из трёх ролей | OK |
| Ввод посылок с валидацией трек-номера | Ввести `RU-77-123456789` и `BAD-CODE` | OK |
| Присвоение внутреннего номера ДДММ-NNNNN | Принять посылку, проверить формат | OK |
| Блокировка накладной до 17:00 | Нажать кнопку до 17:00 — должна быть ошибка | OK |
| Блокировка при наличии in_office | То же, но с непринятой посылкой | OK |
| FIFO по ready_at: 5 failed + 25 ready | Подготовить тестовые данные, сформировать накладную | OK |
| Печать через системный диалог | Нажать «Печать» в любой накладной | OK |
| Генерация QR в указанную папку | Принять посылку, сохранить QR | OK |
| Распознавание QR из папки | Положить PNG в `qr_in/`, нажать «Сканировать» | OK |
| Смена статуса на 'returned' после сверки | Полный цикл возврата | OK |

10–12 строк достаточно.

### 5.2 Краткая инструкция (15 мин)

```markdown
# Инструкция пользователя

## Запуск
1. `pip install -r requirements.txt`
2. `psql -U postgres -f schema.sql`
3. `python -m app.main`

## Учётные записи
| Роль | Логин | Пароль |
|---|---|---|
| Водитель | driver | 1 |
| Менеджер | manager | 1 |
| Курьер | courier | 1 |

## Сценарий «полный круг»
1. **Водитель** входит → вкладка «Ввод посылок» → добавляет строки → «Подтвердить».
2. **Менеджер** входит → «Приём посылок» → подтверждает → откроется диалог QR → «Выгрузить в папку».
3. **Менеджер** после 17:00 → «Сформировать накладную на завтра».
4. **Курьер** входит на следующий день → «Накладная на сегодня» → отмечает «Доставлено».
5. Для возврата: курьер дважды отметит «Не доставлено» → посылка попадёт в `failed` → менеджер на вкладке «Возврат» отсканирует QR → водитель сверит и подтвердит.
```

Со скриншотами окон. Цель — 5 минут для незнакомого эксперта.

---

## 6. Git — один коммит в самом конце

Коммитить по ходу работы **не нужно**. Достаточно одного push'а в самом конце экзамена.

### Как получить репозиторий (по инструкции экзамена)

На экзамене выдают **бумажку** с двумя вещами:
1. Данные для подключения к PostgreSQL (host, login, password).
2. Ссылку для клонирования git-репозитория (формата `https://<хост>/<кто-то>/<репо>.git` с логином/паролем внутри либо рядом).

Действия:

1. Открыть **VS Code** → `Ctrl+Shift+P` → **«Git: Clone»** (либо File → New Window → в стартовом экране кнопка «Clone Git Repository»).
2. Вставить выданную ссылку, выбрать папку, куда клонировать.
3. VS Code создаст папку с репозиторием — **все файлы проекта (код, `schema.sql`, `docs/`, `README.md`) кладём прямо туда**.

### Финальный пуш (в конце экзамена)

В терминале VS Code (`Ctrl+\`` или Terminal → New Terminal), находясь в папке репозитория:

```bash
black app/
git add .
git commit -m "выполнено"
git push
```

> Если Git попросит логин/пароль — берём с той же бумажки.
> Если будет ошибка `Author identity unknown` — выполнить один раз:
> ```bash
> git config user.email "you@example.com"
> git config user.name "Your Name"
> ```
> и повторить `git commit`.

---

## 7. Чек-лист «как не потерять баллы»

- [ ] Регулярка трек-номера: `^RU-\d{2}-\d{9}$`.
- [ ] Внутренний номер именно `ДДММ-NNNNN`, сброс счётчика 1-го числа.
- [ ] Кнопка формирования накладной **блокируется** до 17:00 и при наличии `in_office`.
- [ ] FIFO именно по `ready_at`, **не** по `created_at`.
- [ ] 5 «провалившихся» + 25 «готовых» = 30.
- [ ] При втором `failed` обновляется `ready_at`.
- [ ] Печать вызывает **системный диалог** (`wx.html.HtmlEasyPrinting.PreviewText` → есть кнопка Print).
- [ ] Без авторизации ни одно функциональное окно не открывается.
- [ ] Прогнан `black app/` — форматирование под PEP8 применено.
- [ ] **Никаких комментариев в коде.**
- [ ] В самом конце: `git add . && git commit -m "выполнено" && git push` (один раз).
- [ ] QR-файлы названы по `track_number`.
- [ ] UML экспортирован из planttext.com и лежит в `docs/uml/*.png`, исходники — в `docs/uml/src/*.puml`.
- [ ] README обновлён: учётки, команда запуска, путь к `schema.sql`.

---

## 8. Поправки под «свой» вариант

Реальный экзаменационный вариант почти наверняка отличается. Каркас (авторизация → роутинг по роли → `wx.Notebook` со вкладками + общий ResultGrid + общий printer + QR-утилиты) остаётся. Меняется только содержимое:

| Что изменится в задании | Где править |
|---|---|
| Роли пользователей | `users.role` CHECK + словарь `frames` в `login_frame.py` + добавить новый фрейм |
| Статусы предметной области | константы статусов + DDL `schema.sql` |
| Формат номера (заказа/документа/etc.) | регулярка валидации + SQL генерации номера |
| Правила формирования накладной/списка | SQL в методе `build_*` соответствующего фрейма |
| Доп. сущности (склады, маршруты, клиенты) | новые таблицы + новая вкладка |
| Другая ML-задача (Модуль 4) | `app/ml.py`, кнопка «Обучить / Предсказать» на нужном экране; `scikit-learn` + готовый CSV |
| Другой формат QR-данных | поменять текст в `generate_qr(text, ...)` и парсинг после `scan_*` |

**Совет исполнителю:** перед началом работы прочитай свой вариант, выпиши на бумагу:
1. Список ролей.
2. Список сущностей (станут таблицами).
3. Список статусов жизненного цикла главной сущности.
4. Список функций по каждой роли (станут вкладками).
5. Все «магические» бизнес-правила (форматы номеров, времена, лимиты).

После этого этот план превращается в чёткое ТЗ: проходишь по разделам 2–5, подставляя свои названия.
