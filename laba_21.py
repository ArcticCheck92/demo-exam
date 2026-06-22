import psycopg2
from psycopg2.extras import RealDictCursor

CONN_STR = (
    "host='localhost' "
    "dbname='postgres' "
    "user='postgres' "
    "password='1933'"
)


def get_connection():
    return psycopg2.connect(CONN_STR)


def print_rows(rows):
    if not rows:
        print("Нет данных.")
        return

    # Приводим RealDictRow -> dict
    rows = [dict(r) for r in rows]

    # 1) Результаты search_data: id, name, details
    if {"id", "name", "details"} <= rows[0].keys():
        for r in rows:
            print(f"[{r['id']}] {r['name']}")
            print(f"    {r['details']}")
            print("-" * 60)
        return

    # 2) concat_data: id, name, full_info
    if {"id", "name", "full_info"} <= rows[0].keys():
        for r in rows:
            print(f"[{r['id']}] {r['name']}")
            print(f"    {r['full_info']}")
            print("-" * 60)
        return

    # 3) get_share: category, count_val, total, percent
    if {"category", "count_val", "total", "percent"} <= rows[0].keys():
        for r in rows:
            print(f"{r['category']}: {r['count_val']} из {r['total']} ({r['percent']}%)")
        return

    # 4) get_statistics: metric, value
    if {"metric", "value"} <= rows[0].keys():
        for r in rows:
            print(f"{r['metric']}: {r['value']}")
        return

    if 'child_id' in rows[0] and 'full_name' in rows[0] and 'transfer_count' in rows[0]:
        print("ДЕТИ С ПЕРЕВОДАМИ")
        print("-" * 70)
        for r in rows:
            print(f" ID: {r['child_id']:<4} │ {r['full_name']}")
            print(f"    Школа {r['school_number']}, {r['class_number']} класс")
            print(f"    {r['address']}")
            if r['home_phone']:
                print(f"    {r['home_phone']}")
            print(f"    Переводов: {r['transfer_count']}")
            print("-" * 70)
        return


    print(" ДАННЫЕ ТАБЛИЦЫ")
    print("-" * 70)
    for r in rows:
        print(f" Запись #{list(r.values())[0] if r else 'N/A'}")
        max_key_len = max(len(str(k)) for k in r.keys())
        for key, value in r.items():
            key_str = str(key).replace('_', ' ').title()
            print(f"   {key_str:<{max_key_len + 2}}: {value}")
        print("-" * 70)


def show_all_teachers_cli():

    print("** Все учителя **")
    with get_connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("SELECT * FROM teachers ORDER BY full_name;")
        rows = cur.fetchall()

        if not rows:
            print("Нет учителей.")
            return

        formatted_rows = []
        for row in rows:
            row_dict = dict(row)
            teacher_id = row_dict.get('id') or row_dict.get('teacher_id')
            teacher_name = row_dict.get('full_name', 'Неизвестно')

            details_parts = []
            if 'birth_date' in row_dict:
                details_parts.append(f"Дата рождения: {row_dict['birth_date']}")
            details_parts.append("Учитель")

            formatted_rows.append({
                'id': teacher_id,
                'name': teacher_name,
                'details': ', '.join(details_parts)
            })

        print_rows(formatted_rows)


def show_all_children_cli():
    print("** Все дети **")
    with get_connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("SELECT * FROM children ORDER BY full_name;")
        rows = cur.fetchall()

        if not rows:
            print("Нет детей.")
            return

        formatted_rows = []
        for row in rows:
            row_dict = dict(row)
            child_id = row_dict.get('id') or row_dict.get('child_id')
            child_name = row_dict.get('full_name', 'Неизвестно')


            details_parts = []
            if 'school_number' in row_dict:
                details_parts.append(f"Школа: {row_dict['school_number']}")
            if 'class_number' in row_dict:
                details_parts.append(f"Класс: {row_dict['class_number']}")
            if 'current_club_id' in row_dict and row_dict['current_club_id']:
                details_parts.append(f"Клуб ID: {row_dict['current_club_id']}")

            details = ', '.join(details_parts) or 'Ребёнок'
            formatted_rows.append({
                'id': child_id,
                'name': child_name,
                'details': details
            })

        print_rows(formatted_rows)

