"""Initialise la configuration locale depuis .env.example."""

import os
import secrets
from pathlib import Path


def setup_env(project_dir):
    """Cree un .env prive sans ecraser une configuration existante."""
    env_path = project_dir / ".env"
    if env_path.is_file():
        return False

    values = {
        "DB_PASSWORD": secrets.token_hex(32),
        "AIRFLOW_DB_PASSWORD": secrets.token_hex(32),
        "AIRFLOW_JWT_SECRET": secrets.token_hex(32),
        "AIRFLOW_UID": str(os.getuid()),
    }

    template = (project_dir / ".env.example").read_text(encoding="utf-8")
    lines = []
    remaining = set(values)
    for line in template.splitlines():
        key, separator, _ = line.partition("=")
        if separator and key in values:
            line = f"{key}={values[key]}"
            remaining.discard(key)
        lines.append(line)

    if remaining:
        missing = ", ".join(sorted(remaining))
        raise ValueError(f"Variables absentes de .env.example : {missing}")

    # O_EXCL garantit qu'un fichier existant ne sera jamais ecrase.
    try:
        fd = os.open(env_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        if env_path.is_file():
            return False
        raise

    try:
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            file.write("\n".join(lines) + "\n")
    except OSError:
        env_path.unlink()
        raise

    return True


if __name__ == "__main__":
    if setup_env(Path(__file__).resolve().parents[1]):
        print(".env cree. Renseigner PRIM_API_KEY pour les perturbations.")
    else:
        print(".env existe deja : aucune modification.")
