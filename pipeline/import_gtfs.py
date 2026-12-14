
import os
import psycopg
from database.connection import get_connection


def import_file(conn, filename, table):
    """Importe un fichier GTFS dans une table PostgreSQL."""

    file_path = os.path.join("data", "raw", "gtfs", filename)

    with conn.cursor() as cur:
        with cur.copy(
            f"COPY {table} FROM STDIN WITH (FORMAT CSV, HEADER TRUE)"
        ) as copy:
            with open(file_path, "r", encoding="utf-8") as file:
                while data := file.read(1024 * 1024):
                    copy.write(data)


def main():
    """Importe les premieres tables GTFS."""

    conn = get_connection()

    try:
        import_file(conn, "routes.txt", "routes")
        import_file(conn, "stops.txt", "stops")

        conn.commit()
        print("Importation terminee !")

    except Exception as error:
        conn.rollback()
        print(f"Erreur d'importation : {error}")

    finally:
        conn.close()


if __name__ == "__main__":
    main()
