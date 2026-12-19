
import pandas as pd
import os
import json


def extract_file(filename):
    """Extracte un fichier GTFS avec Pandas."""

    file_path = os.path.join("data", "raw", "gtfs", filename)

    try:
        if not isinstance(filename, str):
            raise TypeError("Please put a string")

        df = pd.read_csv(file_path, low_memory=False)
        return df

    except (FileNotFoundError, TypeError, pd.errors.ParserError) as e:
        print(f"Error: {e}")
        return None


def extract_validations():
    """Extrait les données de fréquentation IDFM."""

    file_path = os.path.join(
        "data",
        "raw",
        "validations",
        "validations.csv"
    )

    try:
        df = pd.read_csv(
            file_path,
            sep=";",
            parse_dates=["jour"],
            low_memory=False
        )

        return df

    except (
        FileNotFoundError,
        pd.errors.ParserError,
        ValueError
    ) as e:
        print(f"Error: {e}")
        return None

def extract_disruptions():
    """Extrait les données de perturbation depuis le JSON PRIM."""

    file_path = os.path.join(
        "data",
        "raw",
        "disruptions",
        "disruptions.json"
    )

    try:
        with open(file_path, "r", encoding="utf-8") as file:
            data = json.load(file)

        disruptions = data.get("disruptions", [])
        lines = data.get("lines", [])
        last_updated = data.get("lastUpdatedDate")

        return {
            "disruptions": disruptions,
            "lines": lines,
            "last_updated": last_updated
        }

    except (FileNotFoundError, json.JSONDecodeError, OSError) as error:
        print(f"Erreur extraction PRIM : {error}")
        return None


def extract_rail_validations():
    """Extrait et normalise les donnees de frequentation du reseau ferre."""
    file_path = os.path.join(
        "data", "raw", "validations_rail", "validations_rail.csv"
    )
    df = pd.read_csv(
        file_path,
        sep=";",
        dtype=str,
        keep_default_na=False,
        low_memory=False
    )
    df.columns = df.columns.str.lower().str.strip()
    required = [
        "jour", "code_stif_trns", "code_stif_res", "code_stif_arret",
        "id_zdc", "libelle_arret", "categorie_titre", "nb_vald"
    ]
    missing = set(required) - set(df.columns)
    if missing:
        raise ValueError(f"Colonnes ferrees manquantes : {missing}")
    if df.empty:
        raise ValueError("Le fichier des validations ferrees est vide.")

    df = df.loc[:, required].copy()
    df["jour"] = pd.to_datetime(df["jour"], errors="raise").dt.date
    if df["jour"].isna().any():
        raise ValueError("Dates manquantes dans les validations ferrees.")

    # Conserve les identifiants, y compris les zeros initiaux.
    codes = [
        "code_stif_trns", "code_stif_res", "code_stif_arret", "id_zdc"
    ]
    for column in codes:
        df[column] = df[column].str.strip().replace("", pd.NA)

    # Une valeur masquee ou non renseignee n'est pas equivalente a zero.
    df["nb_vald_raw"] = df["nb_vald"].str.strip()
    numeric = pd.to_numeric(df["nb_vald_raw"], errors="coerce")
    valid = numeric.notna()

    if not valid.any():
        raise ValueError("Aucune validation numerique dans le fichier ferre.")
    if (numeric[valid] < 0).any() or (numeric[valid] % 1 != 0).any():
        raise ValueError("Nombre de validations negatif ou non entier.")

    df["nb_vald"] = numeric.astype("Int64")

    print(f"Validations ferrees : {len(df)} lignes, "
          f"{int((~valid).sum())} valeurs non numeriques conservees.")

    if (~valid).any():
        print(df.loc[~valid, "nb_vald_raw"].value_counts().head(10))

    print(f"Periode ferree : {df['jour'].min()} au {df['jour'].max()}")
    return df
