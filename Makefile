
.PHONY: build up down restart logs ps clean rebuild etl db

# Build des images Docker
build:
	docker compose build

# Demarrer PostgreSQL et le pipeline ETL
up:
	docker compose up

# Demarrer en arriere-plan
start:
	docker compose up -d

# Arreter les conteneurs
down:
	docker compose down

# Redemarrer les conteneurs
restart:
	docker compose restart

# Afficher les logs
logs:
	docker compose logs -f

# Afficher les logs du pipeline ETL
etl:
	docker compose logs -f etl

# Afficher les logs PostgreSQL
db:
	docker compose logs -f postgres

# Etat des conteneurs
ps:
	docker compose ps

# Reconstruire les images et relancer
rebuild:
	docker compose down
	docker compose build --no-cache
	docker compose up

# Supprimer les conteneurs et les images du projet
clean:
	docker compose down --rmi local
