
import pandas as pd
import os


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


def test():
    """Teste l'extraction du fichier stop_times."""

    stop_times = extract_file("stop_times.txt")

    if stop_times is None:
        return

    first_lines = stop_times.head(5)
    column_types = stop_times.dtypes
    df_shape = stop_times.shape
    isna = stop_times.isnull().sum()
    doubles = stop_times.duplicated().sum()
    unique = stop_times.nunique()
    mem = stop_times.memory_usage(deep=True).sum() / 1024**2


if __name__ == "__main__":
    test()
