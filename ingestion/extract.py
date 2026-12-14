import pandas as pd
import os

def extract_file(filename):

    file_path = os.path.join("data", "raw", "gtfs", filename)
    try:
        if not isinstance(file_path, str):
            raise TypeError("Please put a string")

        df = pd.read_csv(file_path)
        return df
    except (FileNotFoundError, TypeError) as e:
        print(f"Error: {e}")
        return None

def test():
    stop_times = extract_file("stop_times.txt")
    first_lines = stop_times.head(5)
    column_types = stop_times.dtypes
    df_shape = stop_times.shape
    isna = stop_times.isnull().sum()
    doubles = stop_times.duplicated().sum()
    unique = stop_times.nunique()
    mem = stop_times.memory_usage(deep=True).sum() / 1024**2
    
    # print(stop_times["pickup_type"].unique())
    # print(stop_times["drop_off_type"].unique())
    # print(stop_times["timepoint"].unique())
    # print(stop_times["stop_sequence"].min())
    # print(stop_times["stop_sequence"].max())

#     columns = [
#     "trip_id",
#     "stop_id",
#     "arrival_time",
#     "departure_time",
#     "pickup_booking_rule_id",
#     "drop_off_booking_rule_id"
# ]

#     for column in columns:
#          print(f"{column}: {stop_times[column].nunique()} valeurs uniques")

if __name__ == "__main__":
    test()
