import os
import requests

from dotenv import load_dotenv
from pprint import pprint


def test_prim_api():
    """Teste la connexion à l'API PRIM."""

    load_dotenv()

    token = os.getenv("PRIM_API_TOKEN")

    if not token:
        raise ValueError("Jeton PRIM introuvable.")

    url = (
        "https://prim.iledefrance-mobilites.fr"
        "/marketplace/disruptions_bulk/disruptions/v2"
    )

    headers = {
        "apikey": token
    }

    try:
        response = requests.get(
            url,
            headers=headers,
            timeout=30
        )

        print("Code HTTP :", response.status_code)

        response.raise_for_status()

        data = response.json()

        disruptions = data.get("disruptions", [])
        lines = data.get("lines", [])

        print("Nombre de perturbations :", len(disruptions))
        print("Nombre de lignes :", len(lines))
        print("Dernière mise à jour :", data.get("lastUpdatedDate"))

        if disruptions:
            print("\nStructure d'une perturbation :")
            pprint(disruptions[0])

        if lines:
            print("\nStructure d'une ligne :")
            pprint(lines[0])

        print("Connexion réussie !")
        print("Type de réponse :", type(data).__name__)
        print("Données reçues :", len(data) if isinstance(data, list) else list(data.keys()))

        print("\nPériodes d'application :")
        pprint(disruptions[0].get("applicationPeriods"))

        print("\nExemple de ligne complète :")
        pprint(lines[0])

        return data

    except requests.RequestException as error:
        print("Erreur API PRIM :", error)
        return None


if __name__ == "__main__":
    test_prim_api()
