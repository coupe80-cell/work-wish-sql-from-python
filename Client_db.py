import psycopg2
from psycopg2 import sql

# Настройки подключения
DB_CONFIG = {
    "dbname": "client_db",
    "user": "postgres",
    "password": "A12345a",
    "host": "localhost"
}


def create_db():
    conn = psycopg2.connect(**DB_CONFIG)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS clients (
            id SERIAL PRIMARY KEY,
            name TEXT NOT NULL,
            surname TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS phones (
            id SERIAL PRIMARY KEY,
            client_id INTEGER NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
            phone TEXT NOT NULL
        )
    """)
    conn.commit()
    conn.close()


def add_client(name, surname, email):
    conn = psycopg2.connect(**DB_CONFIG)
    cursor = conn.cursor()
    try:
        cursor.execute(
            "INSERT INTO clients (name, surname, email) VALUES (%s, %s, %s) RETURNING id",
            (name, surname, email)
        )
        client_id = cursor.fetchone()[0]
        conn.commit()
    except psycopg2.errors.UniqueViolation:
        print(f"Клиент с email {email} уже существует.")
        client_id = None
    finally:
        conn.close()
    return client_id


def add_phone(client_id, phone):
    conn = psycopg2.connect(**DB_CONFIG)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO phones (client_id, phone) VALUES (%s, %s)",
        (client_id, phone)
    )
    conn.commit()
    conn.close()


def update_client(client_id, name=None, surname=None, email=None):
    conn = psycopg2.connect(**DB_CONFIG)
    cursor = conn.cursor()
    updates = []
    params = []
    if name is not None:
        updates.append("name = %s")
        params.append(name)
    if surname is not None:
        updates.append("surname = %s")
        params.append(surname)
    if email is not None:
        updates.append("email = %s")
        params.append(email)
    if not updates:
        return
    params.append(client_id)
    query = sql.SQL("UPDATE clients SET {} WHERE id = %s").format(
        sql.SQL(', ').join(map(sql.SQL, updates))
    )
    try:
        cursor.execute(query, params)
        conn.commit()
    except psycopg2.errors.UniqueViolation:
        print(f"Email {email} уже занят.")
    finally:
        conn.close()


def delete_phone(client_id, phone):
    conn = psycopg2.connect(**DB_CONFIG)
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM phones WHERE client_id = %s AND phone = %s",
        (client_id, phone)
    )
    conn.commit()
    conn.close()


def delete_client(client_id):
    conn = psycopg2.connect(**DB_CONFIG)
    cursor = conn.cursor()
    cursor.execute("DELETE FROM clients WHERE id = %s", (client_id,))
    conn.commit()
    conn.close()


def find_clients(name=None, surname=None, email=None, phone=None):
    conn = psycopg2.connect(**DB_CONFIG)
    cursor = conn.cursor()

    query = """
        SELECT c.id, c.name, c.surname, c.email, p.phone
        FROM clients c
        LEFT JOIN phones p ON c.id = p.client_id
        WHERE 1 = 1 \
    """

    params = []

    if name:
        query += " AND c.name ILIKE %s"
        params.append(f"%{name}%")
    if surname:
        query += " AND c.surname ILIKE %s"
        params.append(f"%{surname}%")
    if email:
        query += " AND c.email ILIKE %s"
        params.append(f"%{email}%")
    if phone:
        query += " AND p.phone ILIKE %s"
        params.append(f"%{phone}%")

    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()


    clients = {}
    for row in rows:
        cid, name, surname, email, phone_num = row
        if cid not in clients:
            clients[cid] = {
                'id': cid,
                'name': name,
                'surname': surname,
                'email': email,
                'phones': []
            }
        if phone_num:
            clients[cid]['phones'].append(phone_num)

    return list(clients.values())



if __name__ == '__main__':
    create_db()

    # Добавляем клиентов
    id1 = add_client('Иван', 'Иванов', 'ivanov@ya.com')
    id2 = add_client('Пётр', 'Петров', 'petrov@ya.com')

    # Добавляем телефоны
    add_phone(id1, '+79001112233')
    add_phone(id1, '+79001112244')
    add_phone(id2, '+79002223344')

    # Меняем данные клиента
    update_client(id1, email='ivanov_new@mail.com')

    # Удаляем телефон
    delete_phone(id1, '+79001112244')

    # Поиск клиентов
    print("Поиск по фамилии 'Иванов':")
    for c in find_clients(surname='Иванов'):
        print(c)

    print("\nПоиск по телефону '+79002223344':")
    for c in find_clients(phone='+79002223344'):
        print(c)

    # Удаляем клиента
    delete_client(id2)