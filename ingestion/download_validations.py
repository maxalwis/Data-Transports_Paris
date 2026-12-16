import os
import tempfile

from pathlib import Path

import pandas as pd
import requests


DATASET_ID = (
    "validations-reseau-surface-nombre-validations-par-jour-"
    "2eme-trimestre"
)

VALIDATIONS_URL = (
    "https://data.iledefrance-mobilites.fr/api/explore/v2.1/"
    f"catalog/datasets/{DATASET_ID}/exports/csv"
    "?lang=fr&timezone=Europe%2FParis&delimiter=%3B"
)

REQUIRED_COLUMNS = {
    "jour",
    "code_stif_trns",
    "code_stif_res",
    "code_stif_ligne",
    "libelle_ligne",
    "id_groupoflines",
    "categorie_titre",
    "nb_vald"
}


def download_validations():
    """Télécharge et vérifie les données de fréquentation IDFM."""

    raw_dir = Path("data/raw/validations")
    raw_dir.mkdir(parents=True, exist_ok=True)

    destination = raw_dir / "validations.csv"

    with tempfile.NamedTemporaryFile(
        mode="wb",
        dir=raw_dir,
        suffix=".tmp",
        delete=False
    ) as temp_file:

        temp_path = Path(temp_file.name)

    try:
        print("Téléchargement des validations IDFM...")

        with requests.get(
            VALIDATIONS_URL,
            stream=True,
            timeout=(10, 300)
        ) as response:

            response.raise_for_status()

            with temp_path.open("wb") as file:
                for chunk in response.iter_content(
                    chunk_size=1024 * 1024
                ):
                    if chunk:
                        file.write(chunk)

        print("Vérification du fichier téléchargé...")

        df = pd.read_csv(
            temp_path,
            sep=";",
            nrows=5
        )

        print("Colonnes détectées :", df.columns.tolist())

        columns = set(df.columns.str.lower().str.strip())
        missing_columns = REQUIRED_COLUMNS - columns

        if missing_columns:
            raise ValueError(
                f"Colonnes manquantes : {missing_columns}"
            )

        if temp_path.stat().st_size == 0:
            raise ValueError("Le fichier téléchargé est vide.")

        os.replace(temp_path, destination)

        print("Données de fréquentation téléchargées !")

        return True

    except (requests.RequestException, ValueError, pd.errors.ParserError) as e:
        print(f"Erreur téléchargement validations : {e}")
        return False

    finally:
        if temp_path.exists():
            temp_path.unlink()


if __name__ == "__main__":
    download_validations()
