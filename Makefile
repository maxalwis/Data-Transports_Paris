
.PHONY: build up start down restart logs ps clean rebuild etl etl-logs db

# Construire l'image ETL
build:
	docker compose build

# Demarrer PostgreSQL et l'ETL
up:
	docker compose up

# Demarrer PostgreSQL en arriere-plan
start:
	docker compose up -d postgres

# Lancer le pipeline ETL
etl:
	docker compose run --rm etl

# Afficher les logs du pipeline ETL
etl-logs:
	docker compose logs -f etl

# Arreter les conteneurs
down:
	docker compose down

# Redemarrer PostgreSQL
restart:
	docker compose restart postgres

# Afficher les logs
logs:
	docker compose logs -f

# Afficher les logs PostgreSQL
db:
	docker compose logs -f postgres

# Etat des conteneurs
ps:
	docker compose ps

# Reconstruire les images
rebuild:
	docker compose down
	docker compose build --no-cache

# Supprimer les conteneurs et les images du projet
clean:
	docker compose down --rmi local
