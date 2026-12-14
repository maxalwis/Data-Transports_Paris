import pandas as pd
import os


def main():
    """Explore les fichiers GTFS disponibles."""

    # Chemin vers le dossier GTFS
    data_path = "../data/raw/gtfs"

    # Récupération des fichiers
    files = os.listdir(data_path)

    print("=== FICHIERS GTFS ===")
    print(f"Nombre de fichiers : {len(files)}")

    # Exploration des fichiers
    for file in files:
        useful_file = ["routes.txt", "trips.txt",
                       "stop_times.txt", "stops.txt"]
        if file.endswith(".txt"):
            if file in useful_file:
                file_path = os.path.join(data_path, file)

                print(f"\n=== {file} ===")

                df = pd.read_csv(file_path)

                print(f"Nombre de lignes : {len(df)}")
                print(f"Nombre de colonnes : {len(df.columns)}")
                print(f"Colonnes : {list(df.columns)}")

                print("\nPremières lignes :")
                print(df.head())

                print("\nTypes de données :")
                print(df.dtypes)

                print("\nValeurs manquantes :")
                print(df.isnull().sum())


if __name__ == "__main__":
    main()
