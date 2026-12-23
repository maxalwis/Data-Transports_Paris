import pandas as pd


def read_query(conn, query):
    """Exécute une requête SQL et retourne un DataFrame."""
    with conn.cursor() as cur:
        cur.execute(query)
        columns = list(map(lambda column: column.name, cur.description))
        return pd.DataFrame(cur.fetchall(), columns=columns)


def get_network_metrics(conn):
    return read_query(conn, """
        SELECT
            (SELECT COUNT(*) FROM analytics.stg_routes) AS routes,
            (SELECT COUNT(*) FROM analytics.stg_stops) AS stops,
            (SELECT COUNT(*) FROM analytics.stg_trips) AS trips;
    """)


def get_routes_by_type(conn):
    return read_query(conn, """
        SELECT route_type, transport_type, nb_routes
        FROM analytics.mart_routes_by_type
        ORDER BY nb_routes DESC;
    """)


def get_validations_by_date(conn):
    return read_query(conn, """
        SELECT jour, total_validations
        FROM analytics.mart_validations_by_date
        ORDER BY jour;
    """)


def get_validations_by_line(conn):
    return read_query(conn, """
        SELECT code_stif_trns, code_stif_res, code_stif_ligne,
               line_name, total_validations
        FROM analytics.mart_validations_by_line
        WHERE total_validations IS NOT NULL
        ORDER BY total_validations DESC, code_stif_trns,
                 code_stif_res, code_stif_ligne
        LIMIT 10;
    """)


def get_disruption_metrics(conn):
    return read_query(conn, """
        SELECT COUNT(DISTINCT prim_id) AS nb_disruptions
        FROM analytics.int_disruptions_unique;
    """)


def get_gtfs_disruptions_by_line(conn):
    return read_query(conn, """
        SELECT route_id, route_short_name, route_long_name, route_type,
               nb_direct_disruptions, nb_potential_stop_disruptions
        FROM analytics.mart_gtfs_disruptions_by_line
        ORDER BY route_id;
    """)


def get_disruptions_by_cause(conn):
    return read_query(conn, """
        SELECT disruption_cause, nb_disruptions
        FROM analytics.mart_disruptions_by_cause
        ORDER BY nb_disruptions DESC;
    """)


def get_disruptions_by_severity(conn):
    return read_query(conn, """
        SELECT disruption_severity, nb_disruptions
        FROM analytics.mart_disruptions_by_severity
        ORDER BY nb_disruptions DESC;
    """)


def get_validations_by_weekday(conn):
    return read_query(conn, """
        SELECT weekday, weekday_name, avg_validations, nb_days
        FROM analytics.mart_validations_by_weekday
        ORDER BY weekday;
    """)


def get_validations_by_ticket(conn):
    return read_query(conn, """
        SELECT ticket_category, total_validations
        FROM analytics.mart_validations_by_ticket
        ORDER BY total_validations DESC;
    """)


def get_validations_by_network_date(conn):
    return read_query(conn, """
        SELECT jour, network, total_validations
        FROM analytics.mart_validations_by_network_date
        ORDER BY jour, network;
    """)


def get_top_rail_stations(conn):
    return read_query(conn, """
        SELECT id_zdc, station_name, total_validations, date_debut, date_fin
        FROM analytics.mart_validations_rail_by_station
        WHERE total_validations IS NOT NULL
        ORDER BY total_validations DESC, id_zdc
        LIMIT 10;
    """)


def get_disruption_collection_period(conn):
    return read_query(conn, """
        SELECT
            MIN(collected_at) AT TIME ZONE 'Europe/Paris' AS first_collected_local,
            MAX(collected_at) AT TIME ZONE 'Europe/Paris' AS last_collected_local,
            COUNT(collected_at) AS nb_snapshots
        FROM analytics.stg_disruption_snapshots;
    """)


def get_disrupted_routes_history(conn):
    return read_query(conn, """
        SELECT transport_mode, nb_total_routes, nb_disrupted_routes,
               disruption_percentage
        FROM analytics.mart_disrupted_routes_by_type
        ORDER BY disruption_percentage DESC;
    """)


def get_disrupted_routes_daily(conn):
    return read_query(conn, """
        SELECT observation_date, transport_mode, nb_total_routes,
               nb_disrupted_routes, disruption_percentage, nb_snapshots,
               first_collected_at AT TIME ZONE 'Europe/Paris' AS first_collected_local,
               last_collected_at AT TIME ZONE 'Europe/Paris' AS last_collected_local
        FROM analytics.mart_disrupted_routes_by_day_type
        ORDER BY observation_date DESC, disruption_percentage DESC;
    """)


def get_disrupted_routes_current(conn):
    return read_query(conn, """
        SELECT observed_at_local, transport_mode, nb_total_routes,
               nb_disrupted_routes, disruption_percentage
        FROM analytics.mart_disrupted_routes_current
        ORDER BY disruption_percentage DESC;
    """)


def get_monitoring_history(conn):
    """Recupere les executions des 30 derniers jours."""
    return read_query(conn, """
        SELECT
            id, pipeline_name, stage, started_at,
            finished_at, duration_seconds, status, metrics
        FROM monitoring.pipeline_runs
        WHERE pipeline_name IN (
            'gtfs', 'validations', 'disruptions'
        )
        AND started_at >= NOW() - INTERVAL '30 days'
        ORDER BY started_at DESC, id DESC;
    """)


def get_monitoring_latest(conn):
    """Recupere les dernieres executions par pipeline et statut."""
    return read_query(conn, """
        SELECT DISTINCT ON (pipeline_name, stage, status)
            id, pipeline_name, stage, started_at,
            finished_at, duration_seconds, status, metrics
        FROM monitoring.pipeline_runs
        WHERE pipeline_name IN (
            'gtfs', 'validations', 'disruptions'
        )
        ORDER BY
            pipeline_name, stage, status,
            started_at DESC, id DESC;
    """)


# Les mêmes requêtes alimentent le dashboard local et l'export de démonstration.
ANALYTICS_QUERIES = {
    "network": get_network_metrics,
    "routes_by_type": get_routes_by_type,
    "validations_date": get_validations_by_date,
    "validations_network_date": get_validations_by_network_date,
    "rail_stations": get_top_rail_stations,
    "validations_weekday": get_validations_by_weekday,
    "validations_ticket": get_validations_by_ticket,
    "validations_line": get_validations_by_line,
    "disruption_metrics": get_disruption_metrics,
    "disruption_period": get_disruption_collection_period,
    "disrupted_history": get_disrupted_routes_history,
    "disrupted_daily": get_disrupted_routes_daily,
    "disrupted_current": get_disrupted_routes_current,
    "disruptions_line": get_gtfs_disruptions_by_line,
    "causes": get_disruptions_by_cause,
    "severity": get_disruptions_by_severity,
}

MONITORING_QUERIES = {
    "monitoring_history": get_monitoring_history,
    "monitoring_latest": get_monitoring_latest,
}


def get_dashboard_data(conn):
    """Charge les résultats analytiques des pages réseau, fréquentation et perturbations."""
    return {name: query(conn) for name, query in ANALYTICS_QUERIES.items()}
