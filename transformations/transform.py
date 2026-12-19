import pandas as pd
import numpy as np
from ingestion.extract import extract_file


def optimize_dtypes_stop_times(df):
    """Optimize numeric datatypes to optimize memory usage."""

    df["pickup_type"] = df["pickup_type"].astype(np.uint8)
    df["drop_off_type"] = df["drop_off_type"].astype(np.uint8)
    df["timepoint"] = df["timepoint"].astype(np.uint8)
    df["stop_sequence"] = df["stop_sequence"].astype(np.uint16)
    df["pickup_booking_rule_id"] = df["pickup_booking_rule_id"].astype("category")
    df["drop_off_booking_rule_id"] = df["drop_off_booking_rule_id"].astype("category")

    return (df)

def validate_primary_key(df, column, quality=None):

    quality = quality if quality is not None else {}

    if column not in df.columns:
        print(f"Erreur : colonne {column} inexistante.")
        return False

    missing = int(df[column].isnull().sum())
    quality["missing_values"] = {column: missing}

    if missing > 0:
        print(f"Erreur : valeurs manquantes dans {column}.")
        return False

    duplicates = int(df[column].duplicated().sum())
    quality["duplicate_rows"] = duplicates

    if duplicates > 0:
        print(f"Erreur : doublons detectes dans {column}.")
        return False

    print(f"Cle primaire {column} valide.")
    return True


def validate_foreign_key(
    df, column, reference_df, reference_column, quality=None
):

    quality = quality if quality is not None else {}

    if column not in df.columns:
        print(f"Erreur : colonne {column} inexistante.")
        return False

    if reference_column not in reference_df.columns:
        print(f"Erreur : colonne de reference {reference_column} inexistante.")
        return False

    missing_values = int(df[column].isnull().sum())
    quality["missing_values"] = {column: missing_values}

    if missing_values > 0:
        print(f"Erreur : {missing_values} valeurs manquantes dans {column}.")
        return False

    invalid_values = ~df[column].isin(reference_df[reference_column])

    count = int(invalid_values.sum())
    quality["invalid_references"] = count

    if count > 0:
        print(f"Erreur : {count} references invalides dans {column}.")
        return False

    print(f"Cle etrangere {column} valide.")
    return True


def validate_composite_primary_key(df, columns, quality=None):
    """Verifie la validite d'une cle primaire composee."""

    quality = quality if quality is not None else {}

    missing_columns = [column for column in columns if column not in df.columns]

    if missing_columns:
        print(f"Erreur : colonnes inexistantes : {missing_columns}")
        return False

    missing = {}

    for column in columns:
        missing[column] = int(df[column].isnull().sum())

    quality["missing_values"] = missing

    if any(missing.values()):
        print("Erreur : valeurs manquantes dans la cle primaire.")
        return False

    duplicates = int(df.duplicated(subset=columns).sum())
    quality["duplicate_rows"] = duplicates

    if duplicates > 0:
        print(f"Erreur : doublons detectes dans {columns}.")
        return False

    print(f"Cle primaire composee {columns} valide.")
    return True
