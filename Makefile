.PHONY: export-demo setup build up start down restart logs ps clean rebuild db db-logs test coverage

# Build Docker images
build:
	docker compose build

# Generate local configuration (preserve an existing .env)
setup:
	python3 scripts/setup_env.py

# Start all services
up:
	docker compose up

# Start all services in background
start:
	docker compose up -d

# Stop all services
down:
	docker compose down

# Restart services
restart:
	docker compose restart

# Display logs
logs:
	docker compose logs -f

# Display services status
ps:
	docker compose ps

# Open PostgreSQL
db:
	docker compose exec postgres sh -c 'exec psql -U "$$POSTGRES_USER" -d "$$POSTGRES_DB"'

# Display PostgreSQL logs
db-logs:
	docker compose logs -f postgres

# Run unit tests
test:
	python -m pytest -v

# Run tests with coverage
coverage:
	python -m pytest --cov --cov-report=term-missing

# Rebuild and start services
rebuild:
	docker compose down
	docker compose build --no-cache
	docker compose up -d

# Remove containers and local images
clean:
	docker compose down --rmi local

# Export a read-only dashboard snapshot for Streamlit Cloud
export-demo:
	python -m scripts.export_demo
