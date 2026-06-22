# -*- coding: utf-8 -*-
import wx
import wx.grid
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


class IntInputDialog(wx.Dialog):
    def __init__(self, parent, title, label):
        super().__init__(parent, title=title, size=(320, 150))
        vbox = wx.BoxSizer(wx.VERTICAL)
        vbox.Add(wx.StaticText(self, label=label), 0, wx.ALL, 10)
        self.field = wx.TextCtrl(self)
        vbox.Add(self.field, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)
        btns = self.CreateButtonSizer(wx.OK | wx.CANCEL)
        vbox.Add(btns, 0, wx.ALL | wx.ALIGN_CENTER, 10)
        self.SetSizer(vbox)
        self.Centre()

    def GetValue(self):
        return self.field.GetValue()



class ResultGrid(wx.Panel):
    def __init__(self, parent):
        super().__init__(parent)
        self.grid = wx.grid.Grid(self)
        self.grid.CreateGrid(0, 0)
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(self.grid, 1, wx.EXPAND)
        self.SetSizer(sizer)

    def show_rows(self, rows):
        self.grid.ClearGrid()
        # удаляем старые строки/столбцы
        if self.grid.GetNumberRows():
            self.grid.DeleteRows(0, self.grid.GetNumberRows())
        if self.grid.GetNumberCols():
            self.grid.DeleteCols(0, self.grid.GetNumberCols())

        if not rows:
            return

        rows = [dict(r) for r in rows]
        cols = list(rows[0].keys())
        self.grid.AppendCols(len(cols))
        for i, c in enumerate(cols):
            self.grid.SetColLabelValue(i, c)

        self.grid.AppendRows(len(rows))
        for ri, row in enumerate(rows):
            for ci, c in enumerate(cols):
                val = row[c]
                self.grid.SetCellValue(ri, ci, str(val) if val is not None else "")
        self.grid.AutoSizeColumns()

class GeneratePanel(wx.Panel):
    def __init__(self, parent, result_grid):
        super().__init__(parent)
        self.result_grid = result_grid

        vbox = wx.BoxSizer(wx.VERTICAL)
        hbox = wx.BoxSizer(wx.HORIZONTAL)
        hbox.Add(wx.StaticText(self, label="Количество:"), 0, wx.ALIGN_CENTER | wx.RIGHT, 5)
        self.count_ctrl = wx.SpinCtrl(self, min=1, max=1000, initial=10)
        hbox.Add(self.count_ctrl, 0)
        btn = wx.Button(self, label="Сгенерировать")
        btn.Bind(wx.EVT_BUTTON, self.on_generate)
        hbox.Add(btn, 0, wx.LEFT, 10)
        vbox.Add(hbox, 0, wx.ALL, 10)
        self.SetSizer(vbox)

    def on_generate(self, event):
        n = self.count_ctrl.GetValue()
        try:
            with get_connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("SELECT * FROM generate_children(%s);", (n,))
                rows = cur.fetchall()
            self.result_grid.show_rows(rows)
            wx.MessageBox(f"Сгенерировано записей: {len(rows)}", "Готово", wx.OK | wx.ICON_INFORMATION)
        except psycopg2.Error as e:
            wx.MessageBox(str(e), "Ошибка БД", wx.OK | wx.ICON_ERROR)


