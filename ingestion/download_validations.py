import os
import tempfile

from pathlib import Path

import pandas as pd
import requests


BASE_URL = (
    "https://data.iledefrance-mobilites.fr/api/explore/v2.1/"
    "catalog/datasets/"
)

SURFACE_DATASET_ID = (
    "validations-reseau-surface-nombre-validations-par-jour-"
    "2eme-trimestre"
)

RAIL_DATASET_ID = (
    "validations-reseau-ferre-nombre-validations-par-jour-"
    "2eme-trimestre"
)

SURFACE_COLUMNS = {
    "jour",
    "code_stif_trns",
    "code_stif_res",
    "code_stif_ligne",
    "libelle_ligne",
    "id_groupoflines",
    "categorie_titre",
    "nb_vald"
}

RAIL_COLUMNS = {
    "jour",
    "code_stif_trns",
    "code_stif_res",
    "code_stif_arret",
    "id_zdc",
    "libelle_arret",
    "categorie_titre",
    "nb_vald"
}


def download_dataset(dataset_id, destination, required_columns):
    """Telecharge et verifie un jeu de donnees IDFM."""

    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)

    url = f"{BASE_URL}{dataset_id}/exports/csv"
    params = {
        "lang": "fr",
        "timezone": "Europe/Paris",
        "delimiter": ";"
    }

    temp_path = None

    try:
        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=destination.parent,
            suffix=".tmp",
            delete=False
        ) as temp_file:
            temp_path = Path(temp_file.name)

        print(f"Telechargement : {dataset_id}")

        with requests.get(
            url,
            params=params,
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

        df = pd.read_csv(
            temp_path,
            sep=";",
            nrows=5
        )

        columns = set(df.columns.str.lower().str.strip())
        missing_columns = required_columns - columns

        if missing_columns:
            raise ValueError(
                f"Colonnes manquantes : {missing_columns}"
            )

        if df.empty:
            raise ValueError("Le fichier est vide.")

        os.replace(temp_path, destination)

        print(f"Telechargement termine : {destination}")

        return True

    except (
        requests.RequestException,
        ValueError,
        OSError,
        pd.errors.ParserError
    ) as error:

        print(f"Erreur de telechargement : {error}")
        return False

    finally:
        if temp_path is not None and temp_path.exists():
            temp_path.unlink()


def download_validations():
    """Telecharge les validations du reseau de surface."""

    return download_dataset(
        SURFACE_DATASET_ID,
        "data/raw/validations/validations.csv",
        SURFACE_COLUMNS
    )


def download_rail_validations():
    """Telecharge les validations du reseau ferre."""

    return download_dataset(
        RAIL_DATASET_ID,
        "data/raw/validations_rail/validations_rail.csv",
        RAIL_COLUMNS
    )


if __name__ == "__main__":
    if not download_validations():
        raise SystemExit(1)

    if not download_rail_validations():
        raise SystemExit(1)
