
from database.connection import get_connection


def main():
    """Cree les tables de la base de donnees."""

    conn = get_connection()

    try:
        with conn.cursor() as cur:
            with open("database/sql/create_tables.sql", "r") as file:
                sql_script = file.read()

            cur.execute(sql_script)

        conn.commit()
        print("Tables creees avec succes !")

    except Exception as error:
        conn.rollback()
        print(f"Erreur : {error}")

    finally:
        conn.close()


if __name__ == "__main__":
    main()
