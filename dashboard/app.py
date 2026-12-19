import streamlit as st
import pandas as pd

from database import get_connection
from queries import (
    get_network_metrics,
    get_routes_by_type,
    get_validations_by_date,
    get_validations_by_network_date,
    get_top_rail_stations,
    get_validations_by_weekday,
    get_validations_by_ticket,
    get_validations_by_line,
    get_disruption_metrics,
    get_disruption_collection_period,
    get_disrupted_routes_history,
    get_disrupted_routes_daily,
    get_disrupted_routes_current,
    get_gtfs_disruptions_by_line,
    get_disruptions_by_cause,
    get_disruptions_by_severity
)
from components.charts import (
    route_labels,
    plot_routes_by_type,
    plot_validations_by_network_date,
    plot_top_rail_stations,
    plot_validations_by_weekday,
    plot_validations_by_ticket,
    plot_validations_by_line,
    plot_disruption_ranking,
    plot_disrupted_routes_percentage,
    plot_ranking
)
from components.styles import apply_styles, page_heading, sidebar_navigation, PRIMARY, ALERT
from components.metrics import metric_card, metric_row
from components.monitoring import show_monitoring


st.set_page_config(
    page_title="Transports Paris Data",
    page_icon="🚇",
    layout="wide",
    initial_sidebar_state="expanded"
)

TRANSPORT_TYPES = {
    "Tous les modes": None,
    "Tramway": 0,
    "Métro": 1,
    "Train / RER": 2,
    "Bus": 3,
    "Ferry": 4,
    "Tramway à câble": 5,
    "Transport par câble": 6,
    "Funiculaire": 7
}


@st.cache_data(ttl=60)
def load_data():
    with get_connection() as conn:
        return {
            "network": get_network_metrics(conn),
            "routes_by_type": get_routes_by_type(conn),
            "validations_date": get_validations_by_date(conn),
            "validations_network_date": get_validations_by_network_date(conn),
            "rail_stations": get_top_rail_stations(conn),
            "validations_weekday": get_validations_by_weekday(conn),
            "validations_ticket": get_validations_by_ticket(conn),
            "validations_line": get_validations_by_line(conn),
            "disruption_metrics": get_disruption_metrics(conn),
            "disruption_period": get_disruption_collection_period(conn),
            "disrupted_history": get_disrupted_routes_history(conn),
            "disrupted_daily": get_disrupted_routes_daily(conn),
            "disrupted_current": get_disrupted_routes_current(conn),
            "disruptions_line": get_gtfs_disruptions_by_line(conn),
            "causes": get_disruptions_by_cause(conn),
            "severity": get_disruptions_by_severity(conn)
        }



apply_styles()
page = sidebar_navigation()

if page == "Qualité des données":
    show_monitoring()
    st.stop()

try:
    data = load_data()
except Exception as error:
    st.error(f"Impossible de charger les données dbt : {error}")
    st.stop()

network = data["network"].iloc[0]
validations = data["validations_date"]
network_dates = data["validations_network_date"]
common_days = (
    network_dates.pivot(index="jour", columns="network", values="total_validations")
    .reindex(columns=["Surface", "Ferre"])
    .dropna()
)
common_total = None
if not common_days.empty:
    common_total = common_days.sum().sum()
disruptions = data["disruption_metrics"].iloc[0]
collection = data["disruption_period"].iloc[0]
historical_period = "Période de collecte indisponible."
if collection["nb_snapshots"] > 0:
    historical_period = (
        f"Collecte PRIM : {collection['first_collected_local']:%d/%m/%Y %H:%M}"
        f" – {collection['last_collected_local']:%d/%m/%Y %H:%M}"
        f" · {int(collection['nb_snapshots'])} snapshots"
    )


def chart(fig):
    st.plotly_chart(fig, use_container_width=True, theme=None,
                    config={"displaylogo": False, "displayModeBar": "hover"})


def period_caption(frame, column="jour", prefix="Période"):
    if not frame.empty:
        st.caption(
            f"{prefix} : {frame[column].min():%d/%m/%Y} – "
            f"{frame[column].max():%d/%m/%Y}"
        )


