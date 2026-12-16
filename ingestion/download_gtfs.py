import shutil
import tempfile
import zipfile

from pathlib import Path, PurePosixPath

import requests


GTFS_URL = "https://eu.ftp.opendatasoft.com/stif/GTFS/IDFM-gtfs.zip"


def download_gtfs():
    """Télécharge et remplace les données GTFS depuis IDFM."""

    raw_dir = Path("data/raw")
    gtfs_dir = raw_dir / "gtfs"

    raw_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(
        prefix="gtfs_download_",
        dir=raw_dir
    ) as temp_dir:

        temp_dir = Path(temp_dir)
        archive_path = temp_dir / "IDFM-gtfs.zip"
        staging_dir = temp_dir / "gtfs_new"
        backup_dir = temp_dir / "gtfs_previous"

        staging_dir.mkdir()

        # DOWNLOAD
        print("Téléchargement de l'archive GTFS...")

        with requests.get(
            GTFS_URL,
            stream=True,
            timeout=(10, 300)
        ) as response:

            response.raise_for_status()

            expected_size = response.headers.get("Content-Length")
            downloaded_size = 0

            with archive_path.open("wb") as file:
                chunks = response.iter_content(chunk_size=1024 * 1024)

                while True:
                    chunk = next(chunks, None)

                    if chunk is None:
                        break

                    if chunk:
                        file.write(chunk)
                        downloaded_size += len(chunk)

            if expected_size is not None:
                if downloaded_size != int(expected_size):
                    raise ValueError("Téléchargement incomplet.")

        print("Téléchargement terminé.")

        # VALIDATION
        print("Vérification de l'archive...")

        with zipfile.ZipFile(archive_path, "r") as archive:

            if archive.testzip() is not None:
                raise ValueError("Archive ZIP corrompue.")

            files = archive.infolist()
            extracted_files = set()
            index = 0

            while index < len(files):
                info = files[index]
                filename = PurePosixPath(info.filename).name

                if not info.is_dir() and filename.lower().endswith(".txt"):
                    if filename in extracted_files:
                        raise ValueError(
                            f"Fichier GTFS en double : {filename}"
                        )

                    extracted_files.add(filename)

                index += 1

            required_files = {
                "routes.txt",
                "stops.txt",
                "trips.txt",
                "stop_times.txt"
            }

            missing_files = required_files - extracted_files

            if missing_files:
                raise ValueError(
                    f"Fichiers GTFS manquants : {missing_files}"
                )

            # EXTRACTION
            print("Extraction des fichiers GTFS...")

            index = 0

            while index < len(files):
                info = files[index]
                filename = PurePosixPath(info.filename).name

                if (
                    not info.is_dir()
                    and filename.lower().endswith(".txt")
                ):
                    destination = staging_dir / filename

                    with archive.open(info) as source:
                        with destination.open("wb") as target:
                            shutil.copyfileobj(source, target)

                index += 1

        # REMPLACEMENT DES ANCIENNES DONNÉES
        print("Remplacement des anciennes données...")

        if gtfs_dir.exists():
            gtfs_dir.replace(backup_dir)

        try:
            staging_dir.replace(gtfs_dir)

        except OSError:
            if backup_dir.exists():
                backup_dir.replace(gtfs_dir)

            raise

        print("Données GTFS actualisées avec succès !")

    return True
