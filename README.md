# План выполнения демо-экзамена (КОД 1.1, ориентир — Вариант №1)

> Лимит времени: **5 часов**.
> Стек подобран под примеры из репо (`laba_21.py`, `Laba_22.py`): **Python 3.10+, wxPython, psycopg2 (PostgreSQL)**.
> Для модуля 3: **qrcode**, **pyzbar**, **opencv-python**, **Pillow**.
> Печать — стандартный диалог Windows через `wx.PrintDialog` / `wx.html.HtmlEasyPrinting`.
>
> **ВАЖНО:** план рассчитан на Вариант №1 (курьерская доставка). Реальный вариант на экзамене будет отличаться (другая предметная область, другие роли, другие статусы), поэтому архитектура ниже сознательно «универсальная»: меняются только названия таблиц/статусов/экранов, каркас остаётся.

---

## 0. Подготовка окружения (≈ 10 мин, делается заранее, ДО экзамена)

На рабочей машине должно быть установлено:

```
python -m venv venv
venv\Scripts\activate
pip install wxPython psycopg2-binary qrcode[pil] pyzbar opencv-python Pillow reportlab
```

Дополнительно:

- PostgreSQL установлен, пользователь `postgres / 1933` (как в примерах), либо подправить `CONN_STR`.
- На Windows для `pyzbar` нужен `zbar` (он ставится вместе с пакетом, но иногда требуется vcredist).
- Создать пустой git-репозиторий и сделать первый коммит **до** старта таймера.
- Подготовить шаблоны: пустой `КР`-шаблон в Word с разделами «Бизнес-требования / Use Case / Activity / Class Diagram», чтобы не верстать с нуля. См. `КР1_РПР_Ипатова_Васлиса_151415_КОНЕЦ (3).docx` и `КР2 РПР Ипатова Василиса 151415 (1).docx`.

---

## 1. Тайминг (общая раскладка 5 часов)

| Блок | Время | Что делаем |
|---|---|---|
| Модуль 1 — проектирование | 45 мин | Бизнес-требования, Use Case, Activity, Class Diagram |
| Модуль 2 — ядро приложения | 2 ч 15 мин | БД + авторизация + 3 экрана (водитель / менеджер / курьер) |
| Модуль 3 — QR / CV | 1 ч | Генерация и распознавание QR, привязка к функциям |
| Модуль 5 — документация | 25 мин | Протокол верификации + краткая инструкция |
| Резерв / git push / печать | 35 мин | Финальная проверка, коммиты, печать |

Если на экзамене дадут **Модуль 4 (ML)** — снимаем 20–25 мин с резерва и 10 мин с QR, делаем самую простую модель (например `sklearn` для прогноза/классификации, готовый датасет).

---

## 2. Модуль 1. Проектирование (≈ 45 мин)

Заполняем Word-шаблон, скриншоты диаграмм рисуем в **draw.io / Visio** (как в КР1/КР2).

**2.1 Бизнес-требования** (10 мин) — 5–7 пунктов:
1. Назначение: автоматизация приёмки/выдачи/возврата посылок локального офиса.
2. Пользователи: водитель-экспедитор, менеджер, курьер.
3. Ключевые бизнес-правила:
   - формат трек-номера `RU-NN-NNNNNNNNN`;
   - формат внутреннего номера `ДДММ-NNNNN`, счётчик сбрасывается 1-го числа;
   - FIFO для накладной на доставку (5 «провалившихся» + 25 «подготовленных»);
   - перенос даты — вручную; 2 неудачные доставки → возврат на склад; >14 дней → возврат отправителю;
   - формирование накладной разрешено только после 17:00 и при отсутствии посылок в статусе «доставлена в локальный офис».
4. НФТ: десктоп-приложение, авторизация, БД PostgreSQL, печать.

**2.2 Use Case** (10 мин) — три актёра, по 3–4 use-case на каждого, общие «Авторизация» и «Печать накладной».

