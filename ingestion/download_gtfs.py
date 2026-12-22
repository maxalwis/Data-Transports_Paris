import shutil
import tempfile
import zipfile

from pathlib import Path, PurePosixPath

import requests


GTFS_URL = "https://eu.ftp.opendatasoft.com/stif/GTFS/IDFM-gtfs.zip"


def _download_archive(archive_path):
    """Telecharge l'archive et verifie la taille recue."""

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
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                if chunk is None:
                    break

                if chunk:
                    file.write(chunk)
                    downloaded_size += len(chunk)

        if expected_size is not None:
            if downloaded_size != int(expected_size):
                raise ValueError("Téléchargement incomplet.")

    print("Téléchargement terminé.")


def _validate_archive(archive):
    """Verifie l'integrite et la presence des fichiers GTFS requis."""

    if archive.testzip() is not None:
        raise ValueError("Archive ZIP corrompue.")

    files = archive.infolist()
    extracted_files = set()

    for info in files:
        filename = PurePosixPath(info.filename).name

        if not info.is_dir() and filename.lower().endswith(".txt"):
            if filename in extracted_files:
                raise ValueError(
                    f"Fichier GTFS en double : {filename}"
                )

            extracted_files.add(filename)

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

    return files


def _extract_files(archive, files, staging_dir):
    """Extrait les fichiers texte dans le dossier temporaire."""

    print("Extraction des fichiers GTFS...")

    for info in files:
        filename = PurePosixPath(info.filename).name

        if (
            not info.is_dir()
            and filename.lower().endswith(".txt")
        ):
            destination = staging_dir / filename

            with archive.open(info) as source:
                with destination.open("wb") as target:
                    shutil.copyfileobj(source, target)


def _check_pending_backup(backup_dir):
    """Interdit d'ecraser une sauvegarde encore presente."""

    if backup_dir.exists() or backup_dir.is_symlink():
        raise FileExistsError(
            f"Sauvegarde GTFS non résolue : {backup_dir}. "
            "Vérifiez-la avant de relancer le téléchargement."
        )


def _replace_gtfs(staging_dir, gtfs_dir, backup_dir):
    """Remplace les donnees GTFS et restaure la sauvegarde en cas d'erreur."""

    print("Remplacement des anciennes données...")

    _check_pending_backup(backup_dir)

    has_backup = gtfs_dir.exists()
    if has_backup:
        gtfs_dir.replace(backup_dir)

    try:
        staging_dir.replace(gtfs_dir)

    except OSError as replacement_error:
        if has_backup:
            try:
                backup_dir.replace(gtfs_dir)
            except OSError as restoration_error:
                raise OSError(
                    "Échec du remplacement et de la restauration GTFS. "
                    f"Sauvegarde à récupérer : {backup_dir}. "
                    f"Remplacement : {replacement_error}. "
                    f"Restauration : {restoration_error}."
                ) from restoration_error

        raise

    if has_backup:
        try:
            if backup_dir.is_dir() and not backup_dir.is_symlink():
                shutil.rmtree(backup_dir)
            else:
                backup_dir.unlink()
        except OSError as cleanup_error:
            raise OSError(
                "Nouvelles données GTFS installées, mais nettoyage "
                f"de la sauvegarde {backup_dir} impossible : {cleanup_error}."
            ) from cleanup_error


def download_gtfs():
    """Télécharge et remplace les données GTFS depuis IDFM."""

    raw_dir = Path("data/raw")
    gtfs_dir = raw_dir / "gtfs"
    backup_dir = raw_dir / "gtfs_previous"

    raw_dir.mkdir(parents=True, exist_ok=True)
    _check_pending_backup(backup_dir)

    with tempfile.TemporaryDirectory(
        prefix="gtfs_download_",
        dir=raw_dir
    ) as temp_dir:

        temp_dir = Path(temp_dir)
        archive_path = temp_dir / "IDFM-gtfs.zip"
        staging_dir = temp_dir / "gtfs_new"

        staging_dir.mkdir()

        _download_archive(archive_path)

        print("Vérification de l'archive...")

        with zipfile.ZipFile(archive_path, "r") as archive:
            files = _validate_archive(archive)

            _extract_files(archive, files, staging_dir)

        _replace_gtfs(staging_dir, gtfs_dir, backup_dir)

        print("Données GTFS actualisées avec succès !")

    return True
