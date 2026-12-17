import os
import tempfile

from time import perf_counter
from psycopg import sql


def load_dataframe(conn, df, table, columns):
    """Charge un DataFrame dans une table PostgreSQL."""

    start = perf_counter()

    df = df.loc[:, columns]

    with tempfile.NamedTemporaryFile(
        suffix=".csv", delete=False
    ) as temp:
        temp_path = temp.name

    try:
        csv_start = perf_counter()

        df.to_csv(
            temp_path,
            index=False,
            header=False,
            chunksize=100_000
        )

        print(
            f"[TIMER] {table} CSV : "
            f"{perf_counter() - csv_start:.2f}s",
            flush=True
        )

        copy_query = sql.SQL(
            "COPY {} ({}) FROM STDIN WITH (FORMAT CSV)"
        ).format(
            sql.Identifier(table),
            sql.SQL(", ").join(map(sql.Identifier, columns))
        )

        copy_start = perf_counter()

        with conn.cursor() as cur:
            with cur.copy(copy_query) as copy:
                with open(
                    temp_path, "r", encoding="utf-8"
                ) as file:
                    while True:
                        data = file.read(1024 * 1024)

                        if not data:
                            break

                        copy.write(data)

        print(
            f"[TIMER] {table} COPY : "
            f"{perf_counter() - copy_start:.2f}s",
            flush=True
        )

        print(
            f"{table} : {len(df)} lignes chargees "
            f"en {perf_counter() - start:.2f}s.",
            flush=True
        )

    finally:
        os.unlink(temp_path)