def show_overview():
    page_heading(
        "Vue d’ensemble",
        "Structure du réseau, fréquentation et perturbations observées."
    )

    metric_row([
        ("Lignes GTFS", network["routes"], ""),
        ("Arrêts", network["stops"], ""),
        ("Trajets planifiés", network["trips"], ""),
    ])

    validation_note = "Aucune date commune disponible."
    if not common_days.empty:
        validation_note = (
            f"{common_days.index.min():%d/%m/%Y} – "
            f"{common_days.index.max():%d/%m/%Y} · "
            f"{len(common_days)} jours communs aux deux réseaux"
        )
    left, right = st.columns(2)
    with left:
        split = None
        if not common_days.empty:
            split = (common_days["Ferre"].sum(), common_days["Surface"].sum())
        metric_card(
            "Validations (deux réseaux)", common_total, validation_note,
            detailed=True, split=split
        )
    with right:
        metric_card(
            "Perturbations observées", disruptions["nb_disruptions"],
            historical_period, detailed=True
        )

    with st.container(border=False, key="panel_0"):
        st.subheader("Composition du réseau")
        st.caption("Nombre de lignes GTFS par mode de transport")
        chart(plot_routes_by_type(data["routes_by_type"]))
        with st.expander("Afficher le tableau des lignes"):
            st.dataframe(
                data["routes_by_type"][["transport_type", "nb_routes"]].rename(
                    columns={"transport_type": "Mode", "nb_routes": "Lignes"}
                ),
                hide_index=True,
                use_container_width=True,
            )


def show_validations():
    page_heading(
        "Fréquentation",
        "Actes de validation enregistrés sur les réseaux de surface et ferré."
    )
    st.caption(
        "Surface : bus et tramways (hors T4) · "
        "Ferré : métro, RER, Transilien et tramway T4. "
        "Les validations ne représentent pas des voyageurs uniques."
    )

    if network_dates.empty:
        st.info("Aucune donnée de fréquentation disponible.")
    else:
        items = []
        for network_name, label in [
            ("Surface", "Validations surface"), ("Ferre", "Validations ferrées")
        ]:
            rows = network_dates[network_dates["network"] == network_name]
            note = (
                f"{rows['jour'].min():%d/%m/%Y} – {rows['jour'].max():%d/%m/%Y}"
                if not rows.empty else "Aucune donnée disponible."
            )
            items.append(
                (label, rows["total_validations"].sum() if not rows.empty else None, note)
            )
        metric_row(items)

        with st.container(border=False, key="panel_2"):
            st.subheader("Évolution des validations par réseau")
            chart(plot_validations_by_network_date(network_dates))

    left, right = st.columns([1.2, 1])
    with left, st.container(border=False, key="panel_5"):
        st.subheader("Validations moyennes par jour de la semaine")
        period_caption(validations, prefix="Réseau de surface")
        chart(plot_validations_by_weekday(data["validations_weekday"]))

    with right, st.container(border=False, key="panel_6"):
        st.subheader("Répartition par titre de transport")
        period_caption(validations, prefix="Réseau de surface")
        chart(plot_validations_by_ticket(data["validations_ticket"]))

    with st.container(border=False, key="panel_3"):
        st.subheader("Top 10 des stations les plus fréquentées")
        stations = data["rail_stations"]
        if stations.empty:
            st.info("Aucune donnée ferroviaire disponible.")
        else:
            st.caption(
                f"{stations['date_debut'].min():%d/%m/%Y} – "
                f"{stations['date_fin'].max():%d/%m/%Y}"
                " · Réseau ferré, regroupement par zone de correspondance"
            )
            chart(plot_top_rail_stations(stations))

    with st.container(border=False, key="panel_4"):
        st.subheader("Top 10 des lignes par nombre de validations")
        period_caption(validations, prefix="Réseau de surface")
        chart(plot_validations_by_line(data["validations_line"]))