**2.3 Activity Diagram** (10 мин) — рисуем **минимум 2** ключевых сценария:
- «Приём посылок менеджером» (с тремя ветками: ок / правка / отсутствует);
- «Формирование накладной на доставку» (с проверкой времени и пустоты входящих).

**2.4 Class Diagram** (10 мин) — основные классы:

```
User (id, login, password_hash, role)
Parcel (id, track_number, internal_number, sender, receiver,
        status, accepted_at, ready_at, delivery_date,
        failed_attempts, created_at)
Waybill (id, type, date, created_by)
WaybillItem (waybill_id, parcel_id)
```

Легенда: прямоугольник = сущность БД, стрелка = FK, ромб = агрегация.

**2.5 Сохранение** (5 мин) — экспорт в PDF, кладём рядом с проектом в `docs/module1/`.

---

## 3. Модуль 2. Ядро приложения (≈ 2 ч 15 мин)

### 3.1 Структура файлов

```
app/
  main.py                 # точка входа, авторизация, роутинг по ролям
  db.py                   # get_connection(), init_schema()
  models.py               # CRUD-функции по таблицам
  printing.py             # обёртка над wx.html.HtmlEasyPrinting
  ui/
    login_frame.py
    driver_frame.py       # экран водителя
    manager_frame.py      # экран менеджера
    courier_frame.py      # экран курьера
    common.py             # ResultGrid (как в Laba_22.py)
schema.sql                # DDL + seed-пользователи
requirements.txt
README.md
```

### 3.2 База данных (20 мин) — `schema.sql`

Минимальный набор таблиц:

```sql
CREATE TABLE users (
    id           SERIAL PRIMARY KEY,
    login        TEXT UNIQUE NOT NULL,
    password     TEXT NOT NULL,
    role         TEXT NOT NULL CHECK (role IN ('driver','manager','courier'))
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
    id          SERIAL PRIMARY KEY,
    type        TEXT NOT NULL,         -- 'delivery_in','delivery_out','return','missing'
    waybill_date DATE NOT NULL DEFAULT current_date,
    created_by  INT REFERENCES users(id)
);

CREATE TABLE waybill_items (
    waybill_id INT REFERENCES waybills(id) ON DELETE CASCADE,
    parcel_id  INT REFERENCES parcels(id),
    PRIMARY KEY (waybill_id, parcel_id)
);

INSERT INTO users(login,password,role) VALUES
    ('driver','1','driver'),
    ('manager','1','manager'),
    ('courier','1','courier');
```

Статусы посылок (строки, чтобы не плодить enum):
`'in_office'`, `'ready'`, `'missing'`, `'on_delivery'`, `'delivered'`, `'failed'`, `'returned'`.

Подключение по образцу из `laba_21.py`:

```python
CONN_STR = "host='localhost' dbname='postgres' user='postgres' password='1933'"
```

### 3.3 Авторизация и роутинг (15 мин)

`login_frame.py`:
- два поля + кнопка;
- запрос `SELECT role FROM users WHERE login=%s AND password=%s`;
- по `role` открываем соответствующий `Frame`, окно логина закрываем.

### 3.4 Экран водителя (20 мин)

Вкладки в `wx.Notebook`:
1. **Накладные на доставку** — таблица + фильтр по дате (`wx.DatePickerCtrl`) + кнопка «Печать».
2. **Накладные на возврат** — то же самое, тип `return`.
3. **Ввод посылок** — `wx.Grid` со столбцами «Трек», «Отправитель», «Получатель», кнопка «+ строка», кнопка «Подтвердить»:
   - валидация трек-номера регуляркой `^RU-\d{2}-\d{9}$`;
   - на подтверждении — `INSERT` в `parcels` со статусом `'in_office'`, всё одной транзакцией.

### 3.5 Экран менеджера (35 мин)

