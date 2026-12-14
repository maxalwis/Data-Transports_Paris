
import os
import pandas as pd

from database.connection import get_connection


def check_table(conn, filename, table):
    """Compare les colonnes GTFS et PostgreSQL."""

    file_path = os.path.join("data", "raw", "gtfs", filename)

    # Lecture des colonnes du fichier GTFS
    df = pd.read_csv(file_path, nrows=0)
    csv_columns = list(df.columns)

    # Recuperation des colonnes PostgreSQL
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = 'public'
            AND table_name = %s
            ORDER BY ordinal_position;
            """,
            (table,)
        )

        db_columns = [row[0] for row in cur.fetchall()]

    print(f"\n=== {table.upper()} ===")
    print("Colonnes GTFS :", csv_columns)
    print("Colonnes SQL :", db_columns)

    missing = [col for col in csv_columns if col not in db_columns]
    extra = [col for col in db_columns if col not in csv_columns]

    print("Colonnes absentes de SQL :", missing)
    print("Colonnes absentes du GTFS :", extra)

    if all(col in csv_columns for col in db_columns):
        print("Toutes les colonnes SQL existent dans le GTFS !")
    else:
        print("Certaines colonnes SQL sont absentes du GTFS !")


def main():
    """Verifie les structures des tables."""

    conn = get_connection()

    try:
        check_table(conn, "routes.txt", "routes")
        check_table(conn, "stops.txt", "stops")
        check_table(conn, "trips.txt", "trips")
        check_table(conn, "stop_times.txt", "stop_times")

    finally:
        conn.close()


if __name__ == "__main__":
    main()
