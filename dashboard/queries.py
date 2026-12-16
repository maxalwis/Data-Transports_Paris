import pandas as pd

def get_routes_by_type(conn):
    """Return the number of routes grouped by transport type."""
    query = """
        SELECT route_type, COUNT(*) AS total
        FROM routes
        GROUP BY route_type
        ORDER BY route_type;
    """

    return pd.read_sql_query(query, conn)



def get_top_routes_by_stops(conn):
    """Return the 10 routes with the most stops."""

    query = """
        SELECT
            route_short_name,
            route_long_name,
            total_stops
        FROM mv_top_routes_by_stops
        ORDER BY total_stops DESC
        LIMIT 10;
    """

    return pd.read_sql_query(query, conn)

def get_geographic_stats(conn):
    """Return geographic statistics for all stops."""

    query = """
        SELECT
            COUNT(*) AS total_stops,
            AVG(stop_lat) AS avg_latitude,
            AVG(stop_lon) AS avg_longitude,
            MIN(stop_lat) AS min_latitude,
            MAX(stop_lat) AS max_latitude,
            MIN(stop_lon) AS min_longitude,
            MAX(stop_lon) AS max_longitude
        FROM stops;
    """

    return pd.read_sql_query(query, conn)
