# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Essential Commands

**Build and test:**

```bash
./gradlew build           # Build entire project
./gradlew check           # Run all tests and linting
./gradlew clean           # Clean build artifacts

# Note that each directory typically has a build.gradle file, but the available tasks follow similar conventions.

# Java code
./gradlew spotlessApply   # Java code formatting
./gradlew test            # Run Java tests
./gradlew :module-name:test --tests TestClassName  # Run specific Java test

# Python code
./gradlew :metadata-ingestion:testQuick     # Fast Python unit tests
./gradlew :metadata-ingestion:testFull      # Full Python test suite
./gradlew :metadata-ingestion:lint          # Python linting (ruff, mypy)
./gradlew :metadata-ingestion:lintFix       # Python linting auto-fix (ruff only)
./gradlew :metadata-ingestion:installDev    # Setup Python environment

# Frontend code (React)
./gradlew :datahub-web-react:yarnInstall    # Install frontend dependencies
./gradlew :datahub-web-react:yarnBuild      # Build frontend
./gradlew :datahub-web-react:yarnLint       # Frontend linting
./gradlew :datahub-web-react:yarnTest       # Frontend tests
```

**Development setup:**

```bash
./gradlew quickstartDebug                    # Start full DataHub stack with debugging
./gradlew debugReload                        # Refresh components after changes
cd datahub-web-react && yarn start          # Frontend dev server (hot reload)
cd datahub-web-react && yarn preview --proxy="http://localhost:9002"  # Frontend with remote GMS
```

**Common debugging:**

```bash
docker compose logs datahub-gms             # View backend logs
docker compose logs datahub-frontend-react  # View frontend logs
docker compose restart datahub-gms          # Restart backend after changes
```

## Architecture Overview

DataHub is a **schema-first, event-driven metadata platform** with three core layers:

### Core Services

- **GMS (Generalized Metadata Service)**: Java/Spring backend handling metadata storage and REST/GraphQL APIs
- **Frontend**: React/TypeScript application consuming GraphQL APIs
- **Ingestion Framework**: Python CLI and connectors for extracting metadata from data sources
- **Event Streaming**: Kafka-based real-time metadata change propagation

### Key Modules

**Java Modules (JDK 17, targeting Java 11):**
- `metadata-models/`: Avro/PDL schemas defining the metadata model
- `metadata-service/`: Backend services, APIs, and business logic
- `datahub-graphql-core/`: GraphQL schema and resolvers
- `metadata-io/`: Metadata I/O and persistence layer
- `metadata-auth/`: Authentication and authorization
- `metadata-events/`: Event models and processing

**Python Modules:**
- `metadata-ingestion/`: Python ingestion framework and CLI
- `datahub-actions/`: Action framework for automations
- `metadata-ingestion-modules/airflow-plugin/`: Airflow integration
- `metadata-ingestion-modules/gx-plugin/`: Great Expectations plugin
- `metadata-ingestion-modules/dagster-plugin/`: Dagster integration
- `metadata-ingestion-modules/prefect-plugin/`: Prefect integration

**Frontend Module:**
- `datahub-web-react/`: React/TypeScript frontend application

Each Python module has a gradle setup similar to `metadata-ingestion/` (documented above)

### Metadata Model Concepts

- **Entities**: Core objects (Dataset, Dashboard, Chart, CorpUser, DataPlatform, etc.)
- **Aspects**: Metadata facets (Ownership, Schema, Documentation, Tags, etc.)
- **URNs**: Unique identifiers (`urn:li:dataset:(urn:li:dataPlatform:mysql,db.table,PROD)`)
- **MCE/MCL**: Metadata Change Events/Logs for updates
- **Entity Registry**: YAML config defining entity-aspect relationships (`metadata-models/src/main/resources/entity-registry.yml`)
- **Relationships**: Graph edges between entities (e.g., Dataset -> Dataset lineage)

## Development Flow

1. **Schema changes** in `metadata-models/` trigger code generation across all languages
2. **Backend changes** in `metadata-service/` and other Java modules expose new REST/GraphQL APIs
3. **Frontend changes** in `datahub-web-react/` consume GraphQL APIs via generated TypeScript types
4. **Ingestion changes** in `metadata-ingestion/` emit metadata to backend APIs

## Code Standards

### General Principles

- This is production code - maintain high quality
- Follow existing patterns within each module
- Generate appropriate unit tests
- Use type annotations everywhere (Python/TypeScript)
- Check for existing utilities before creating new ones

### Language-Specific

