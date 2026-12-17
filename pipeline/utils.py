from time import perf_counter


def measure_time(name, function, *args):
    """Mesure le temps d'execution d'une fonction."""

    start = perf_counter()

    result = function(*args)

    duration = perf_counter() - start

    print(f"[TIMER] {name}: {duration:.2f}s", flush=True)

    return result


def print_duration(start):
    """Affiche la duree totale du pipeline."""

    duration = perf_counter() - start

    print("\n------------------------------")
    print(f"Temps total : {duration:.2f}s")
    print(f"Temps total : {duration / 60:.2f}min")
    print("------------------------------")
