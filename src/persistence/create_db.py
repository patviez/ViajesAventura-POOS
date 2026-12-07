import os
from persistence.connection import get_engine, open_connection

SQL_DIR = os.path.join(os.path.dirname(__file__), "sql")


def _load_statements(engine):
    """Lee el script del motor activo (src/persistence/sql/schema_<motor>.sql)."""
    path = os.path.join(SQL_DIR, f"schema_{engine}.sql")
    with open(path, encoding="utf-8") as file:
        script = file.read()
    return [statement.strip() for statement in script.split(";") if statement.strip()]


def create_tables():
    engine = get_engine()
    if engine not in ("sqlite", "mysql"):
        raise ValueError(f"Motor no soportado: {engine}")

    connection = open_connection()
    try:
        cursor = connection.cursor()
        for statement in _load_statements(engine):
            cursor.execute(statement)
        connection.commit()
    finally:
        connection.close()
