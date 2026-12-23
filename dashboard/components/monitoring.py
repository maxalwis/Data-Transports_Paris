import pandas as pd
import plotly.express as px
import streamlit as st

from dashboard.database import get_connection
from dashboard.queries import get_monitoring_history, get_monitoring_latest
from dashboard.components.styles import page_heading, PRIMARY, SURFACE
from dashboard.components.metrics import metric_row
from dashboard.components.charts import style_figure


PIPELINES = {
    "gtfs": "GTFS",
    "validations": "Fréquentation",
    "disruptions": "Perturbations PRIM"
}


@st.cache_data(ttl=60)
def load_monitoring():
    with get_connection() as conn:
        return get_monitoring_history(conn), get_monitoring_latest(conn)


def format_date(value):
    date = pd.to_datetime(value, utc=True, errors="coerce")
    if pd.isna(date):
        return "—"
    return date.tz_convert("Europe/Paris").strftime("%d/%m/%Y à %H:%M:%S")


def latest_run(data, pipeline, stage, status=None):
    rows = data[
        (data["pipeline_name"] == pipeline)
        & (data["stage"] == stage)
    ]

    if status is not None:
        rows = rows[rows["status"] == status]

    if rows.empty:
        return None

    return rows.sort_values(
        ["started_at", "id"], ascending=False
    ).iloc[0]


def show_quality(quality):
    if not quality:
        st.info("Aucune métrique de qualité disponible.")
        return

    if "key_checks" in quality:
        rows = []

        for name, check in quality["key_checks"].items():
            rows.append({
                "Contrôle": name,
                "Valeurs manquantes": sum(
                    check.get("missing_values", {}).values()
                ),
                "Doublons": check.get("duplicate_rows"),
                "Références invalides": check.get("invalid_references")
            })

        st.dataframe(
            pd.DataFrame(rows),
            hide_index=True,
            use_container_width=True
        )
        return

    summary = []
    missing = []

    for dataset, indicators in quality.items():
        row = {"Dataset": dataset}

        labels = {
            "rows_before": "Lignes avant",
            "rows_after": "Lignes après",
            "duplicates_removed": "Doublons supprimés",
            "duplicate_rows": "Doublons détectés",
            "non_numeric_validations": "Validations non numériques"
        }

        for key, label in labels.items():
            if key in indicators:
                row[label] = indicators[key]

        if len(row) > 1:
            summary.append(row)

        for column, count in indicators.get(
            "missing_values", {}
        ).items():
            missing.append({
                "Dataset": dataset,
                "Colonne": column,
                "Valeurs manquantes": count
            })

    if summary:
        st.dataframe(
            pd.DataFrame(summary),
            hide_index=True,
            use_container_width=True
        )

    if missing:
        st.markdown("**Valeurs manquantes par colonne**")
        st.dataframe(
            pd.DataFrame(missing),
            hide_index=True,
            use_container_width=True
        )


