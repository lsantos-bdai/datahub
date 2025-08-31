# DataHub Robotics Development Makefile
# Simple commands for managing DataHub with Docker Compose

.PHONY: help up down restart status logs clean

# Variables
COMPOSE_FILE := docker-compose.robotics.yml
DOCKER_CONTEXT := .

# Default target
help:
	@echo "DataHub Robotics Development"
	@echo "============================"
	@echo "Quick Commands:"
	@echo "  make up       - Start DataHub services"
	@echo "  make down     - Stop DataHub services"
	@echo "  make restart  - Restart all services"
	@echo "  make status   - Check service status"
	@echo "  make logs     - Follow all logs"
	@echo "  make clean    - Stop and remove all data"
	@echo ""
	@echo "Build Commands:"
	@echo "  make build    - Build custom Docker images"
	@echo "  make rebuild  - Clean rebuild of images"
	@echo ""
	@echo "Specific Logs:"
	@echo "  make logs-gms      - Backend logs"
	@echo "  make logs-frontend - Frontend logs"
	@echo "  make logs-mysql    - Database logs"
	@echo ""
	@echo "Ingestion Commands:"
	@echo "  make install     - Install robotics ingestion"
	@echo "  make props       - Create structured properties"
	@echo "  make schemas     - Ingest Avro schemas from GCS"
	@echo "  make ingest      - Run robotics data ingestion"
	@echo "  make ingest-all  - Run complete workflow (schemas + data)"
	@echo ""
	@echo "Access DataHub at: http://localhost:9002"
	@echo "Default login: datahub/datahub"

# Start services
up:
	@echo "🚀 Starting DataHub services..."
	@docker compose -f $(COMPOSE_FILE) up -d
	@echo "⏳ Waiting for services to be ready (this may take 3-5 minutes)..."
	@echo "   The datahub-upgrade service must complete first before GMS can start"
	@sleep 30
	@echo "✅ DataHub should be available at http://localhost:9002"
	@echo "   Default credentials: datahub/datahub"

# Stop services
down:
	@echo "🛑 Stopping DataHub services..."
	@docker compose -f $(COMPOSE_FILE) down

# Restart services
restart:
	@echo "🔄 Restarting DataHub services..."
	@docker compose -f $(COMPOSE_FILE) restart

# Check status
status:
	@echo "📊 Service Status:"
	@docker compose -f $(COMPOSE_FILE) ps

# View all logs
logs:
	@docker compose -f $(COMPOSE_FILE) logs -f

# View specific service logs
logs-gms:
	@docker compose -f $(COMPOSE_FILE) logs -f datahub-gms

logs-frontend:
	@docker compose -f $(COMPOSE_FILE) logs -f datahub-frontend

logs-mysql:
	@docker compose -f $(COMPOSE_FILE) logs -f mysql

logs-kafka:
	@docker compose -f $(COMPOSE_FILE) logs -f kafka

logs-es:
	@docker compose -f $(COMPOSE_FILE) logs -f elasticsearch

# Clean everything
clean:
	@echo "⚠️  WARNING: This will delete all DataHub data!"
	@echo "Are you sure? Type 'yes' to confirm: "
	@read REPLY && \
	if [ "$$REPLY" = "yes" ]; then \
		docker compose -f $(COMPOSE_FILE) down -v; \
		echo "✅ All data removed"; \
	else \
		echo "❌ Cancelled"; \
	fi

# Install robotics ingestion with GCS dependencies
install:
	@echo "📦 Installing robotics ingestion package with GCS support..."
	@echo "⚠️  Make sure you have activated your virtual environment!"
	@cd metadata-ingestion && uv pip install -e ".[robotics-session,robotics-schema]"
	@echo "✅ Installation complete"

# Create structured properties
props:
	@echo "🏗️  Creating structured properties..."
	@echo "⚠️  Make sure you have activated your virtual environment!"
	@cd metadata-ingestion && python examples/robotics/create_structured_properties.py
	@echo "✅ Properties created"

# Ingest schemas from GCS or local fallback
schemas:
	@echo "📚 Ingesting Avro schemas..."
	@echo "⚠️  Make sure you have activated your virtual environment!"
	@cd metadata-ingestion && datahub ingest -c examples/robotics/schema_ingestion.yml
	@echo "✅ Schema ingestion complete"

# Run ingestion
ingest:
	@echo "🔄 Running robotics ingestion..."
	@echo "⚠️  Make sure you have activated your virtual environment!"
	@cd metadata-ingestion && datahub ingest -c examples/robotics/robotics_ingestion.yml
	@echo "✅ Ingestion complete"

# Complete ingestion workflow: schemas, then data
ingest-all: schemas ingest
	@echo "✅ Complete ingestion workflow finished!"

# Quick health check
health:
	@echo "🏥 Health Check:"
	@curl -s http://localhost:8080/health | python -m json.tool 2>/dev/null && echo "GMS: ✅" || echo "GMS: ❌"
	@curl -s http://localhost:9002 > /dev/null 2>&1 && echo "Frontend: ✅" || echo "Frontend: ❌"

# Pull latest images
pull:
	@echo "⬇️  Pulling latest DataHub images..."
	@docker compose -f $(COMPOSE_FILE) pull

# Quick setup - everything in one command
quickstart: up
	@echo "⏳ Waiting for DataHub to be fully ready..."
	@sleep 60
	@$(MAKE) install
	@$(MAKE) props
	@$(MAKE) schemas
	@$(MAKE) ingest
	@echo "🎉 Setup complete! Visit http://localhost:9002"

# Alternative: Use DataHub CLI quickstart
cli-quickstart:
	@echo "🚀 Starting DataHub via CLI..."
	@python3 -m pip install --upgrade acryl-datahub
	@datahub docker quickstart

# Alternative: Use gradle
gradle-start:
	@echo "🚀 Starting DataHub via Gradle..."
	@./gradlew quickstart

# Build custom Docker images with robotic entities
build:
	@echo "🔨 Building custom DataHub images with robotic entities..."
	@echo "  Building datahub-gms-robotics..."
	@docker build -f docker/robotics/Dockerfile.gms -t datahub-gms-robotics:latest $(DOCKER_CONTEXT)
	@echo "  Building datahub-upgrade-robotics..."
	@docker build -f docker/robotics/Dockerfile.upgrade -t datahub-upgrade-robotics:latest $(DOCKER_CONTEXT)
	@echo "✅ Custom images built successfully"

# Rebuild images (clean build)
rebuild:
	@echo "🔨 Rebuilding custom images (no cache)..."
	@docker build --no-cache -f docker/robotics/Dockerfile.gms -t datahub-gms-robotics:latest $(DOCKER_CONTEXT)
	@docker build --no-cache -f docker/robotics/Dockerfile.upgrade -t datahub-upgrade-robotics:latest $(DOCKER_CONTEXT)
	@echo "✅ Images rebuilt"

# Full restart with rebuild
full-restart: down build up
	@echo "✅ Full restart complete"