class CreateChildPanel(wx.Panel):
    FIELDS = [
        ("ФИО", "full_name", False),
        ("Номер школы (1-15)", "school_number", True),
        ("Класс (1-11)", "class_number", True),
        ("Номер свидетельства", "birth_cert_number", False),
        ("Дата рождения (YYYY-MM-DD)", "birth_cert_date", False),
        ("Адрес", "address", False),
        ("Телефон (можно пусто)", "home_phone", False),
        ("Информация о родителях", "parents_info", False),
        ("ID кружка (или пусто)", "current_club_id", True),
        ("ID группы (или пусто)", "current_group_id", True),
        ("Дата начала кружка (YYYY-MM-DD или пусто)", "club_start_date", False),
    ]

    def __init__(self, parent, result_grid):
        super().__init__(parent)
        self.result_grid = result_grid
        self.inputs = {}

        fgs = wx.FlexGridSizer(cols=2, vgap=6, hgap=10)
        fgs.AddGrowableCol(1)

        for label, key, _ in self.FIELDS:
            fgs.Add(wx.StaticText(self, label=label + ":"), 0, wx.ALIGN_CENTER_VERTICAL)
            ctrl = wx.TextCtrl(self)
            fgs.Add(ctrl, 1, wx.EXPAND)
            self.inputs[key] = ctrl

        btn = wx.Button(self, label="Добавить")
        btn.Bind(wx.EVT_BUTTON, self.on_create)

        vbox = wx.BoxSizer(wx.VERTICAL)
        vbox.Add(fgs, 0, wx.ALL | wx.EXPAND, 10)
        vbox.Add(btn, 0, wx.LEFT | wx.BOTTOM, 10)
        self.SetSizer(vbox)

    def _val(self, key, is_int=False):
        v = self.inputs[key].GetValue().strip() or None
        if is_int and v:
            return int(v)
        return v

    def on_create(self, event):
        try:
            params = (
                self._val("full_name"),
                self._val("school_number", True),
                self._val("class_number", True),
                self._val("birth_cert_number"),
                self._val("birth_cert_date"),
                self._val("address"),
                self._val("home_phone"),
                self._val("parents_info"),
                self._val("current_club_id", True),
                self._val("current_group_id", True),
                self._val("club_start_date"),
            )
            with get_connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("SELECT * FROM create_child(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s);", params)
                row = cur.fetchone()
            self.result_grid.show_rows([row])
            wx.MessageBox("Ребёнок добавлен!", "Готово", wx.OK | wx.ICON_INFORMATION)
        except psycopg2.Error as e:
            wx.MessageBox(str(e), "Ошибка БД", wx.OK | wx.ICON_ERROR)
        except ValueError as e:
            wx.MessageBox(str(e), "Ошибка ввода", wx.OK | wx.ICON_WARNING)


class UpdateChildPanel(wx.Panel):
    FIELDS = [
        ("ID ребёнка *", "child_id", True),
        ("Новое ФИО", "full_name", False),
        ("Новый номер школы", "school_number", True),
        ("Новый класс", "class_number", True),
        ("Новый номер свидетельства", "birth_cert_number", False),
        ("Новая дата рождения (YYYY-MM-DD)", "birth_cert_date", False),
        ("Новый адрес", "address", False),
        ("Новый телефон", "home_phone", False),
        ("Новая информация о родителях", "parents_info", False),
        ("Новый ID кружка", "current_club_id", True),
        ("Новый ID группы", "current_group_id", True),
        ("Новая дата начала кружка (YYYY-MM-DD)", "club_start_date", False),
    ]

    def __init__(self, parent, result_grid):
        super().__init__(parent)
        self.result_grid = result_grid
        self.inputs = {}

        fgs = wx.FlexGridSizer(cols=2, vgap=6, hgap=10)
        fgs.AddGrowableCol(1)

        for label, key, _ in self.FIELDS:
            fgs.Add(wx.StaticText(self, label=label + ":"), 0, wx.ALIGN_CENTER_VERTICAL)
            ctrl = wx.TextCtrl(self)
            fgs.Add(ctrl, 1, wx.EXPAND)
            self.inputs[key] = ctrl

        btn = wx.Button(self, label="Обновить")
        btn.Bind(wx.EVT_BUTTON, self.on_update)

        vbox = wx.BoxSizer(wx.VERTICAL)
        vbox.Add(wx.StaticText(self, label="Заполни только нужные поля. ID обязателен."),
                 0, wx.ALL, 8)
        vbox.Add(fgs, 0, wx.ALL | wx.EXPAND, 10)
        vbox.Add(btn, 0, wx.LEFT | wx.BOTTOM, 10)
        self.SetSizer(vbox)

    def _val(self, key, is_int=False):
        v = self.inputs[key].GetValue().strip() or None
        if is_int and v:
            return int(v)
        return v

    def on_update(self, event):
        try:
            child_id = self._val("child_id", True)
            if child_id is None:
                wx.MessageBox("Введите ID ребёнка!", "Ошибка", wx.OK | wx.ICON_WARNING)
                return
            params = (
                child_id,
                self._val("full_name"),
                self._val("school_number", True),
                self._val("class_number", True),
                self._val("birth_cert_number"),
                self._val("birth_cert_date"),
                self._val("address"),
                self._val("home_phone"),
                self._val("parents_info"),
                self._val("current_club_id", True),
                self._val("current_group_id", True),
                self._val("club_start_date"),
            )
            with get_connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("SELECT * FROM update_child(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s);", params)
                row = cur.fetchone()
            self.result_grid.show_rows([row])
            wx.MessageBox("Ребёнок обновлён!", "Готово", wx.OK | wx.ICON_INFORMATION)
        except psycopg2.Error as e:
            wx.MessageBox(str(e), "Ошибка БД", wx.OK | wx.ICON_ERROR)
        except ValueError as e:
            wx.MessageBox(str(e), "Ошибка ввода", wx.OK | wx.ICON_WARNING)