def show_all_clubs_cli():

    print("** Все клубы **")
    with get_connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("""
            SELECT 
                club_id as id,
                club_name as name,
                'Учитель ID: ' || teacher_id || 
                COALESCE(', С ' || start_date, '') || 
                COALESCE(', До: ' || end_date, '') as details
            FROM clubs 
            ORDER BY club_name;
        """)
        rows = cur.fetchall()
        print_rows(rows)

def show_all_children_groups_cli():

    print("** Все группы детей **")
    with get_connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("""
            SELECT 
                group_id as id,
                group_name as name,
                'Клуб ID: ' || club_id as details
            FROM children_groups 
            ORDER BY club_id, group_name;
        """)
        rows = cur.fetchall()
        print_rows(rows)


def show_views_cli():
    views = [
        "v_primary_students_with_transfers",
        "view_active_clubs_detail",
        "view_all_participants",
        "view_children_multiple_transfers",
        "view_club_statistics",
        "view_club_transfers_history",
        "view_high_school_club_members",
        "view_monthly_enrollment",
        "view_popular_specializations",
        "view_school_distribution",
        "view_teachers_by_age_group",
        "view_teachers_with_clubs"
    ]

    print("** Все виды (Views) **")
    with get_connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        for view_name in views:
            print(f"\n {view_name.replace('v_', '').replace('view_', '').upper()}")
            print("-" * 50)
            try:
                cur.execute(f"SELECT * FROM {view_name} LIMIT 5;")
                rows = cur.fetchall()
                print_rows(rows)
            except Exception as e:
                print(f"(ошибка: {e})")


def show_all_views_menu_cli():
    views = {
        "1": ("v_primary_students_with_transfers", "Начальная школа с переводами"),
        "2": ("view_active_clubs_detail", "Активные клубы (детали)"),
        "3": ("view_all_participants", "Все участники"),
        "4": ("view_children_multiple_transfers", "Дети с множественными переводами"),
        "5": ("view_club_statistics", "Статистика клубов"),
        "6": ("view_club_transfers_history", "История переводов клубов"),
        "7": ("view_high_school_club_members", "Старшеклассники в клубах"),
        "8": ("view_monthly_enrollment", "Запись по месяцам"),
        "9": ("view_popular_specializations", "Популярные специализации"),
        "10": ("view_school_distribution", "Распределение по школам"),
        "11": ("view_teachers_by_age_group", "Учителя по возрастным группам"),
        "12": ("view_teachers_with_clubs", "Учителя с клубами")
    }

    print("\n" + "═" * 80)


    print("                  ВЫБОР ВИДА (VIEW)                  ")


    for k, (v_name, rus_name) in views.items():
        print(f"  {k}) {rus_name:<50}")

    print("═" * 80)
    choice = input(" Выбор (или 0 для возврата): ")

    if choice == "0":
        return

    view_info = views.get(choice)
    if not view_info:
        print(" Неверный выбор!")
        return

    view_name, rus_name = view_info

    # Красивый вывод выбранного вида
    print(f"\n" + "═" * 90)
    print(f" {rus_name:<70} ")
    print("═" * 90)

    with get_connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        try:
            cur.execute(f"SELECT COUNT(*) as total FROM {view_name};")
            total = cur.fetchone()['total']

            cur.execute(f"SELECT * FROM {view_name} ORDER BY 1 LIMIT 10;")
            rows = cur.fetchall()

            print(f" Всего записей: {total:,}")
            print("-" * 90)

            if rows:
                print_rows(rows)
                print(f"\n Показаны первые 10 из {total:,} записей")
            else:
                print(" Вид пустой")

        except Exception as e:
            print(f" Ошибка: {e}")

    print("-" * 90)



def generate_children_cli():
    n = int(input("Сколько сгенерировать детей? (например, 10): "))
    with get_connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("SELECT * FROM generate_children(%s);", (n,))
        rows = cur.fetchall()
        print("Сгенерировано записей:", len(rows))
        print_rows(rows)