def show_monitoring(snapshot=None):
    page_heading(
        "Qualité des données",
        "Suivi des pipelines ETL, des modèles dbt et de l'intégrité des données."
    )

    try:
        history, latest = snapshot if snapshot is not None else load_monitoring()
    except Exception:
        st.error("Impossible de charger les données de monitoring.")
        return

    success = int(history["status"].eq("SUCCESS").sum())
    failed = int(history["status"].eq("FAILED").sum())
    running = int(history["status"].eq("RUNNING").sum())
    completed = success + failed

    rate = (
        f"{100 * success / completed:.1f} % de réussite"
        if completed else "Aucune exécution terminée"
    )

    st.caption("Indicateurs des 30 jours précédant l’export" if snapshot is not None
               else "Indicateurs des 30 derniers jours")

    metric_row([
        ("Exécutions", len(history), "ETL et dbt"),
        ("Réussites", success, rate),
        ("Échecs", failed, "Exécutions en erreur"),
        ("Non terminées", running, "Statut RUNNING")
    ])

    with st.container(border=False, key="panel_monitoring_status"):
        st.subheader("État des pipelines")

        rows = []

        for pipeline, label in PIPELINES.items():
            for stage in ("etl", "dbt"):
                run = latest_run(latest, pipeline, stage)
                last_success = latest_run(
                    latest, pipeline, stage, "SUCCESS"
                )

                rows.append({
                    "Pipeline": label,
                    "Étape": stage.upper(),
                    "Statut": run["status"] if run is not None else "—",
                    "Dernière réussite": format_date(
                        last_success["finished_at"]
                    ) if last_success is not None else "—"
                })

        st.dataframe(
            pd.DataFrame(rows),
            hide_index=True,
            use_container_width=True
        )

        st.caption(
            "Une exécution RUNNING peut correspondre à une tâche "
            "active ou interrompue."
        )

    with st.container(border=False, key="panel_monitoring_duration"):
        heading_col, filter_col = st.columns([2, 1])

        with heading_col:
            st.subheader("Évolution des durées d'exécution")
            st.caption("Exécutions réussies des 30 jours précédant l’export"
                       if snapshot is not None else "Exécutions réussies des 30 derniers jours")

        with filter_col:
            pipeline = st.selectbox(
                "Pipeline à analyser",
                list(PIPELINES),
                format_func=lambda value: PIPELINES[value],
                key="monitoring_pipeline"
            )

        durations = history[
            (history["pipeline_name"] == pipeline)
            & (history["status"] == "SUCCESS")
        ].dropna(subset=["duration_seconds"]).copy()

        if durations.empty:
            st.info("Aucune durée disponible.")
        else:
            durations["date"] = pd.to_datetime(
                durations["started_at"], utc=True
            ).dt.tz_convert("Europe/Paris")

            durations["stage"] = durations["stage"].str.upper()
            durations = durations.sort_values("date")

            fig = px.line(
                durations,
                x="date",
                y="duration_seconds",
                color="stage",
                markers=True,
                color_discrete_map={
                    "ETL": PRIMARY,
                    "DBT": SURFACE
                },
                labels={
                    "date": "Date",
                    "duration_seconds": "Durée (secondes)",
                    "stage": "Étape"
                }
            )

            st.plotly_chart(
                style_figure(fig),
                use_container_width=True,
                theme=None
            )

    with st.container(border=False, key="panel_monitoring_quality"):
        st.subheader("Qualité du dernier chargement réussi")

        run = latest_run(latest, pipeline, "etl", "SUCCESS")

        if run is None:
            st.info("Aucun chargement réussi disponible.")
        else:
            st.caption(format_date(run["finished_at"]))
            metrics = run["metrics"] or {}

            if metrics.get("source_updated_at"):
                st.caption(
                    "Actualisation source PRIM : "
                    + format_date(metrics["source_updated_at"])
                )

            if metrics.get("rows"):
                row_type = metrics.get("row_count_type")

                st.markdown(
                    "**Lignes vérifiées**"
                    if row_type == "verified"
                    else "**Lignes traitées**"
                )

                st.dataframe(
                    pd.DataFrame([
                        {"Dataset": name, "Lignes": count}
                        for name, count in metrics["rows"].items()
                    ]),
                    hide_index=True,
                    use_container_width=True
                )

            show_quality(metrics.get("quality", {}))

    with st.container(border=False, key="panel_monitoring_dbt"):
        st.subheader("Résultats des tests dbt")

        run = latest_run(latest, pipeline, "dbt")

        if run is None:
            st.info("Aucune exécution dbt disponible.")
        else:
            st.caption(
                f"Statut : {run['status']} · "
                + format_date(run["started_at"])
            )

            metrics = run["metrics"] or {}
            statuses = metrics.get("test_status_counts", {})

            if metrics.get("artifact_available"):
                metric_row([
                    ("Tests exécutés ou recensés",
                     metrics.get("tests_total", 0), ""),
                    ("Tests réussis", statuses.get("pass", 0), ""),
                    ("Tests échoués", statuses.get("fail", 0), ""),
                    ("Autres statuts", sum(
                        count for status, count in statuses.items()
                        if status not in ("pass", "fail")
                    ), "")
                ])
            else:
                st.info("Résultats détaillés non disponibles.")

    with st.container(border=False, key="panel_monitoring_history"):
        st.subheader("Historique des exécutions")

        rows = history[
            history["pipeline_name"] == pipeline
        ].head(100).copy()

        rows["started_at"] = rows["started_at"].map(format_date)

        st.dataframe(
            rows[[
                "stage", "started_at", "status", "duration_seconds"
            ]].rename(columns={
                "stage": "Étape",
                "started_at": "Date",
                "status": "Statut",
                "duration_seconds": "Durée (s)"
            }),
            hide_index=True,
            use_container_width=True
        )
