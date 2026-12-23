"""Exporte les résultats du dashboard depuis PostgreSQL pour la démo publique."""

from dashboard.database import get_connection
from dashboard.queries import get_dashboard_data, MONITORING_QUERIES
from dashboard.snapshot import write_snapshot


def export_demo():
    with get_connection() as conn:
        # Toutes les requêtes partagent le même état de la base, en lecture seule.
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
        frames = get_dashboard_data(conn)
        frames.update({
            name: query(conn) for name, query in MONITORING_QUERIES.items()
        })
        if frames["network"].empty or frames["network"]["routes"].iloc[0] == 0:
            raise ValueError("Aucune donnée GTFS : exécuter le DAG GTFS avant l'export.")
        if not {"Surface", "Ferre"}.issubset(frames["validations_network_date"]["network"]):
            raise ValueError("Fréquentation incomplète : exécuter le DAG validations avant l'export.")

    path = write_snapshot(frames)
    print(f"Instantané créé : {path}")
    print(f"Taille : {path.stat().st_size / 1024:.1f} Kio")
    print("Vérifier les données et leurs licences avant de publier le fichier sur GitHub.")


if __name__ == "__main__":
    export_demo()
