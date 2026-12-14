import os
import pandas as pd


def main():
    """Verifie la qualite et les relations des donnees GTFS."""

    data_path = "../data/raw/gtfs"

    # Chargement des colonnes necessaires
    routes = pd.read_csv(
        os.path.join(data_path, "routes.txt"),
        usecols=["route_id"]
    )

    trips = pd.read_csv(
        os.path.join(data_path, "trips.txt"),
        usecols=["route_id", "trip_id"]
    )

    stops = pd.read_csv(
        os.path.join(data_path, "stops.txt"),
        usecols=["stop_id"]
    )

    stop_times = pd.read_csv(
        os.path.join(data_path, "stop_times.txt"),
        usecols=["trip_id", "stop_id", "stop_sequence"],
        low_memory=False
    )

    # 1. Verification des doublons
    print("=== VERIFICATION DES DOUBLONS ===")

    print("routes.txt :", routes["route_id"].duplicated().sum())
    print("trips.txt :", trips["trip_id"].duplicated().sum())
    print("stops.txt :", stops["stop_id"].duplicated().sum())

    print(
        "stop_times.txt :",
        stop_times.duplicated(
            subset=["trip_id", "stop_sequence"]
        ).sum()
    )

    # 2. Verification des relations
    print("\n=== INTEGRITE REFERENTIELLE ===")

    invalid_routes = ~trips["route_id"].isin(routes["route_id"])
    invalid_trips = ~stop_times["trip_id"].isin(trips["trip_id"])
    invalid_stops = ~stop_times["stop_id"].isin(stops["stop_id"])

    print("Trajets sans ligne correspondante :", invalid_routes.sum())
    print("Passages sans trajet correspondant :", invalid_trips.sum())
    print("Passages sans arrêt correspondant :", invalid_stops.sum())


if __name__ == "__main__":
    main()
