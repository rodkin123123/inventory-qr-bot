import sqlite3

DB_NAME = "inventory.db"

# Учебный список ответственных сотрудников
EMPLOYEES = [
    "Иванов И.И.",
    "Петрова А.С.",
    "Сидоров К.В.",
    "Смирнова Е.Д."
]

def init_db():
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS equipment (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                inv_number TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                model TEXT NOT NULL,
                serial_number TEXT NOT NULL,
                location TEXT NOT NULL,
                employee TEXT NOT NULL
            )
        """)
        
        # Добавляем тестовые данные, если база пустая
        cursor.execute("SELECT COUNT(*) FROM equipment")
        if cursor.fetchone()[0] == 0:
            test_data = [
                ("INV-1001", "Ноутбук", "Lenovo ThinkPad T14", "SN987654321", "Кабинет 101", "Иванов И.И."),
                ("INV-1002", "Монитор", "Dell UltraSharp U2422H", "SN123456789", "Кабинет 204", "Петрова А.С.")
            ]
            cursor.executemany("""
                INSERT INTO equipment (inv_number, name, model, serial_number, location, employee)
                VALUES (?, ?, ?, ?, ?, ?)
            """, test_data)
        conn.commit()

def add_equipment(name, model, serial_number, location, employee):
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO equipment (inv_number, name, model, serial_number, location, employee)
            VALUES ('TEMP', ?, ?, ?, ?, ?)
        """, (name, model, serial_number, location, employee))
        item_id = cursor.lastrowid
        # Генерируем уникальный инвентарный номер на основе ID
        inv_number = f"INV-{1000 + item_id}"
        cursor.execute("UPDATE equipment SET inv_number = ? WHERE id = ?", (inv_number, item_id))
        conn.commit()
        return inv_number

def get_equipment_by_inv(inv_number):
    with sqlite3.connect(DB_NAME) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM equipment WHERE inv_number = ?", (inv_number,))
        return cursor.fetchone()

def get_all_equipment():
    with sqlite3.connect(DB_NAME) as conn:
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM equipment")
        return cursor.fetchall()

def update_equipment_field(inv_number, field, value):
    allowed_fields = {"name", "model", "serial_number", "location", "employee"}
    if field not in allowed_fields:
        return
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute(f"UPDATE equipment SET {field} = ? WHERE inv_number = ?", (value, inv_number))
        conn.commit()
