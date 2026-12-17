from psycopg import sql


def verify_table(conn, table, expected_count):
    """Verifie le nombre de lignes chargees dans une table."""

    with conn.cursor() as cur:
        cur.execute(
            sql.SQL("SELECT COUNT(*) FROM {}").format(
                sql.Identifier(table)
            )
        )

        actual_count = cur.fetchone()[0]

    if actual_count != expected_count:
        raise ValueError(
            f"{table} : {actual_count} lignes trouvees, "
            f"{expected_count} attendues."
        )

    print(f"{table} : {actual_count} lignes verifiees.")
