import json
import os

from pathlib import Path
import tempfile

import requests
from dotenv import load_dotenv


PRIM_URL = (
    "https://prim.iledefrance-mobilites.fr"
    "/marketplace/disruptions_bulk/disruptions/v2"
)


def download_disruptions():
    """Télécharge les perturbations depuis l'API PRIM."""

    load_dotenv()

    token = os.getenv("PRIM_API_TOKEN")

    if not token:
        raise ValueError("Jeton PRIM introuvable.")

    raw_dir = Path("data/raw/disruptions")
    raw_dir.mkdir(parents=True, exist_ok=True)

    destination = raw_dir / "disruptions.json"
    temp_path = None

    try:
        print("Téléchargement des perturbations PRIM...")

        response = requests.get(
            PRIM_URL,
            headers={"apikey": token},
            timeout=30
        )

        response.raise_for_status()

        data = response.json()

        if not isinstance(data, dict):
            raise ValueError("Format JSON invalide.")

        if not isinstance(data.get("disruptions"), list):
            raise ValueError("Données disruptions invalides.")

        if not isinstance(data.get("lines"), list):
            raise ValueError("Données lines invalides.")

        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=raw_dir,
            suffix=".tmp",
            delete=False
        ) as temp_file:
            temp_path = Path(temp_file.name)

            json.dump(
                data,
                temp_file,
                ensure_ascii=False,
                indent=2
            )

        os.replace(temp_path, destination)

        print(
            f"{len(data['disruptions'])} perturbations téléchargées."
        )
        print(f"{len(data['lines'])} lignes récupérées.")
        print("Téléchargement terminé !")

        return True

    except (
        requests.RequestException,
        ValueError,
        OSError
    ) as error:
        print(f"Erreur téléchargement PRIM : {error}")
        return False

    finally:
        if temp_path is not None and temp_path.exists():
            temp_path.unlink()


if __name__ == "__main__":
    download_disruptions()
