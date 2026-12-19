import pandas as pd
import plotly.express as px

from components.styles import PRIMARY, SURFACE, RAIL, ALERT, TEXT, MUTED, PALETTE


def format_number(value):
    if pd.isna(value):
        return "—"
    return f"{value:,.0f}".replace(",", " ")


def route_labels(df):
    df = df.copy()
    short = df["route_short_name"].fillna("").str.strip()
    long = df["route_long_name"].fillna("").str.strip()
    df["route_label"] = short.mask(short.eq("") | short.str.lower().eq("soir"), long)
    df["route_label"] = df["route_label"].mask(df["route_label"].eq(""), df["route_id"])
    duplicates = df["route_label"].duplicated(keep=False)
    df.loc[duplicates, "route_label"] = (
        df.loc[duplicates, "route_label"] + " · " +
        df.loc[duplicates, "route_id"].str.replace("IDFM:", "", regex=False)
    )
    return df


def style_figure(fig, height=360):
    fig.update_layout(
        template="plotly_white",
        height=height,
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        margin=dict(l=8, r=56, t=18, b=24),
        font=dict(family="Inter, Arial, sans-serif", size=12, color=TEXT),
        legend_title_text="",
        legend=dict(orientation="h", y=-0.16, x=0),
        hoverlabel=dict(bgcolor="#FFFFFF", font_color=TEXT),
        separators=", "
    )
    horizontal = any(
        trace.type == "bar" and trace.orientation == "h"
        for trace in fig.data
    )
    fig.update_xaxes(showgrid=horizontal, gridcolor="#EDF0F4",
                     zeroline=False, automargin=True, tickfont=dict(color=MUTED))
    fig.update_yaxes(showgrid=not horizontal, gridcolor="#EDF0F4",
                     zeroline=False, automargin=True, tickfont=dict(color=MUTED))
    if horizontal:
        # Espacement des libelles a gauche
        fig.update_yaxes(
            ticklabelposition="outside",
            ticklabelstandoff=12
        )

        # Marges autour du graphique
        fig.update_layout(
            margin=dict(l=8, r=120, t=32, b=30)
        )

        # Espacement des valeurs avec les libelles natifs
        for trace in fig.data:
            if (
                trace.type == "bar"
                and trace.orientation == "h"
                and trace.textposition == "outside"
            ):
                template = trace.texttemplate or "%{text}"
                trace.texttemplate = "\u200b\u00a0\u00a0" + template

    return fig


def plot_routes_by_type(df):
    df = df.copy()
    df["nb_routes"] = pd.to_numeric(df["nb_routes"])
    df = df.sort_values("nb_routes", ascending=True)
    colors = [PRIMARY if value == 3 else "#A4A0F4" for value in df["route_type"]]
    fig = px.bar(
        df, x="nb_routes", y="transport_type", orientation="h",
        text="nb_routes",
        labels={"nb_routes": "Lignes", "transport_type": ""}
    )
    fig.update_traces(
        marker_color=colors, textposition="outside", texttemplate="%{x:,.0f}",
        cliponaxis=False,
        hovertemplate="%{y} : %{x:,.0f} lignes<extra></extra>"
    )
    fig.update_yaxes(type="category", categoryorder="array",
                     categoryarray=df["transport_type"].tolist())
    fig.update_xaxes(rangemode="tozero")
    fig = style_figure(fig, height=max(250, len(df) * 35 + 55))
    fig.update_layout(bargap=.45)
    return fig


def plot_ranking(df, label, value, axis_title, color=PRIMARY):
    df = df.copy()
    df[value] = pd.to_numeric(df[value])
    df = df.sort_values(value, ascending=True)
    fig = px.bar(
        df,
        x=value,
        y=label,
        orientation="h",
        text=value,
        labels={value: axis_title, label: ""}
    )
    fig.update_traces(
        marker_color=color,
        marker_line_width=0,
        texttemplate="%{x:,.0f}",
        textposition="outside",
        cliponaxis=False
    )
    fig.update_yaxes(
        type="category",
        categoryorder="array",
        categoryarray=df[label].tolist()
    )
    fig.update_xaxes(rangemode="tozero")
    fig = style_figure(fig, height=max(290, len(df) * 32 + 65))
    fig.update_layout(bargap=.32)
    return fig


def plot_top_routes_by_stops(df):
    df = route_labels(df)
    return plot_ranking(df, "route_label", "nb_stops", "Nombre d'arrêts")


def plot_validations_by_line(df):
    df = df.copy()
    name = df["line_name"].fillna("").str.strip()
    identity = (
        df["code_stif_trns"].fillna("").astype(str) + "/" +
        df["code_stif_res"].fillna("").astype(str) + "/" +
        df["code_stif_ligne"].fillna("").astype(str)
    )
    df["line_label"] = name.mask(name.eq(""), identity)
    duplicates = df["line_label"].duplicated(keep=False)
    df.loc[duplicates, "line_label"] = (
        df.loc[duplicates, "line_label"] + " · " + identity[duplicates]
    )
    return plot_ranking(df, "line_label", "total_validations", "Validations", SURFACE)


def plot_validations_by_date(df):
    df = df.copy()
    df["jour"] = pd.to_datetime(df["jour"])
    df["total_validations"] = pd.to_numeric(df["total_validations"])

    fig = px.line(
        df,
        x="jour",
        y="total_validations",
        labels={
            "jour": "Date",
            "total_validations": "Nombre de validations"
        }
    )

    fig.update_traces(
        line=dict(color=SURFACE, width=2.5),
        hovertemplate=(
            "Date : %{x|%d/%m/%Y}<br>"
            "Validations : %{y:,.0f}<extra></extra>"
        )
    )

    fig.update_xaxes(
        tickformat="%d/%m",
        nticks=12,
        tick0="2000-01-03",
        title="Date"
    )

    return style_figure(fig)


