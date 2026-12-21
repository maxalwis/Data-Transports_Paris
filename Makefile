.PHONY: build up start down restart logs ps clean rebuild db db-logs test coverage

# Build Docker images
build:
	docker compose build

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
	docker compose exec postgres psql -U transport_user -d transports_paris

# Display PostgreSQL logs
db-logs:
	docker compose logs -f postgres

# Run unit tests
test:
	python -m pytest tests/ -v

# Run tests with coverage
coverage:
	python -m pytest tests/ --cov=transformations --cov=pipeline --cov-report=term-missing

# Rebuild and start services
rebuild:
	docker compose down
	docker compose build --no-cache
	docker compose up -d

# Remove containers and local images
clean:
	docker compose down --rmi local
