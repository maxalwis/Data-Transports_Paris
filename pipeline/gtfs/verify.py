from pipeline.common.verify import verify_table


def verify_gtfs(conn, dataframes):
    """Verifie le chargement des donnees GTFS."""

    tables = ["routes", "stops", "trips", "stop_times"]

    for table in tables:
        verify_table(conn, table, len(dataframes[table]))

    print("Verification GTFS terminee avec succes !")