def plot_disruption_ranking(df, color):
    df = route_labels(df)
    fig = px.bar(
        df.sort_values("nb_direct_disruptions", ascending=True),
        x="nb_direct_disruptions",
        y="route_label",
        orientation="h",
        text="nb_direct_disruptions",
        hover_data={"nb_potential_stop_disruptions": True, "route_id": True},
        labels={
            "route_label": "",
            "nb_direct_disruptions": "Perturbations directes",
            "nb_potential_stop_disruptions": "Impacts potentiels aux arrêts"
        }
    )
    fig.update_traces(
        marker_color=color,
        marker_line_width=0,
        textposition="outside",
        cliponaxis=False
    )
    fig.update_yaxes(type="category")
    fig.update_xaxes(rangemode="tozero")
    fig = style_figure(fig, height=390)
    fig.update_layout(bargap=.32)
    return fig


def plot_validations_by_weekday(df):
    df = df.sort_values("weekday").copy()

    df["avg_validations"] = pd.to_numeric(
        df["avg_validations"]
    )

    fig = px.bar(
        df,
        x="weekday_name",
        y="avg_validations",
        category_orders={
            "weekday_name": df["weekday_name"].tolist()
        },
        labels={
            "weekday_name": "Jour de la semaine",
            "avg_validations": "Validations moyennes"
        }
    )

    fig.update_traces(
        marker_color=[
            PRIMARY if str(name).strip().lower() in {"samedi", "dimanche", "saturday", "sunday"}
            else SURFACE
            for name in df["weekday_name"]
        ],
        hovertemplate="%{x}<br>Validations moyennes : %{y:,.0f}<extra></extra>"
    )

    fig.update_yaxes(
        rangemode="tozero",
        tickformat="~s"
    )

    return style_figure(fig)


def plot_validations_by_ticket(df):
    df = df.copy()

    df["total_validations"] = pd.to_numeric(
        df["total_validations"]
    )

    fig = px.pie(
        df,
        names="ticket_category",
        values="total_validations",
        hole=0.50,
        color_discrete_sequence=PALETTE
    )

    fig.update_traces(
        textinfo="percent",
        textposition="inside",
        hovertemplate=(
            "%{label}<br>"
            "Validations : %{value:,.0f}<br>"
            "Part : %{percent}<extra></extra>"
        )
    )

    fig = style_figure(fig, height=360)
    fig.update_layout(
        legend=dict(orientation="h", y=-0.08, x=0),
        uniformtext_minsize=11, uniformtext_mode="hide"
    )
    return fig


def plot_validations_by_network_date(df):
    df = df.copy()
    df["jour"] = pd.to_datetime(df["jour"])
    df["total_validations"] = pd.to_numeric(df["total_validations"])
    df["network"] = df["network"].replace({"Ferre": "Ferré"})
    fig = px.line(
        df.sort_values("jour"),
        x="jour",
        y="total_validations",
        color="network",
        color_discrete_map={"Surface": SURFACE, "Ferré": PRIMARY},
        labels={"jour": "Date", "total_validations": "Validations", "network": "Réseau"}
    )
    fig.update_traces(
        line=dict(width=2.7),
        hovertemplate="%{x|%d/%m/%Y}<br>Validations : %{y:,.0f}"
    )
    fig.update_xaxes(
        tickformat="%d/%m",
        nticks=12,
        tick0="2000-01-03"
    )
    return style_figure(fig)


def plot_top_rail_stations(df):
    df = df.copy()
    name = df["station_name"].fillna("").str.strip()
    df["station_label"] = name.mask(name.eq(""), df["id_zdc"].astype(str))
    duplicates = df["station_label"].duplicated(keep=False)
    df.loc[duplicates, "station_label"] += " · " + df.loc[duplicates, "id_zdc"].astype(str)
    return plot_ranking(
        df, "station_label", "total_validations", "Validations", PRIMARY
    )


def plot_disrupted_routes_percentage(df):
    df = df.copy()
    df["disruption_percentage"] = pd.to_numeric(df["disruption_percentage"])
    df = df.dropna(subset=["disruption_percentage"])
    df = df.sort_values("disruption_percentage", ascending=True)
    df["bar_label"] = (
        df["disruption_percentage"].map(lambda value: f"{value:.2f}".replace(".", ","))
        + " %"
    )
    fig = px.bar(
        df,
        x="disruption_percentage",
        y="transport_mode",
        orientation="h",
        text="bar_label",
        custom_data=["nb_disrupted_routes", "nb_total_routes"],
        labels={"disruption_percentage": "Part des lignes (%)", "transport_mode": ""}
    )
    fig.update_traces(
        marker_color=ALERT,
        texttemplate="%{text}",
        textposition="outside",
        cliponaxis=False,
        hovertemplate=(
            "%{y}<br>"
            "%{customdata[0]} lignes perturbées sur %{customdata[1]}<br>"
            "Part : %{x:.2f} %<extra></extra>"
        )
    )
    fig.update_xaxes(
        range=[0, 100],
        tickvals=[0, 25, 50, 75, 100],
        ticksuffix=" %"
    )
    fig.update_yaxes(
        type="category",
        categoryorder="array",
        categoryarray=df["transport_mode"].tolist()
    )
    fig = style_figure(fig, height=max(300, len(df) * 50 + 70))
    fig.update_layout(margin=dict(l=8, r=120, t=32, b=30), bargap=.38)
    return fig