- **Java**: 
  - Use Spotless formatting, Spring Boot patterns, TestNG/JUnit Jupiter for tests
  - Follow dependency injection patterns with Spring
  - Use Lombok for boilerplate reduction
  - Tests go in `src/test/java/` mirroring package structure
  
- **Python**: 
  - Use ruff for linting/formatting, pytest for testing, pydantic for configs
  - **Type Safety**: Everything must have type annotations, avoid `Any` type, use specific types (`Dict[str, int]`, `TypedDict`)
  - **Data Structures**: Prefer dataclasses/pydantic for internal data, return dataclasses over tuples
  - **Code Quality**: Avoid global state, use named arguments, don't re-export in `__init__.py`, refactor repetitive code
  - **Error Handling**: Robust error handling with layers of protection for known failure points
  - **Import Order**: Standard library, third-party, local imports (ruff enforces this)
  
- **TypeScript**: 
  - Use Prettier formatting, strict types (no `any`), React Testing Library
  - Follow React hooks patterns and functional components
  - Use generated GraphQL types from `src/graphql-types.ts`
  - Component structure: Props interface, styled components, then main component

### Testing Strategy

- **Python**: Tests go in the `tests/` directory alongside `src/`, use `assert` statements, fixtures in `conftest.py`
- **Java**: Tests alongside source in `src/test/`, use TestNG or JUnit Jupiter
- **Frontend**: Tests in `__tests__/` or `.test.tsx` files, use React Testing Library
- **Integration tests**: `smoke-test/` directory for end-to-end testing
- **Performance tests**: `perf-test/` directory for load testing

#### Security Testing: Configuration Property Classification

**Critical test**: `metadata-io/src/test/java/com/linkedin/metadata/system_info/collectors/PropertiesCollectorConfigurationTest.java`

This test prevents sensitive data leaks by requiring explicit classification of all configuration properties as either sensitive (redacted) or non-sensitive (visible in system info).

**When adding new configuration properties**: The test will fail with clear instructions on which classification list to add your property to. Refer to the test file's comprehensive documentation for template syntax and examples.

This is a mandatory security guardrail - never disable or skip this test.

### Commits

- Follow Conventional Commits format for commit messages (feat:, fix:, docs:, style:, refactor:, test:, chore:)
- Breaking Changes: Always update `docs/how/updating-datahub.md` for breaking changes. Write entries for non-technical audiences, reference the PR number, and focus on what users need to change rather than internal implementation details
- Include issue numbers when applicable (#1234)

## Key Documentation

**Essential reading:**

- `docs/architecture/architecture.md` - System architecture overview
- `docs/modeling/metadata-model.md` - How metadata is modeled
- `docs/what-is-datahub/datahub-concepts.md` - Core concepts (URNs, entities, etc.)
- `docs/api/graphql/overview.md` - GraphQL API documentation
- `docs/how/updating-datahub.md` - Breaking changes documentation

**External docs:**

- https://datahubproject.io/docs/developers - Official developer guide
- https://demo.datahubproject.io/ - Live demo environment
- https://slack.datahubproject.io/ - Community Slack

## Important Notes

- Entity Registry is defined in YAML, not code (`entity-registry.yml`)
- All metadata changes flow through the event streaming system (Kafka)
- GraphQL schema is generated from backend GMS APIs
- Frontend uses code generation for GraphQL types - run `yarn generate` after API changes
- Python ingestion runs as a separate process/container from the backend
- Use `@Nullable` annotations in Java and `Optional<>` types appropriately
- Database migrations are handled by Flyway in `metadata-service/war/src/main/resources/db/`

## Environment-Specific Notes

- **Virtual Environment**: Always source `.venv` before running Python executables: `source /home/lsantos/projects/datahub/datahub/.venv/bin/activate`
  - **Important**: Always activate the virtual environment BEFORE using `make` commands that involve Python (e.g., `make ingest`, `make props`, `make install`)
- **Directory Navigation**: Use `builtin cd` instead of `cd` due to zoxide shell integration. Only use `builtin` for cd command, not for other commands
- **Gradle/Gradlew**: Run gradlew commands from the repository root directory (`/home/lsantos/projects/datahub/datahub/`), not from subdirectories
- **Python Binding Generation**: After modifying Avro schemas (.avsc files), regenerate Python bindings by running `./gradlew :metadata-ingestion:codegen` from the repository root
- **Makefile Usage**: When working with this repository, reference the @Makefile to understand available commands and developer workflows. The Makefile provides convenient shortcuts for common operations like ingestion, Docker management, and development setup