class DeleteChildPanel(wx.Panel):
    def __init__(self, parent, result_grid):
        super().__init__(parent)
        self.result_grid = result_grid

        vbox = wx.BoxSizer(wx.VERTICAL)

        self.radio = wx.RadioBox(
            self, label="Режим удаления",
            choices=["По ID ребёнка", "По номеру школы", "По школе и классу"],
            majorDimension=1, style=wx.RA_SPECIFY_COLS
        )
        self.radio.Bind(wx.EVT_RADIOBOX, self.on_radio)
        vbox.Add(self.radio, 0, wx.ALL, 10)

        fgs = wx.FlexGridSizer(cols=2, vgap=8, hgap=10)
        fgs.AddGrowableCol(1)

        self.id_lbl = wx.StaticText(self, label="ID ребёнка:")
        self.id_ctrl = wx.TextCtrl(self)
        fgs.Add(self.id_lbl, 0, wx.ALIGN_CENTER_VERTICAL)
        fgs.Add(self.id_ctrl, 1, wx.EXPAND)

        self.school_lbl = wx.StaticText(self, label="Номер школы:")
        self.school_ctrl = wx.TextCtrl(self)
        fgs.Add(self.school_lbl, 0, wx.ALIGN_CENTER_VERTICAL)
        fgs.Add(self.school_ctrl, 1, wx.EXPAND)

        self.class_lbl = wx.StaticText(self, label="Класс:")
        self.class_ctrl = wx.TextCtrl(self)
        fgs.Add(self.class_lbl, 0, wx.ALIGN_CENTER_VERTICAL)
        fgs.Add(self.class_ctrl, 1, wx.EXPAND)

        vbox.Add(fgs, 0, wx.LEFT | wx.RIGHT | wx.EXPAND, 10)

        btn = wx.Button(self, label="Удалить")
        btn.Bind(wx.EVT_BUTTON, self.on_delete)
        vbox.Add(btn, 0, wx.ALL, 10)

        self.SetSizer(vbox)
        self.on_radio(None)  # инициализация видимости

    def on_radio(self, event):
        choice = self.radio.GetSelection()
        self.id_lbl.Show(choice == 0)
        self.id_ctrl.Show(choice == 0)
        self.school_lbl.Show(choice in (1, 2))
        self.school_ctrl.Show(choice in (1, 2))
        self.class_lbl.Show(choice == 2)
        self.class_ctrl.Show(choice == 2)
        self.Layout()

    def on_delete(self, event):
        choice = self.radio.GetSelection()
        try:
            with get_connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
                if choice == 0:
                    child_id = int(self.id_ctrl.GetValue())
                    cur.execute("SELECT * FROM delete_child(%s, NULL, NULL);", (child_id,))
                elif choice == 1:
                    school = int(self.school_ctrl.GetValue())
                    cur.execute("SELECT * FROM delete_child(NULL, %s, NULL);", (school,))
                else:
                    school = int(self.school_ctrl.GetValue())
                    cls = int(self.class_ctrl.GetValue())
                    cur.execute("SELECT * FROM delete_child(NULL, %s, %s);", (school, cls))
                rows = cur.fetchall()
            self.result_grid.show_rows(rows)
            wx.MessageBox("Удаление выполнено.", "Готово", wx.OK | wx.ICON_INFORMATION)
        except psycopg2.Error as e:
            wx.MessageBox(str(e), "Ошибка БД", wx.OK | wx.ICON_ERROR)
        except ValueError:
            wx.MessageBox("Введите корректные числовые значения.", "Ошибка", wx.OK | wx.ICON_WARNING)