1. **Просмотр накладных** (доставка/возврат) — копия из водителя.
2. **Приём посылок** — таблица посылок со статусом `'in_office'`:
   - режим редактирования (отправитель/получатель);
   - кнопка «Подтвердить» — присваивает `internal_number = DDMM-NNNNN`
     (счётчик берём как `COUNT(*) WHERE date_trunc('month', ready_at)=date_trunc('month', now()) + 1`),
     ставит статус `'ready'`, проставляет `ready_at = now()`;
   - кнопка «Посылка отсутствует» — статус `'missing'` + автоматически добавляется в накладную `missing`.
3. **Формирование накладной на доставку** — кнопка «Сформировать на завтра»:
   - проверка `datetime.now().hour >= 17`;
   - проверка `SELECT count(*) FROM parcels WHERE status='in_office'` == 0;
   - запрос: 5 шт. с `status='failed' AND failed_attempts=1` ORDER BY ready_at, далее 25 шт. с `status='ready'` ORDER BY ready_at;
   - создаём `waybill(type='delivery_out', date=tomorrow)` и `waybill_items`, статус посылок → `'on_delivery'`, `delivery_date = tomorrow`.

### 3.6 Экран курьера (25 мин)

1. **Накладная на сегодня** — `SELECT … WHERE delivery_date = current_date`,
   при отсутствии — последняя по дате.
2. **Отметка выдачи** — выбор строки в таблице + три кнопки:
   - «Доставлено» → `status='delivered'`;
   - «Не доставлено» → `failed_attempts += 1`, `status='failed'`;
     если `failed_attempts >= 2` → `ready_at = now()` (как сказано в задании);
   - «Перенести дату» — `wx.DatePickerCtrl` + сохранение `delivery_date`.

### 3.7 Печать (10 мин)

Делаем общий хелпер:

```python
def print_html(parent, html):
    printer = wx.html.HtmlEasyPrinting(parentWindow=parent)
    printer.PreviewText(html)
```

Накладные генерируем как простой HTML-таблицей (без CSS-извращений).

> На этом этапе **делаем первый push в git** (Модуль 2 уже зачтётся, если что).

---

## 4. Модуль 3. QR-коды (≈ 1 час)

Создаём папки `qr_in/` (источник) и `qr_out/` (выгрузка).

### 4.1 Утилиты `qr_utils.py` (15 мин)

```python
import os
import cv2
import qrcode
from pyzbar.pyzbar import decode


def generate_qr(text, out_path):
    img = qrcode.make(text)
    img.save(out_path)


def scan_directory(path):
    results = []
    for name in os.listdir(path):
        if not name.lower().endswith(('.png', '.jpg', '.jpeg', '.tiff')):
            continue
        img = cv2.imread(os.path.join(path, name))
        for code in decode(img):
            results.append(code.data.decode('utf-8'))
    return results
```

В QR кодируем `track_number` (самый простой и уникальный идентификатор).

### 4.2 Менеджер — генерация QR (15 мин)

После приёмки посылок открывается диалог:
- `wx.DirPickerCtrl` — куда сохранять;
- кнопка «Выгрузить в папку» — для каждой посылки `generate_qr(track_number, f"{dir}/{track_number}.png")`;
- кнопка «Печать» — кладём все QR в HTML и шлём в `HtmlEasyPrinting`.

### 4.3 Менеджер — приём посылок на возврат (10 мин)

- `wx.DirPickerCtrl` для папки с QR;
- кнопка «Сканировать» → получаем список трек-номеров;
- по ним вытаскиваем посылки → собираем `waybill(type='return')`;
- статус посылок → `'returned'`.

### 4.4 Водитель — сверка возврата (10 мин)

То же сканирование, плюс сравнение с уже существующей накладной `return`:
- если QR-нет в накладной — подсветить строку `wx.RED`;
- если в накладной есть, но QR не найден — подсветить другим цветом;
- после подтверждения — статус `'returned'`.

### 4.5 Курьер — фото QR (10 мин)