def show_disruptions():
    page_heading(
        "Perturbations",
        "Analyse des signalements PRIM et de leur impact sur le réseau."
    )
    metric_row([
        ("Perturbations observées", disruptions["nb_disruptions"], historical_period),
        ("Relevés PRIM", collection["nb_snapshots"], ""),
    ])
    st.caption(
        "Seules les perturbations de gravité PERTURBEE ou BLOQUANTE "
        "sont comptabilisées. Les simples informations sont exclues."
    )

    with st.container(border=False, key="panel_7"):
        st.subheader("Part des lignes perturbées par mode de transport")
        st.caption(
            "Pourcentage des lignes GTFS associées à au moins un signalement direct. "
            "Il ne s'agit pas d'un pourcentage de véhicules ni d'un taux de fiabilité."
        )
        display_mode = st.radio(
            "Période d'analyse",
            ["Historique", "Par jour", "Dernier relevé"],
            index=2,
            horizontal=True,
            key="disrupted_routes_period"
        )

        if display_mode == "Historique":
            percentage_data = data["disrupted_history"]
            st.caption(historical_period)
            st.caption("Lignes signalées au moins une fois depuis le début de la collecte, travaux programmés compris.")

        elif display_mode == "Par jour":
            daily = data["disrupted_daily"]
            dates = sorted(daily["observation_date"].dropna().unique(), reverse=True)
            if not dates:
                percentage_data = daily
            else:
                selected_day = st.selectbox(
                    "Journée observée",
                    dates,
                    format_func=lambda value: pd.Timestamp(value).strftime("%d/%m/%Y")
                )
                percentage_data = daily[daily["observation_date"] == selected_day]
                row = percentage_data.iloc[0]
                st.caption(
                    f"Collecte : {row['first_collected_local']:%d/%m/%Y %H:%M}"
                    f" – {row['last_collected_local']:%d/%m/%Y %H:%M}"
                    f" · {int(row['nb_snapshots'])} snapshots"
                )
            st.caption(
                "Lignes signalées au moins une fois lors des relevés de cette journée, "
                "y compris les travaux programmés. La couverture d'une journée peut être partielle."
            )

        else:
            percentage_data = data["disrupted_current"]
            if not percentage_data.empty:
                observed = percentage_data["observed_at_local"].iloc[0]
                st.caption(f"Dernier relevé : {observed:%d/%m/%Y à %H:%M:%S} (heure de Paris)")
            st.caption(
                "Lignes associées à une perturbation dont une période est active au dernier relevé. "
                "Indication issue de la dernière collecte PRIM, pas une mesure garantie en temps réel."
            )

        if percentage_data.empty:
            st.info("Aucune donnée disponible pour cette période.")
        else:
            chart(plot_disrupted_routes_percentage(percentage_data))
            st.dataframe(
                percentage_data[[
                    "transport_mode", "nb_disrupted_routes",
                    "nb_total_routes", "disruption_percentage"
                ]].rename(columns={
                    "transport_mode": "Mode",
                    "nb_disrupted_routes": "Lignes perturbées",
                    "nb_total_routes": "Lignes GTFS",
                    "disruption_percentage": "Part (%)"
                }),
                hide_index=True,
                use_container_width=True
            )

    with st.container(border=False, key="panel_8"):
        st.subheader("Classement des lignes")
        st.caption("Les classements et répartitions ci-dessous concernent l'ensemble de la période de collecte.")
        st.caption(
            "Classements fondés sur les perturbations PRIM observées dans les données collectées. "
            "Un zéro signifie qu'aucune perturbation directe n'a été associée dans ce modèle, "
            "pas que la ligne n'a jamais subi de perturbation."
        )
        mode = st.selectbox("Mode de transport", list(TRANSPORT_TYPES))
        line_data = data["disruptions_line"]
        route_type = TRANSPORT_TYPES[mode]

        if route_type is not None:
            line_data = line_data[line_data["route_type"] == route_type]

        line_data = line_data.dropna(subset=["nb_direct_disruptions"])
        if line_data.empty:
            st.info("Aucune ligne disponible pour ce filtre.")
        else:
            most = line_data.sort_values(
                ["nb_direct_disruptions", "route_id"], ascending=[False, True]
            ).head(10)
            st.markdown("**Lignes les plus perturbées**")
            st.caption(historical_period)
            chart(plot_disruption_ranking(most, ALERT))

            st.markdown("**Perturbations directes et impacts potentiels**")
            st.caption(historical_period)
            st.caption("Les deux mesures peuvent se recouper et ne doivent pas être additionnées.")
            details = route_labels(line_data)[[
                "route_label", "nb_direct_disruptions", "nb_potential_stop_disruptions"
            ]].sort_values("nb_direct_disruptions", ascending=False)
            st.dataframe(
                details.rename(columns={
                    "route_label": "Ligne",
                    "nb_direct_disruptions": "Perturbations directes",
                    "nb_potential_stop_disruptions": "Impacts potentiels aux arrêts"
                }),
                hide_index=True,
                use_container_width=True
            )

    with st.container(border=False, key="panel_9"):
        st.subheader("Répartition des perturbations — tous modes")
        st.caption(historical_period)
        left, right = st.columns(2)
        with left:
            st.markdown("**Par cause**")
            chart(plot_ranking(
                data["causes"], "disruption_cause", "nb_disruptions",
                "Perturbations", PRIMARY
            ))
        with right:
            st.markdown("**Par gravité**")
            chart(plot_ranking(
                data["severity"], "disruption_severity", "nb_disruptions",
                "Perturbations", ALERT
            ))


if page == "Vue d’ensemble":
    show_overview()
elif page == "Fréquentation":
    show_validations()
else:
    show_disruptions()
