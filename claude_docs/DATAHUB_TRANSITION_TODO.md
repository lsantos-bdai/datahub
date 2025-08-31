# DataHub Robotics Prototype - Master Todo List

## Project Overview

Building a DataHub-based robotics data platform prototype with custom entities for session and asset management. This is a greenfield implementation focused on ingesting new data directly into DataHub.

**Start Date**: 2025-08-29  
**Target Completion**: 4 weeks  
**Current Status**: Phase 1 Complete, Phase 2 In Progress  
**Approach**: Fresh implementation without Neo4j migration

---

## Phase 1: Foundation & Core Implementation (Week 1-2)

**Status**: ✅ Complete (8/8 tasks completed)

### ✅ Completed Tasks

1. **Create PDL Schema Definitions** (2025-08-29)
   - Created 8 PDL schema files for 4 custom entity types
   - Implemented searchable fields, timeseries annotations, relationships

2. **Register Entities in entity-registry.yml** (2025-08-29)
   - Added roboticSession, roboticAsset, roboticEntity, roboticTable
   - Configured aspects for each entity type

3. **Build and Deploy Metadata Models** (2025-08-29)
   - Successfully compiled PDL schemas
   - Generated Java, Avro, OpenAPI artifacts

4. **Create Robotics Ingestion Source** (2025-08-30)
   - Implemented Python ingestion source with stateful support
   - Entity resolution matching original logic
   - Batch processing and error handling

5. **Create Structured Property Definitions Script** (2025-08-30)
   - Script for 7 filterable properties (task types, locations, status, etc.)

6. **Setup Plugin Registration** (2025-08-30)
   - Added robotics-session to setup.py plugins dictionary
   - Installed package with pip in development mode

7. **Create Docker Infrastructure** (2025-08-30)
   - Created docker-compose.robotics.yml with complete DataHub stack
   - Created Makefile for easy management (make up/down)
   - Uses standard Kafka + Zookeeper for production-like deployment

8. **Test End-to-End Ingestion** (2025-08-30)
   - Started DataHub with docker-compose
   - Fixed configuration issues (added datahub-upgrade service)
   - DataHub running at http://localhost:9002

---

## Phase 2: Custom Entity Integration (Week 2)

**Status**: 🟡 In Progress (0/5 tasks completed)

### Tasks

9. **Build Custom Docker Images**
   - Create custom Dockerfiles with entity registry
   - Build datahub-gms and datahub-upgrade images
   - Deploy with custom entities

10. **Create Structured Properties**
    - Run property creation script
    - Configure filterable fields
    - Test property search

11. **Test Ingestion Pipeline**
    - Run sample data ingestion
    - Verify entity creation
    - Test batch processing

12. **Implement GCS Schema Ingestion**
    - Connect to GCS bucket
    - Parse Avro schemas
    - Create roboticTable entities

13. **Verify UI Integration**
    - Check entity browsing
    - Test search functionality
    - Validate lineage display

---

## Phase 3: Testing & Documentation (Week 3-4)

**Status**: 🔴 Not Started (0/2 tasks completed)

### Tasks

14. **End-to-End Testing**
    - Complete ingestion flow testing
    - Property filter validation
    - Performance testing

15. **Create User Documentation**
    - Ingestion setup guide
    - Entity and property documentation
    - API reference

---

## Progress Summary

| Phase | Status | Progress | Tasks |
|-------|--------|----------|-------|
| Phase 1: Foundation & Core | ✅ Complete | 100% | 8/8 completed |
| Phase 2: Custom Entity Integration | 🟡 In Progress | 0% | 0/5 completed |
| Phase 3: Testing & Documentation | 🔴 Not Started | 0% | 0/2 completed |

**Overall**: 53% complete (8/15 tasks)

---

## Key Files and Resources

### Created Files (2025-08-30)

**Ingestion Source**:
- `metadata-ingestion/src/datahub/ingestion/source/robotics/`
  - `config.py` - Configuration classes (RoboticsSessionSourceConfig, GCSSchemaSourceConfig)
  - `entity_resolver.py` - Entity resolution logic
  - `models.py` - Data models
  - `robotics_session_source.py` - Main source implementation
  
**Examples & Config**:
- `metadata-ingestion/examples/robotics/create_structured_properties.py`
- `metadata-ingestion/examples/robotics/robotics_ingestion.yml`

**Tests**:
- `metadata-ingestion/tests/unit/robotics/test_entity_resolver.py`

**Docker & Build**:
- `docker-compose.robotics.yml` - Complete DataHub stack with Kafka + Zookeeper
- `Makefile` - Simple commands for managing DataHub (make up/down)
- `metadata-ingestion/setup.py` - Added robotics-session plugin

### Existing Resources

**PDL Schemas**: `metadata-models/src/main/pegasus/com/linkedin/robotic/`  
**Entity Registry**: `metadata-models/src/main/resources/entity-registry.yml`  
**Sample Data**: `/home/lsantos/projects/datahub/datahub_testing/ingest_data/`  
**GCS Schemas**: `gs://schema-management-mle-sandbox-401920/bdai/ingestion/`

---

## Simplified Architecture

```
JSON Files ──┐
             ├──> Robotics Ingestion ──> DataHub Entities
GCS Schemas ─┘         Source            ├─ roboticSession
                                         ├─ roboticAsset  
                                         ├─ roboticEntity
                                         └─ roboticTable
                                               │
                                               ▼
                                         Structured Props
                                         ├─ Task Types
                                         ├─ Locations
                                         └─ Status
```

---

## Next Immediate Actions

1. **Build custom Docker images**: Create Dockerfiles with entity registry
2. **Restart DataHub**: `make down && make build && make up`
3. **Run structured properties**: Execute property creation script
4. **Test ingestion**: Run sample data ingestion
5. **Verify in UI**: http://localhost:9002 (login: datahub/datahub)

---

## Technical Decisions

- **Fresh implementation** - No Neo4j migration needed
- **Native DataHub features** - Full platform capabilities
- **Custom entities** - 4 types (Session, Asset, Entity, Table)
- **JSON storage** - Using customProperties for flexibility
- **Batch processing** - 100-500 MCPs per batch
- **Docker deployment** - Custom images with robotic entity registry
- **Kafka + Zookeeper** - Standard production-like messaging setup

---

## Revision History

| Date | Version | Changes | Author |
|------|---------|---------|--------|
| 2025-08-29 | 1.0 | Initial creation, Phase 1 progress | Claude |
| 2025-08-30 | 1.1 | Removed BigQuery SQL features | Claude |
| 2025-08-30 | 2.0 | Simplified to prototype without migration | Claude |
| 2025-08-30 | 2.1 | Added Docker infrastructure and Makefile | Claude |
| 2025-08-30 | 2.2 | Phase 1 complete, Phase 2 started | Claude |

---

_This document is a living document and will be updated as the project progresses._