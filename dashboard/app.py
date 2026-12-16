import streamlit as st

from database import get_connection
from queries import (
    get_routes_by_type,
    get_top_routes_by_stops,
    get_geographic_stats
)
from components.charts import plot_routes_by_type, plot_top_routes_by_stops

st.set_page_config(
    page_title="Transports Paris",
    page_icon="🚇",
    layout="wide"
)

st.title("🚇 Transports Paris")
st.subheader("Exploration des données de transport en Île-de-France")

try:
    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM routes")
            routes_count = cur.fetchone()[0]

            cur.execute("SELECT COUNT(*) FROM stops")
            stops_count = cur.fetchone()[0]

            cur.execute("SELECT COUNT(*) FROM trips")
            trips_count = cur.fetchone()[0]

        col1, col2, col3 = st.columns(3)

        col1.metric("Lignes", f"{routes_count:,}")
        col2.metric("Arrêts", f"{stops_count:,}")
        col3.metric("Trajets", f"{trips_count:,}")

        st.subheader("Répartition des transports")
        routes_by_type = get_routes_by_type(conn)
        fig = plot_routes_by_type(routes_by_type)
        st.plotly_chart(fig, use_container_width=True)

        st.subheader("Top 10 des lignes par nombre d'arrêts")
        top_routes = get_top_routes_by_stops(conn)
        fig = plot_top_routes_by_stops(top_routes)
        st.plotly_chart(fig, use_container_width=True)

        st.subheader("Statistiques géographiques")

        geo_stats = get_geographic_stats(conn).iloc[0]

        col1, col2, col3 = st.columns(3)

        col1.metric(
            "Arrêts géolocalisés",
            f"{geo_stats['total_stops']:,}"
        )

        col2.metric(
            "Latitude moyenne",
            f"{geo_stats['avg_latitude']:.4f}°"
        )

        col3.metric(
            "Longitude moyenne",
            f"{geo_stats['avg_longitude']:.4f}°"
        )

except Exception as error:
    st.error(f"Erreur de connexion à la base de données : {error}")