- кнопка «Загрузить фото QR» (`wx.FileDialog`);
- распознаём → находим посылку → открываем форму «Отметка выдачи» с предзаполненными данными.

---

## 5. Модуль 5. Документация (≈ 25 мин)

Делаем **один** короткий `docs/manual.md` (или `.docx`) c разделами:

### 5.1 Протокол верификации (10 мин)

Таблица из 3 столбцов: «Требование (из Модуля 1)» / «Способ проверки» / «Результат (OK / Не OK)».
Пишем 10–12 строк по основным требованиям. Все — OK.

### 5.2 Краткая инструкция пользователя (15 мин)

Структура:

1. **Запуск:**
   - установить зависимости: `pip install -r requirements.txt`;
   - создать БД: `psql -U postgres -f schema.sql`;
   - запустить: `python -m app.main`.
2. **Учётные записи для проверки:**
   - водитель: `driver / 1`;
   - менеджер: `manager / 1`;
   - курьер: `courier / 1`.
3. **Сценарий «полный круг»:** что нажимать водителю → менеджеру → курьеру, чтобы посылка прошла путь от приёмки до выдачи (5–7 шагов, со скриншотами окон).

Цель раздела — чтобы незнакомый эксперт за 5 минут смог проверить работу.

---

## 6. Git (в течение всех 5 часов)

Коммитим после каждого модуля:

```
git add . && git commit -m "module 1: design docs"
git add . && git commit -m "module 2: db + auth + driver"
git add . && git commit -m "module 2: manager + courier + printing"
git add . && git commit -m "module 3: qr generate + scan"
git add . && git commit -m "module 5: docs"
git push -u origin main
```

---

## 7. Чек-лист «как не потерять баллы»

- [ ] Регулярка трек-номера: `^RU-\d{2}-\d{9}$`.
- [ ] Формат внутреннего номера именно `ДДММ-NNNNN` со сбросом счётчика 1-го числа.
- [ ] Кнопка формирования накладной **блокируется** до 17:00 и при наличии посылок `in_office`.
- [ ] FIFO именно по дате присвоения статуса `'ready'` (`ready_at`), а **не** по `created_at`.
- [ ] 5 «провалившихся» + 25 «готовых» = 30 в накладной.
- [ ] При втором `failed` — обновляется `ready_at` (по заданию это «дата доставки экспедитором»).
- [ ] Печать вызывает **системный диалог печати**, а не молча сохраняет PDF.
- [ ] Авторизация: без логина — окон роли не видно (логин-фрейм закрывает приложение по Cancel).
- [ ] PEP8: 4 пробела, длина строки ≤ 99, импорты вверху, имена snake_case.
  Перед сдачей прогнать `python -m pyflakes app/` или `flake8 app/`.
- [ ] Никаких комментариев в коде (по требованию команды).
- [ ] Все QR-файлы именуются по трек-номеру.
- [ ] README обновлён, в нём учётки и команда запуска.

---

## 8. Поправки под «свой» вариант

Реальный вариант почти наверняка отличается. Что менять и где:

| Что изменится в задании | Где править |
|---|---|
| Роли пользователей | `users.role` CHECK + `main.py` роутинг + соответствующие фреймы |
| Статусы предметной области | словарь статусов + миграция в `schema.sql` |
| Формат номера (например, заказа вместо посылки) | регулярка валидации + функция генерации внутреннего номера |
| Правила формирования накладной | SQL в методе `build_delivery_waybill` менеджера |
| Доп. сущности (например, склады, маршруты) | новые таблицы + одна вкладка в нужном фрейме |
| Другая ML-задача (Модуль 4) | отдельный файл `ml.py`, кнопка «Обучить / Предсказать» на экране менеджера; `sklearn` + готовый CSV |

Каркас (auth → роутинг по роли → notebook с CRUD-вкладками + общий ResultGrid + общий printer + QR-утилиты) остаётся без изменений — переписать нужно только содержимое вкладок и SQL.
