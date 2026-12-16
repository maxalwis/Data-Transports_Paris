
import plotly.express as px

def plot_routes_by_type(df):
    """Create a donut chart showing routes by transport type."""

    transport_names = {
        0: "Tramway",
        1: "Métro",
        2: "Train",
        3: "Bus",
        6: "Télécabine",
        7: "Funiculaire"
    }

    df["transport"] = df["route_type"].map(transport_names)

    fig = px.pie(
        df,
        names="transport",
        values="total",
        title="Répartition des lignes par type de transport",
        hole=0.45
    )

    fig.update_traces(
        textposition="inside",
        textinfo="percent+label"
    )

    return fig



def plot_top_routes_by_stops(df):
    """Create a horizontal bar chart of the 10 routes with the most stops."""

    df["route_label"] = df["route_short_name"].fillna(
        df["route_long_name"]
    ).astype(str)

    mask = df["route_short_name"].str.strip().str.lower() == "soir"
    df.loc[mask, "route_label"] = df.loc[mask, "route_long_name"]

    df_sorted = df.sort_values("total_stops", ascending=True)

    fig = px.bar(
        df_sorted,
        x="total_stops",
        y="route_label",
        orientation="h",
        title="Top 10 des lignes par nombre d'arrêts",
        labels={
            "total_stops": "Nombre d'arrêts",
            "route_label": "Ligne"
        }
    )

    fig.update_yaxes(
        type="category",
        categoryorder="array",
        categoryarray=df_sorted["route_label"].tolist()
    )

    return fig