class StatisticsPanel(wx.Panel):
    TYPES = [
        ("Общая (general)", "general"),
        ("По школам (by_school)", "by_school"),
        ("По возрасту (by_age)", "by_age"),
        ("По клубам (by_club)", "by_club"),
    ]

    def __init__(self, parent, result_grid):
        super().__init__(parent)
        self.result_grid = result_grid

        vbox = wx.BoxSizer(wx.VERTICAL)
        choices = [t[0] for t in self.TYPES]
        self.radio = wx.RadioBox(self, label="Тип статистики", choices=choices,
                                 majorDimension=1, style=wx.RA_SPECIFY_COLS)
        vbox.Add(self.radio, 0, wx.ALL, 10)
        btn = wx.Button(self, label="Показать")
        btn.Bind(wx.EVT_BUTTON, self.on_show)
        vbox.Add(btn, 0, wx.LEFT, 10)
        self.SetSizer(vbox)

    def on_show(self, event):
        stat_type = self.TYPES[self.radio.GetSelection()][1]
        try:
            with get_connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("SELECT * FROM get_statistics(%s);", (stat_type,))
                rows = cur.fetchall()
            self.result_grid.show_rows(rows)
        except psycopg2.Error as e:
            wx.MessageBox(str(e), "Ошибка БД", wx.OK | wx.ICON_ERROR)


class SearchPanel(wx.Panel):
    TYPES = [
        ("Дети (children)", "children"),
        ("Учителя (teachers)", "teachers"),
        ("Клубы (clubs)", "clubs"),
        ("Группы (groups)", "groups"),
    ]

    def __init__(self, parent, result_grid):
        super().__init__(parent)
        self.result_grid = result_grid

        vbox = wx.BoxSizer(wx.VERTICAL)
        choices = [t[0] for t in self.TYPES]
        self.radio = wx.RadioBox(self, label="Что искать", choices=choices,
                                 majorDimension=2, style=wx.RA_SPECIFY_COLS)
        vbox.Add(self.radio, 0, wx.ALL, 10)

        hbox = wx.BoxSizer(wx.HORIZONTAL)
        hbox.Add(wx.StaticText(self, label="Строка поиска:"), 0, wx.ALIGN_CENTER | wx.RIGHT, 5)
        self.search_ctrl = wx.TextCtrl(self, size=(250, -1))
        hbox.Add(self.search_ctrl, 1)
        btn = wx.Button(self, label="Найти")
        btn.Bind(wx.EVT_BUTTON, self.on_search)
        hbox.Add(btn, 0, wx.LEFT, 8)
        vbox.Add(hbox, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)
        self.SetSizer(vbox)

    def on_search(self, event):
        search_type = self.TYPES[self.radio.GetSelection()][1]
        text = self.search_ctrl.GetValue()
        try:
            with get_connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("SELECT * FROM search_data(%s, %s);", (search_type, text))
                rows = cur.fetchall()
            self.result_grid.show_rows(rows)
        except psycopg2.Error as e:
            wx.MessageBox(str(e), "Ошибка БД", wx.OK | wx.ICON_ERROR)



class ConcatPanel(wx.Panel):
    TYPES = [
        ("ФИО + школа + класс (child_full)", "child_full"),
        ("Контакты ребёнка (child_contact)", "child_contact"),
        ("Ребёнок + родители (child_parents)", "child_parents"),
        ("Ребёнок + клуб/группа (child_club)", "child_club"),
        ("Учитель + его клубы (teacher_clubs)", "teacher_clubs"),
    ]

    def __init__(self, parent, result_grid):
        super().__init__(parent)
        self.result_grid = result_grid

        vbox = wx.BoxSizer(wx.VERTICAL)
        choices = [t[0] for t in self.TYPES]
        self.radio = wx.RadioBox(self, label="Тип конкатенации", choices=choices,
                                 majorDimension=1, style=wx.RA_SPECIFY_COLS)
        vbox.Add(self.radio, 0, wx.ALL, 10)
        btn = wx.Button(self, label="Показать")
        btn.Bind(wx.EVT_BUTTON, self.on_show)
        vbox.Add(btn, 0, wx.LEFT, 10)
        self.SetSizer(vbox)

    def on_show(self, event):
        concat_type = self.TYPES[self.radio.GetSelection()][1]
        try:
            with get_connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("SELECT * FROM concat_data(%s);", (concat_type,))
                rows = cur.fetchall()
            self.result_grid.show_rows(rows)
        except psycopg2.Error as e:
            wx.MessageBox(str(e), "Ошибка БД", wx.OK | wx.ICON_ERROR)


