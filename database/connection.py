import os
import psycopg
from dotenv import load_dotenv


def get_connection():
    """Etablit une connexion a PostgreSQL."""

    load_dotenv(override=False)

    conn = psycopg.connect(
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT"),
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD")
    )

    return conn


def main():
    """Teste la connexion PostgreSQL."""

    try:
        conn = get_connection()

        print("Connexion PostgreSQL reussie !")

        with conn.cursor() as cur:
            cur.execute("SELECT version();")
            version = cur.fetchone()
            print(version[0])

        conn.close()

    except psycopg.Error as error:
        print(f"Erreur PostgreSQL : {error}")


if __name__ == "__main__":
    main()
