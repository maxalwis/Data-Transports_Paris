from psycopg import sql

def verify_table(conn, df, table):
    """Compare le nombre de lignes Pandas et PostgreSQL."""

    query = sql.SQL("SELECT COUNT(*) FROM {}").format(
        sql.Identifier(table)
    )

    with conn.cursor() as cur:
        cur.execute(query)
        result = cur.fetchone()

    expected_count = len(df)
    actual_count = result[0]

    if expected_count != actual_count:
        print(
            f"Erreur {table} : attendu {expected_count}, "
            f"trouve {actual_count}."
        )
        return False

    print(f"{table} : {actual_count} lignes verifiees.")
    return True



def verify_load(conn, dataframes):
    """Verifie les volumes des tables PostgreSQL."""

    routes_ok = verify_table(conn, dataframes["routes"], "routes")
    stops_ok = verify_table(conn, dataframes["stops"], "stops")
    trips_ok = verify_table(conn, dataframes["trips"], "trips")
    stop_times_ok = verify_table(
        conn, dataframes["stop_times"], "stop_times"
    )
    validations_ok = verify_table(
        conn, dataframes["validations"], "validations"
    )

    if not all([
        routes_ok,
        stops_ok,
        trips_ok,
        stop_times_ok,
        validations_ok
    ]):
        raise ValueError("Les volumes charges ne correspondent pas.")

    print("Verification du chargement terminee avec succes !")