def create_child_cli():
    print("** Добавление ребёнка **")
    full_name = input("ФИО: ")
    school_number = int(input("Номер школы (1-15): "))
    class_number = int(input("Класс (1-11): "))
    birth_cert_number = input("Номер свидетельства: ")
    birth_cert_date = input("Дата рождения (YYYY-MM-DD): ")
    address = input("Адрес: ")
    home_phone = input("Телефон (можно пусто): ") or None
    parents_info = input("Информация о родителях: ")
    current_club_id = input("ID кружка (или пусто): ")
    current_group_id = input("ID группы (или пусто): ")
    club_start_date = input("Дата начала посещения кружка (YYYY-MM-DD или пусто): ")

    current_club_id = int(current_club_id) if current_club_id else None
    current_group_id = int(current_group_id) if current_group_id else None
    club_start_date = club_start_date or None

    with get_connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            """
            SELECT * FROM create_child(
                %s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s
            );
            """,
            (
                full_name,
                school_number,
                class_number,
                birth_cert_number,
                birth_cert_date,
                address,
                home_phone,
                parents_info,
                current_club_id,
                current_group_id,
                club_start_date,
            ),
        )
        row = cur.fetchone()
        print("Создан ребёнок:")
        print_rows([row])


def update_child_cli():
    print("** Обновление ребёнка **")
    child_id = int(input("ID ребёнка: "))

    print("Оставь поле пустым, чтобы не изменять значение.")
    full_name = input("Новое ФИО: ") or None
    school_number = input("Новый номер школы: ") or None
    class_number = input("Новый класс: ") or None
    birth_cert_number = input("Новый номер свидетельства: ") or None
    birth_cert_date = input("Новая дата рождения (YYYY-MM-DD): ") or None
    address = input("Новый адрес: ") or None
    home_phone = input("Новый телефон: ") or None
    parents_info = input("Новая информация о родителях: ") or None
    current_club_id = input("Новый ID кружка: ") or None
    current_group_id = input("Новый ID группы: ") or None
    club_start_date = input("Новая дата начала кружка (YYYY-MM-DD): ") or None

    school_number = int(school_number) if school_number else None
    class_number = int(class_number) if class_number else None
    current_club_id = int(current_club_id) if current_club_id else None
    current_group_id = int(current_group_id) if current_group_id else None

    with get_connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(
            """
            SELECT * FROM update_child(
                %s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s
            );
            """,
            (
                child_id,
                full_name,
                school_number,
                class_number,
                birth_cert_number,
                birth_cert_date,
                address,
                home_phone,
                parents_info,
                current_club_id,
                current_group_id,
                club_start_date,
            ),
        )
        row = cur.fetchone()
        print("Обновлён ребёнок:")
        print_rows([row])


def delete_child_cli():
    print("** Удаление ребёнка **")
    print("1) По child_id")
    print("2) По номеру школы")
    print("3) По номеру школы и классу")
    choice = input("Выбор: ")

    with get_connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        if choice == "1":
            child_id = int(input("ID ребёнка: "))
            cur.execute("SELECT * FROM delete_child(%s, NULL, NULL);", (child_id,))
        elif choice == "2":
            school_number = int(input("Номер школы: "))
            cur.execute("SELECT * FROM delete_child(NULL, %s, NULL);", (school_number,))
        elif choice == "3":
            school_number = int(input("Номер школы: "))
            class_number = int(input("Класс: "))
            cur.execute("SELECT * FROM delete_child(NULL, %s, %s);", (school_number, class_number))
        else:
            print("Неверный выбор.")
            return

        rows = cur.fetchall()
        print("Результат удаления:")
        print_rows(rows)



def show_statistics_cli():
    print("** Статистика **")
    print("1) Общая статистика (general)")
    print("2) По школам (by_school)")
    print("3) По возрасту (by_age)")
    print("4) По клубам (by_club)")
    choice = input("Выбор: ")

    mapping = {
        "1": "general",
        "2": "by_school",
        "3": "by_age",
        "4": "by_club",
    }
    stat_type = mapping.get(choice)
    if not stat_type:
        print("Неверный выбор.")
        return

    with get_connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("SELECT * FROM get_statistics(%s);", (stat_type,))
        rows = cur.fetchall()
        print_rows(rows)


