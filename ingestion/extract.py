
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
