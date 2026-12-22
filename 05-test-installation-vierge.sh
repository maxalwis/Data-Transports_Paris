#!/usr/bin/env bash
# Test ponctuel : executer depuis la racine du depot existant.
set -euo pipefail

if [[ $# -gt 1 || ( $# -eq 1 && "$1" != "--prepare-only" ) ]]; then
    echo "Usage : bash 05-test-installation-vierge.sh [--prepare-only]" >&2
    exit 2
fi

root="$(git rev-parse --show-toplevel)"
test -f "$root/docker-compose.yml"
test -f "$root/scripts/setup_env.py"

smoke_dir="$(mktemp -d "$HOME/transports-smoke.XXXXXX")"
smoke_project="transports_smoke_$(date +%s)_$$"

echo "Dossier de test : $smoke_dir"
echo "Projet Docker de test : $smoke_project"

python3 - "$root" "$smoke_dir" "$smoke_project" <<'PY'
import os
import shutil
import subprocess
import sys
from pathlib import Path

root, dest = map(Path, sys.argv[1:3])
project = sys.argv[3]

def git_files(*args):
    output = subprocess.check_output(
        ["git", "-C", str(root), "ls-files", "-z", *args]
    )
    return {os.fsdecode(name) for name in output.split(b"\0") if name}

for private in (".env", "orchestration/airflow_passwords.json"):
    if private in git_files("--cached"):
        raise SystemExit(f"ERREUR : fichier prive suivi par Git : {private}")

# Inclure les modifications locales et les nouveaux fichiers non ignores,
# mais ni les donnees ni les secrets ni les patchs d'audit.
files = git_files("--cached", "--others", "--exclude-standard")
for name in sorted(files):
    source = root / name
    if not source.is_file() or source.is_symlink():
        continue
    if name in (".env", "orchestration/airflow_passwords.json",
                "05-test-installation-vierge.sh"):
        continue
    if name.endswith(".patch"):
        continue
    if name.startswith(("data/", "orchestration/logs/")) and source.name != ".gitkeep":
        continue
    target = dest / name
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)

# Adapter uniquement les noms, l'image Airflow et les ports de la copie.
compose = dest / "docker-compose.yml"
text = compose.read_text()
text = "\n".join(
    line for line in text.splitlines()
    if not line.lstrip().startswith("container_name:")
) + "\n"

replacements = {
    "image: transports_paris_airflow:latest": f"image: {project}_airflow:latest",
    '"${DB_PORT:-5433}:5432"': '"127.0.0.1:${DB_PORT:-5433}:5432"',
    '"8080:8080"': '"127.0.0.1:18080:8080"',
    '"8501:8501"': '"127.0.0.1:18501:8501"',
}
for old, new in replacements.items():
    if old not in text:
        raise SystemExit(f"Configuration inattendue : {old}")
    text = text.replace(old, new)
compose.write_text(text)

template = dest / ".env.example"
text = template.read_text()
if "DB_PORT=5433" not in text:
    raise SystemExit("Port DB_PORT inattendu dans .env.example")
template.write_text(text.replace("DB_PORT=5433", "DB_PORT=15433"))

for private in (".env", "orchestration/airflow_passwords.json"):
    if (dest / private).exists():
        raise SystemExit(f"Fichier prive present dans la copie : {private}")
PY

cd "$smoke_dir"

# Ne pas reutiliser des variables qui auraient ete exportees dans le terminal.
while IFS='=' read -r name _; do
    if [[ "$name" =~ ^[A-Z_][A-Z0-9_]*$ ]]; then
        unset "$name"
    fi
done < .env.example
unset COMPOSE_FILE COMPOSE_PROJECT_NAME COMPOSE_PROFILES COMPOSE_ENV_FILES COMPOSE_DISABLE_ENV_FILE
export COMPOSE_PROJECT_NAME="$smoke_project"

make setup
printf '\nCOMPOSE_PROJECT_NAME=%s\n' "$smoke_project" >> .env

echo "Configuration de test generee."
echo "Dossier : $smoke_dir"
echo "Projet : $smoke_project"

if [[ "${1:-}" == "--prepare-only" ]]; then
    exit 0
fi

docker compose --project-name "$smoke_project" config --quiet
make build
make start
docker compose --project-name "$smoke_project" ps -a

echo "Dashboard : http://localhost:18501"
echo "Airflow : http://localhost:18080"
echo "Conserver le dossier $smoke_dir pour les verifications."