def search_data_cli():
    print("** Поиск **")
    print("1) Дети (children)")
    print("2) Учителя (teachers)")
    print("3) Клубы (clubs)")
    print("4) Группы (groups)")
    choice = input("Выбор: ")

    mapping = {
        "1": "children",
        "2": "teachers",
        "3": "clubs",
        "4": "groups",
    }
    search_type = mapping.get(choice)
    if not search_type:
        print("Неверный выбор.")
        return

    text = input("Что искать (часть строки): ")

    with get_connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("SELECT * FROM search_data(%s, %s);", (search_type, text))
        rows = cur.fetchall()
        print_rows(rows)


def concat_data_cli():
    print("** Конкатенация **")
    print("1) Ребёнок: ФИО + школа + класс (child_full)")
    print("2) Контакты ребёнка (child_contact)")
    print("3) Ребёнок + родители (child_parents)")
    print("4) Ребёнок + клуб/группа (child_club)")
    print("5) Учитель + его клубы (teacher_clubs)")
    choice = input("Выбор: ")

    mapping = {
        "1": "child_full",
        "2": "child_contact",
        "3": "child_parents",
        "4": "child_club",
        "5": "teacher_clubs",
    }
    concat_type = mapping.get(choice)
    if not concat_type:
        print("Неверный выбор.")
        return

    with get_connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("SELECT * FROM concat_data(%s);", (concat_type,))
        rows = cur.fetchall()
        print_rows(rows)


def get_share_cli():
    print("** Доля значений **")
    print("1) Доля детей в клубах / без клубов (club)")
    print("2) Доля детей в школе (school)")
    print("3) Доля детей в классе (class)")
    print("4) Доля детей по возрасту (age)")
    choice = input("Выбор: ")

    mapping = {
        "1": "club",
        "2": "school",
        "3": "class",
        "4": "age",
    }
    share_type = mapping.get(choice)
    if not share_type:
        print("Неверный выбор.")
        return

    param = None
    if share_type in ("school", "class", "age"):
        param = int(input("Введите значение параметра (номер школы / класс / возраст): "))
    else:
        param = 0  # для club нужен хотя бы 0, чтобы не было NULL

    with get_connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute("SELECT * FROM get_share(%s, %s);", (share_type, param))
        rows = cur.fetchall()
        print_rows(rows)



def main_menu():
    while True:
        print("\n***** Меню *****")
        print("1) Сгенерировать детей")
        print("2) Добавить ребёнка")
        print("3) Обновить ребёнка")
        print("4) Удалить ребёнка")
        print("5) Показать статистику")
        print("6) Поиск")
        print("7) Конкатенация")
        print("8) Доли/проценты")
        print("9) Все учителя")
        print("10) Все дети")
        print("11) Все клубы")
        print("12) Все группы детей")
        print("13) Все виды (одним списком)")
        print("14) Меню видов")
        print("0) Выход")
        choice = input("Выбор: ")

        try:
            if choice == "1": generate_children_cli()
            elif choice == "2": create_child_cli()
            elif choice == "3": update_child_cli()
            elif choice == "4": delete_child_cli()
            elif choice == "5": show_statistics_cli()
            elif choice == "6": search_data_cli()
            elif choice == "7": concat_data_cli()
            elif choice == "8": get_share_cli()
            elif choice == "9": show_all_teachers_cli()
            elif choice == "10": show_all_children_cli()
            elif choice == "11": show_all_clubs_cli()
            elif choice == "12": show_all_children_groups_cli()
            elif choice == "13": show_views_cli()
            elif choice == "14": show_all_views_menu_cli()
            elif choice == "0": print("Выход."); break
            else: print("Неверный выбор.")
        except psycopg2.Error as e:
            print("Ошибка БД:", e)



if __name__ == "__main__":
    main_menu()