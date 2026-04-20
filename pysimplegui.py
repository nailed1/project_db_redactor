import PySimpleGUI as sg
import sqlite3
from datetime import datetime

# База данных
class ShopDB:
    def __init__(self):
        self.db_name = "shop.db"
        self.init_db()

    def get_connection(self):
        conn = sqlite3.connect(self.db_name)
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        cursor.executescript("""
            CREATE TABLE IF NOT EXISTS jobs_titles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS employees (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                surname TEXT NOT NULL,
                id_job_title INTEGER NOT NULL,
                FOREIGN KEY (id_job_title) REFERENCES jobs_titles(id)
            );
            CREATE TABLE IF NOT EXISTS categories (
                id_category INTEGER PRIMARY KEY AUTOINCREMENT,
                name_category TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS products (
                id_product INTEGER PRIMARY KEY AUTOINCREMENT,
                name_of_product TEXT NOT NULL,
                price REAL NOT NULL,
                id_category INTEGER NOT NULL,
                quantity_at_storage INTEGER NOT NULL,
                FOREIGN KEY (id_category) REFERENCES categories(id_category)
            );
            CREATE TABLE IF NOT EXISTS receipts (
                id_check INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                id_cashier INTEGER NOT NULL,
                FOREIGN KEY (id_cashier) REFERENCES employees(id)
            );
            CREATE TABLE IF NOT EXISTS sale_items (
                id_sale INTEGER PRIMARY KEY AUTOINCREMENT,
                id_check INTEGER NOT NULL,
                id_product INTEGER NOT NULL,
                quantity INTEGER NOT NULL,
                FOREIGN KEY (id_check) REFERENCES receipts(id_check),
                FOREIGN KEY (id_product) REFERENCES products(id_product)
            );
        """)
        
        cursor.execute("SELECT COUNT(*) FROM jobs_titles")
        if cursor.fetchone()[0] == 0:
            cursor.execute("INSERT INTO jobs_titles (name) VALUES (?)", ("Продавец-кассир",))
            cursor.execute("INSERT INTO employees (name, surname, id_job_title) VALUES (?, ?, ?)", 
                           ("Админ", "Системы", 1))
        conn.commit()
        conn.close()

    # Товары
    def get_products(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT p.id_product, p.name_of_product, p.price, c.name_category, p.quantity_at_storage
            FROM products p
            LEFT JOIN categories c ON p.id_category = c.id_category
            ORDER BY p.id_product
        """)
        rows = cursor.fetchall()
        conn.close()
        return [[r[0], r[1], f"{r[2]:.2f}", r[3], r[4]] for r in rows]

    def get_products_for_sale(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id_product, name_of_product || ' (' || price || ' руб., остаток: ' || quantity_at_storage || ' шт.)'
            FROM products WHERE quantity_at_storage > 0 ORDER BY name_of_product
        """)
        rows = cursor.fetchall()
        conn.close()
        return rows

    def add_product(self, name, price, id_category, qty):
        conn = self.get_connection()
        conn.execute("INSERT INTO products (name_of_product, price, id_category, quantity_at_storage) VALUES (?, ?, ?, ?)",
                     (name, price, id_category, qty))
        conn.commit()
        conn.close()

    def update_product_qty(self, product_id, new_qty):
        conn = self.get_connection()
        conn.execute("UPDATE products SET quantity_at_storage = ? WHERE id_product = ?", (new_qty, product_id))
        conn.commit()
        conn.close()

    def delete_product(self, product_id):
        conn = self.get_connection()
        conn.execute("DELETE FROM products WHERE id_product = ?", (product_id,))
        conn.commit()
        conn.close()

    # Категории
    def get_categories(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id_category, name_category FROM categories ORDER BY name_category")
        rows = cursor.fetchall()
        conn.close()
        return [[r[0], r[1]] for r in rows]

    def add_category(self, name):
        conn = self.get_connection()
        conn.execute("INSERT INTO categories (name_category) VALUES (?)", (name,))
        conn.commit()
        conn.close()

    def delete_category(self, cat_id):
        conn = self.get_connection()
        conn.execute("DELETE FROM categories WHERE id_category = ?", (cat_id,))
        conn.commit()
        conn.close()

    # Сотрудники
    def get_employees(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT e.id, e.name, e.surname, j.name 
            FROM employees e 
            LEFT JOIN jobs_titles j ON e.id_job_title = j.id
            ORDER BY e.surname, e.name
        """)
        rows = cursor.fetchall()
        conn.close()
        return [[r[0], r[1], r[2], r[3]] for r in rows]

    def get_cashiers(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT e.id, e.name || ' ' || e.surname FROM employees e ORDER BY e.surname")
        rows = cursor.fetchall()
        conn.close()
        return rows

    def add_employee(self, name, surname, id_job):
        conn = self.get_connection()
        conn.execute("INSERT INTO employees (name, surname, id_job_title) VALUES (?, ?, ?)",
                     (name, surname, id_job))
        conn.commit()
        conn.close()

    def delete_employee(self, emp_id):
        conn = self.get_connection()
        conn.execute("DELETE FROM employees WHERE id = ?", (emp_id,))
        conn.commit()
        conn.close()

    # Должности
    def get_jobs(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT id, name FROM jobs_titles ORDER BY name")
        rows = cursor.fetchall()
        conn.close()
        return [[r[0], r[1]] for r in rows]

    def add_job(self, name):
        conn = self.get_connection()
        conn.execute("INSERT INTO jobs_titles (name) VALUES (?)", (name,))
        conn.commit()
        conn.close()

    def delete_job(self, job_id):
        conn = self.get_connection()
        conn.execute("DELETE FROM jobs_titles WHERE id = ?", (job_id,))
        conn.commit()
        conn.close()

    # Продажи
    def create_sale(self, cashier_id, cart_items):
        conn = self.get_connection()
        cursor = conn.cursor()
        created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute("INSERT INTO receipts (created_at, id_cashier) VALUES (?, ?)", (created_at, cashier_id))
        check_id = cursor.lastrowid
        
        for item in cart_items:
            cursor.execute("INSERT INTO sale_items (id_check, id_product, quantity) VALUES (?, ?, ?)",
                           (check_id, item[0], item[1]))
            cursor.execute("UPDATE products SET quantity_at_storage = quantity_at_storage - ? WHERE id_product = ?",
                           (item[1], item[0]))
        conn.commit()
        conn.close()
        return check_id, created_at

    # Отчеты
    def get_report(self, date_str):
        conn = self.get_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT p.name_of_product, SUM(si.quantity), p.price, SUM(si.quantity * p.price)
            FROM sale_items si
            JOIN products p ON si.id_product = p.id_product
            JOIN receipts r ON si.id_check = r.id_check
            WHERE date(r.created_at) = ?
            GROUP BY p.id_product
            ORDER BY SUM(si.quantity * p.price) DESC
        """, (date_str,))
        rows = cursor.fetchall()
        conn.close()
        return rows


# Интерфейс
class ShopApp:
    def __init__(self):
        self.db = ShopDB()
        self.cart = []
        self.cashiers = self.db.get_cashiers()
        self.products_for_sale = self.db.get_products_for_sale()
        
        sg.theme('SystemDefault')
        self.window = self.create_main_window()

    def create_main_window(self):
        # Вкладки
        tab_products = self.create_products_tab()
        tab_categories = self.create_categories_tab()
        tab_employees = self.create_employees_tab()
        tab_jobs = self.create_jobs_tab()
        tab_sale = self.create_sale_tab()
        tab_report = self.create_report_tab()

        layout = [
            [sg.TabGroup([[
                sg.Tab('Продажа', tab_sale),
                sg.Tab('Товары', tab_products),
                sg.Tab('Категории', tab_categories),
                sg.Tab('Сотрудники', tab_employees),
                sg.Tab('Должности', tab_jobs),
                sg.Tab('Отчет', tab_report)
            ]])]
        ]
        return sg.Window('Магазин - Информационная система', layout, size=(950, 650), resizable=True)

    # Вкладка Товаров
    def create_products_tab(self):
        headings = ['ID', 'Название', 'Цена', 'Категория', 'Остаток']
        data = self.db.get_products()
        
        layout = [
            [sg.Table(values=data, headings=headings, key='-PRODUCTS_TABLE-', 
                     auto_size_columns=False, col_widths=[5, 30, 10, 20, 10],
                     justification='center', num_rows=12, enable_events=True)],
            [sg.Button('Обновить', key='-REFRESH_PROD-'),
             sg.Button('Добавить товар', key='-ADD_PROD-'),
             sg.Button('Изменить количество', key='-EDIT_QTY-'),
             sg.Button('Удалить', key='-DEL_PROD-')]
        ]
        return layout

    def products_window(self):
        cats = self.db.get_categories()
        cat_names = [c[1] for c in cats]
        cat_dict = {c[1]: c[0] for c in cats}
        
        layout = [
            [sg.Text('Название товара')],
            [sg.Input(key='-NAME-', size=(40, 1))],
            [sg.Text('Цена (руб.)')],
            [sg.Input(key='-PRICE-', size=(40, 1))],
            [sg.Text('Категория')],
            [sg.Combo(cat_names, default_value=cat_names[0] if cat_names else '', key='-CAT-', size=(38, 1))],
            [sg.Text('Количество на складе')],
            [sg.Input(key='-QTY-', size=(40, 1), default_text='0')],
            [sg.Button('Сохранить'), sg.Button('Отмена')]
        ]
        win = sg.Window('Добавить товар', layout, modal=True)
        
        while True:
            event, values = win.read()
            if event in (sg.WIN_CLOSED, 'Отмена'):
                break
            if event == 'Сохранить':
                name = values['-NAME-'].strip()
                if not name:
                    sg.popup_error('Введите название')
                    continue
                try:
                    price = float(values['-PRICE-'])
                    qty = int(values['-QTY-'])
                    cat_name = values['-CAT-']
                    if not cat_name:
                        sg.popup_error('Выберите категорию')
                        continue
                    self.db.add_product(name, price, cat_dict[cat_name], qty)
                    sg.popup('Товар добавлен')
                    break
                except ValueError:
                    sg.popup_error('Некорректные числа')
        win.close()
        self.window['-PRODUCTS_TABLE-'].update(values=self.db.get_products())

    def edit_qty_window(self, selected_row):
        if not selected_row:
            sg.popup('Выберите товар в таблице')
            return
            
        prod_id = selected_row[0]
        prod_name = selected_row[1]
        current_qty = selected_row[4]
        
        layout = [
            [sg.Text(f'Товар: {prod_name}')],
            [sg.Text(f'Текущее количество: {current_qty}')],
            [sg.Text('Новое количество')],
            [sg.Input(key='-QTY-', default_text=str(current_qty), size=(20, 1))],
            [sg.Button('Сохранить'), sg.Button('Отмена')]
        ]
        win = sg.Window('Изменить количество', layout, modal=True)
        
        while True:
            event, values = win.read()
            if event in (sg.WIN_CLOSED, 'Отмена'):
                break
            if event == 'Сохранить':
                try:
                    new_qty = int(values['-QTY-'])
                    if new_qty < 0:
                        sg.popup_error('Количество не может быть отрицательным')
                        continue
                    self.db.update_product_qty(prod_id, new_qty)
                    sg.popup('Количество обновлено')
                    break
                except ValueError:
                    sg.popup_error('Введите целое число')
        win.close()
        self.window['-PRODUCTS_TABLE-'].update(values=self.db.get_products())

    # Вкладка категорий
    def create_categories_tab(self):
        data = self.db.get_categories()
        layout = [
            [sg.Table(values=data, headings=['ID', 'Название'], key='-CAT_TABLE-',
                     auto_size_columns=False, col_widths=[5, 40], justification='center', 
                     num_rows=10, enable_events=True)],
            [sg.Button('Обновить', key='-REFRESH_CAT-'),
             sg.Text('Название:'), sg.Input(key='-CAT_NAME-', size=(30, 1)),
             sg.Button('Добавить'), sg.Button('Удалить', key='-DEL_CAT-')]
        ]
        return layout

    # Вкладка сотрудников
    def create_employees_tab(self):
        data = self.db.get_employees()
        layout = [
            [sg.Table(values=data, headings=['ID', 'Имя', 'Фамилия', 'Должность'], 
                     key='-EMP_TABLE-', auto_size_columns=False, 
                     col_widths=[5, 20, 20, 25], justification='center', 
                     num_rows=10, enable_events=True)],
            [sg.Button('Обновить', key='-REFRESH_EMP-'),
             sg.Button('Добавить сотрудника', key='-ADD_EMP-'),
             sg.Button('Удалить', key='-DEL_EMP-')]
        ]
        return layout

    def employee_window(self):
        jobs = self.db.get_jobs()
        job_names = [j[1] for j in jobs]
        job_dict = {j[1]: j[0] for j in jobs}
        
        layout = [
            [sg.Text('Имя'), sg.Input(key='-NAME-', size=(30, 1))],
            [sg.Text('Фамилия'), sg.Input(key='-SURNAME-', size=(30, 1))],
            [sg.Text('Должность'), sg.Combo(job_names, default_value=job_names[0] if job_names else '', 
                                            key='-JOB-', size=(28, 1))],
            [sg.Button('Сохранить'), sg.Button('Отмена')]
        ]
        win = sg.Window('Добавить сотрудника', layout, modal=True)
        
        while True:
            event, values = win.read()
            if event in (sg.WIN_CLOSED, 'Отмена'):
                break
            if event == 'Сохранить':
                name = values['-NAME-'].strip()
                surname = values['-SURNAME-'].strip()
                job = values['-JOB-']
                if not name or not surname or not job:
                    sg.popup_error('Заполните все поля')
                    continue
                self.db.add_employee(name, surname, job_dict[job])
                sg.popup('Сотрудник добавлен')
                break
        win.close()
        self.window['-EMP_TABLE-'].update(values=self.db.get_employees())
        self.cashiers = self.db.get_cashiers()
        self.window['-CASHIER-'].update(values=[c[1] for c in self.cashiers])

    # Вкладка должностей
    def create_jobs_tab(self):
        data = self.db.get_jobs()
        layout = [
            [sg.Table(values=data, headings=['ID', 'Название'], key='-JOB_TABLE-',
                     auto_size_columns=False, col_widths=[5, 40], justification='center',
                     num_rows=10, enable_events=True)],
            [sg.Button('Обновить', key='-REFRESH_JOB-'),
             sg.Text('Название:'), sg.Input(key='-JOB_NAME-', size=(30, 1)),
             sg.Button('Добавить', key='-ADD_JOB-'), sg.Button('Удалить', key='-DEL_JOB-')]
        ]
        return layout

    # Вкладка продаж
    def create_sale_tab(self):
        cashier_names = [c[1] for c in self.cashiers]
        
        cart_headings = ['ID', 'Товар', 'Цена', 'Кол-во', 'Сумма']
        
        left_col = [
            [sg.Text('Кассир:')],
            [sg.Combo(cashier_names, default_value=cashier_names[0] if cashier_names else '', 
                     key='-CASHIER-', size=(40, 1))],
            [sg.Text('_' * 60)],
            [sg.Text('Товар:')],
            [sg.Combo([p[1] for p in self.products_for_sale], key='-PRODUCT-', size=(40, 1), enable_events=True)],
            [sg.Text('Количество:'), sg.Input(key='-QTY-', size=(10, 1), default_text='1')],
            [sg.Button('Добавить в чек', size=(20, 1)), sg.Button('Обновить список', key='-REFRESH_PROD_LIST-')],
        ]
        
        right_col = [
            [sg.Table(values=[], headings=cart_headings, key='-CART_TABLE-',
                     auto_size_columns=False, col_widths=[5, 25, 10, 8, 12],
                     justification='center', num_rows=8)],
            [sg.Text('Итого: 0.00 руб.', key='-TOTAL-', font=('Arial', 12, 'bold'))],
            [sg.Button('Удалить из чека', key='-DEL_CART-'), sg.Button('Очистить чек', key='-CLEAR_CART-')],
            [sg.Button('ОФОРМИТЬ ПРОДАЖУ', key='-COMPLETE-', size=(30, 2), button_color=('white', 'green'))]
        ]
        
        layout = [[sg.Column(left_col), sg.VSeparator(), sg.Column(right_col)]]
        return layout

    def update_cart_display(self):
        cart_data = []
        total = 0
        for item in self.cart:
            item_sum = item[2] * item[3]
            total += item_sum
            cart_data.append([item[0], item[1], f"{item[2]:.2f}", item[3], f"{item_sum:.2f}"])
        self.window['-CART_TABLE-'].update(values=cart_data)
        self.window['-TOTAL-'].update(f'Итого: {total:.2f} руб.')

    def refresh_product_list(self):
        self.products_for_sale = self.db.get_products_for_sale()
        self.window['-PRODUCT-'].update(values=[p[1] for p in self.products_for_sale])

    # Вкладка с отчетами
    def create_report_tab(self):
        today = datetime.now()
        days = [str(i).zfill(2) for i in range(1, 32)]
        months = [str(i).zfill(2) for i in range(1, 13)]
        years = [str(i) for i in range(today.year-1, today.year+2)]
        
        layout = [
            [sg.Text('Дата:'),
             sg.Combo(days, default_value=str(today.day).zfill(2), key='-DAY-', size=(5, 1)),
             sg.Combo(months, default_value=str(today.month).zfill(2), key='-MONTH-', size=(5, 1)),
             sg.Combo(years, default_value=str(today.year), key='-YEAR-', size=(6, 1)),
             sg.Button('Сформировать отчет', key='-GEN_REPORT-')],
            [sg.Table(values=[], headings=['Товар', 'Продано', 'Цена', 'Выручка'],
                     key='-REPORT_TABLE-', auto_size_columns=False,
                     col_widths=[35, 10, 12, 15], justification='center', num_rows=12)],
            [sg.Text('Общая выручка: 0.00 руб.', key='-REVENUE-', font=('Arial', 12, 'bold'))]
        ]
        return layout

    def generate_report(self, day, month, year):
        date_str = f"{year}-{month}-{day}"
        rows = self.db.get_report(date_str)
        report_data = []
        total = 0
        for r in rows:
            report_data.append([r[0], r[1], f"{r[2]:.2f}", f"{r[3]:.2f}"])
            total += r[3]
        self.window['-REPORT_TABLE-'].update(values=report_data)
        self.window['-REVENUE-'].update(f'Общая выручка за {day}.{month}.{year}: {total:.2f} руб.')

    # процесс работы
    def run(self):
        while True:
            event, values = self.window.read()
            
            if event == sg.WIN_CLOSED:
                break
            
            # Товары
            elif event == '-REFRESH_PROD-':
                self.window['-PRODUCTS_TABLE-'].update(values=self.db.get_products())
            elif event == '-ADD_PROD-':
                self.products_window()
            elif event == '-EDIT_QTY-':
                selected = values['-PRODUCTS_TABLE-']
                if selected:
                    row = self.db.get_products()[selected[0]]
                    self.edit_qty_window(row)
            elif event == '-DEL_PROD-':
                selected = values['-PRODUCTS_TABLE-']
                if selected:
                    row = self.db.get_products()[selected[0]]
                    if sg.popup_yes_no(f"Удалить товар '{row[1]}'?") == 'Yes':
                        try:
                            self.db.delete_product(row[0])
                            self.window['-PRODUCTS_TABLE-'].update(values=self.db.get_products())
                        except:
                            sg.popup_error('Невозможно удалить: товар в продажах')
            
            # Категории
            elif event == '-REFRESH_CAT-':
                self.window['-CAT_TABLE-'].update(values=self.db.get_categories())
            elif event == 'Добавить' and values.get('-CAT_NAME-'):
                self.db.add_category(values['-CAT_NAME-'].strip())
                self.window['-CAT_NAME-'].update('')
                self.window['-CAT_TABLE-'].update(values=self.db.get_categories())
            elif event == '-DEL_CAT-':
                selected = values['-CAT_TABLE-']
                if selected:
                    row = self.db.get_categories()[selected[0]]
                    if sg.popup_yes_no(f"Удалить категорию '{row[1]}'?") == 'Yes':
                        try:
                            self.db.delete_category(row[0])
                            self.window['-CAT_TABLE-'].update(values=self.db.get_categories())
                        except:
                            sg.popup_error('Невозможно удалить: есть товары в категории')
            
            # Сотрудники
            elif event == '-REFRESH_EMP-':
                self.window['-EMP_TABLE-'].update(values=self.db.get_employees())
            elif event == '-ADD_EMP-':
                self.employee_window()
            elif event == '-DEL_EMP-':
                selected = values['-EMP_TABLE-']
                if selected:
                    row = self.db.get_employees()[selected[0]]
                    if sg.popup_yes_no(f"Удалить сотрудника '{row[1]} {row[2]}'?") == 'Yes':
                        try:
                            self.db.delete_employee(row[0])
                            self.window['-EMP_TABLE-'].update(values=self.db.get_employees())
                            self.cashiers = self.db.get_cashiers()
                            self.window['-CASHIER-'].update(values=[c[1] for c in self.cashiers])
                        except:
                            sg.popup_error('Невозможно удалить')
            
            # Должности
            elif event == '-REFRESH_JOB-':
                self.window['-JOB_TABLE-'].update(values=self.db.get_jobs())
            elif event == '-ADD_JOB-':
                if values.get('-JOB_NAME-'):
                    self.db.add_job(values['-JOB_NAME-'].strip())
                    self.window['-JOB_NAME-'].update('')
                    self.window['-JOB_TABLE-'].update(values=self.db.get_jobs())
            elif event == '-DEL_JOB-':
                selected = values['-JOB_TABLE-']
                if selected:
                    row = self.db.get_jobs()[selected[0]]
                    if sg.popup_yes_no(f"Удалить должность '{row[1]}'?") == 'Yes':
                        try:
                            self.db.delete_job(row[0])
                            self.window['-JOB_TABLE-'].update(values=self.db.get_jobs())
                        except:
                            sg.popup_error('Невозможно удалить')
            
            # Продажи
            elif event == '-REFRESH_PROD_LIST-':
                self.refresh_product_list()
            elif event == 'Добавить в чек':
                prod_text = values['-PRODUCT-']
                if not prod_text:
                    sg.popup('Выберите товар')
                    continue
                if not values['-CASHIER-']:
                    sg.popup('Выберите кассира')
                    continue
                    
                try:
                    qty = int(values['-QTY-'])
                    if qty <= 0:
                        sg.popup_error('Количество должно быть > 0')
                        continue
                except:
                    sg.popup_error('Некорректное количество')
                    continue
                
                for p in self.products_for_sale:
                    if p[1] == prod_text:
                        prod_id = p[0]
                        break
                
                conn = self.db.get_connection()
                prod = conn.execute("SELECT id_product, name_of_product, price, quantity_at_storage FROM products WHERE id_product = ?", 
                                    (prod_id,)).fetchone()
                conn.close()
                
                # Проверка остатка с учетом корзины
                in_cart = sum(item[3] for item in self.cart if item[0] == prod_id)
                if in_cart + qty > prod[3]:
                    sg.popup_error(f'Недостаточно на складе! Доступно: {prod[3]}, в корзине: {in_cart}')
                    continue
                
                found = False
                for i, item in enumerate(self.cart):
                    if item[0] == prod_id:
                        self.cart[i][3] += qty
                        found = True
                        break
                if not found:
                    self.cart.append([prod_id, prod[1], prod[2], qty])
                
                self.update_cart_display()
                self.refresh_product_list()
                self.window['-QTY-'].update('1')
                
            elif event == '-DEL_CART-':
                selected = values['-CART_TABLE-']
                if selected:
                    del self.cart[selected[0]]
                    self.update_cart_display()
                    self.refresh_product_list()
            elif event == '-CLEAR_CART-':
                if self.cart and sg.popup_yes_no('Очистить корзину?') == 'Yes':
                    self.cart = []
                    self.update_cart_display()
                    self.refresh_product_list()
            elif event == '-COMPLETE-':
                if not self.cart:
                    sg.popup('Корзина пуста')
                    continue
                cashier_name = values['-CASHIER-']
                cashier_id = next(c[0] for c in self.cashiers if c[1] == cashier_name)
                
                total = sum(item[2] * item[3] for item in self.cart)
                if sg.popup_yes_no(f'Оформить продажу на {total:.2f} руб.?') == 'Yes':
                    check_id, created_at = self.db.create_sale(cashier_id, 
                                                               [(item[0], item[3]) for item in self.cart])
                    
                    receipt = f"ЧЕК №{check_id}\n{'='*40}\nДата: {created_at}\nКассир: {cashier_name}\n{'-'*40}\n"
                    for item in self.cart:
                        receipt += f"{item[1]}\n  {item[3]} x {item[2]:.2f} = {item[2]*item[3]:.2f}\n"
                    receipt += f"{'-'*40}\nИТОГО: {total:.2f} руб.\n{'='*40}"
                    
                    sg.popup_scrolled(receipt, title='Продажа оформлена')
                    self.cart = []
                    self.update_cart_display()
                    self.refresh_product_list()
                    self.window['-PRODUCTS_TABLE-'].update(values=self.db.get_products())
            
            # Отчеты
            elif event == '-GEN_REPORT-':
                self.generate_report(values['-DAY-'], values['-MONTH-'], values['-YEAR-'])

        self.window.close()


if __name__ == '__main__':
    app = ShopApp()
    app.run()