class SharePanel(wx.Panel):
    TYPES = [
        ("Доля в клубах / без клубов (club)", "club", False),
        ("Доля в школе (school)", "school", True),
        ("Доля в классе (class)", "class", True),
        ("Доля по возрасту (age)", "age", True),
    ]

    def __init__(self, parent, result_grid):
        super().__init__(parent)
        self.result_grid = result_grid

        vbox = wx.BoxSizer(wx.VERTICAL)
        choices = [t[0] for t in self.TYPES]
        self.radio = wx.RadioBox(self, label="Тип доли", choices=choices,
                                 majorDimension=1, style=wx.RA_SPECIFY_COLS)
        self.radio.Bind(wx.EVT_RADIOBOX, self.on_radio)
        vbox.Add(self.radio, 0, wx.ALL, 10)

        hbox = wx.BoxSizer(wx.HORIZONTAL)
        self.param_lbl = wx.StaticText(self, label="Параметр (число):")
        self.param_ctrl = wx.TextCtrl(self, size=(80, -1))
        hbox.Add(self.param_lbl, 0, wx.ALIGN_CENTER | wx.RIGHT, 5)
        hbox.Add(self.param_ctrl, 0)
        vbox.Add(hbox, 0, wx.LEFT | wx.BOTTOM, 10)

        btn = wx.Button(self, label="Показать")
        btn.Bind(wx.EVT_BUTTON, self.on_show)
        vbox.Add(btn, 0, wx.LEFT, 10)
        self.SetSizer(vbox)
        self.on_radio(None)

    def on_radio(self, event):
        needs_param = self.TYPES[self.radio.GetSelection()][2]
        self.param_lbl.Show(needs_param)
        self.param_ctrl.Show(needs_param)
        self.Layout()

    def on_show(self, event):
        idx = self.radio.GetSelection()
        share_type = self.TYPES[idx][1]
        needs_param = self.TYPES[idx][2]
        try:
            param = int(self.param_ctrl.GetValue()) if needs_param else 0
            with get_connection() as conn, conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute("SELECT * FROM get_share(%s, %s);", (share_type, param))
                rows = cur.fetchall()
            self.result_grid.show_rows(rows)
        except psycopg2.Error as e:
            wx.MessageBox(str(e), "Ошибка БД", wx.OK | wx.ICON_ERROR)
        except ValueError:
            wx.MessageBox("Введите корректное числовое значение.", "Ошибка", wx.OK | wx.ICON_WARNING)


class MainFrame(wx.Frame):
    def __init__(self):
        super().__init__(None, title="Управление детским кружком", size=(950, 700))

        splitter = wx.SplitterWindow(self, style=wx.SP_3D)

        # Левая часть — ноутбук с вкладками управления
        left_panel = wx.Panel(splitter)
        self.notebook = wx.Notebook(left_panel)

        # Правая часть — таблица результатов
        right_panel = wx.Panel(splitter)
        self.result_grid = ResultGrid(right_panel)
        right_sizer = wx.BoxSizer(wx.VERTICAL)
        right_sizer.Add(wx.StaticText(right_panel, label="Результат:"), 0, wx.ALL, 5)
        right_sizer.Add(self.result_grid, 1, wx.EXPAND | wx.ALL, 5)
        right_panel.SetSizer(right_sizer)

        # Добавляем вкладки
        tabs = [
            ("Генерация", GeneratePanel),
            ("Добавить", CreateChildPanel),
            ("Обновить", UpdateChildPanel),
            ("Удалить", DeleteChildPanel),
            ("Статистика", StatisticsPanel),
            ("Поиск", SearchPanel),
            ("Конкатенация", ConcatPanel),
            ("Доли %", SharePanel),
        ]
        for title, cls in tabs:
            panel = cls(self.notebook, self.result_grid)
            self.notebook.AddPage(panel, title)

        left_sizer = wx.BoxSizer(wx.VERTICAL)
        left_sizer.Add(self.notebook, 1, wx.EXPAND)
        left_panel.SetSizer(left_sizer)

        splitter.SplitVertically(left_panel, right_panel, sashPosition=370)
        splitter.SetMinimumPaneSize(200)

        main_sizer = wx.BoxSizer(wx.VERTICAL)
        main_sizer.Add(splitter, 1, wx.EXPAND)
        self.SetSizer(main_sizer)
        self.Centre()
        self.Show()


# ═══════════════════════════════════════════════════════════
#  Точка входа
# ═══════════════════════════════════════════════════════════
if __name__ == "__main__":
    app = wx.App(False)
    MainFrame()
    app.MainLoop()