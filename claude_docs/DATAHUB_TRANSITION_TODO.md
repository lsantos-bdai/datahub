# DataHub Robotics Prototype - Master Todo List

## Project Overview

Building a DataHub-based robotics data platform prototype with custom entities for session and asset management. This is a greenfield implementation focused on ingesting new data directly into DataHub.

**Start Date**: 2025-08-29  
**Target Completion**: 4 weeks  
**Current Status**: Phase 1 - 71% complete  
**Approach**: Fresh implementation without Neo4j migration

---

## Phase 1: Foundation & Core Implementation (Week 1-2)

**Status**: 🟡 In Progress (7/8 tasks completed)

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
   - Uses Redpanda (Kafka-compatible) for lighter weight messaging

### ⏳ Pending Tasks

8. **Test End-to-End Ingestion**
   - Start DataHub with docker-compose
   - Run structured properties script
   - Execute ingestion with sample JSON data
   - Verify entities in DataHub UI

---

## Phase 2: UI Development (Week 3)

**Status**: 🔴 Not Started (0/4 tasks completed)

### Tasks

8. **Implement GCS Schema Ingestion**
   - Connect to GCS bucket
   - Parse Avro schemas
   - Create roboticTable entities

9. **Create Custom Entity Renderers**
   - Build renderers for each entity type
   - Register with DataHub

10. **Build Browse and Search Views**
    - Session browse interface
    - Asset search with filters
    - Result cards

11. **Implement Lineage Visualization**
    - Configure lineage display
    - Custom lineage views

---

## Phase 3: Testing & Documentation (Week 4)

**Status**: 🔴 Not Started (0/2 tasks completed)

### Tasks

12. **End-to-End Testing**
    - Complete ingestion flow testing
    - Property filter validation
    - Performance testing

13. **Create User Documentation**
    - Ingestion setup guide
    - Entity and property documentation
    - API reference

---

## Progress Summary

| Phase | Status | Progress | Tasks |
|-------|--------|----------|-------|
| Phase 1: Foundation & Core | 🟡 In Progress | 88% | 7/8 completed |
| Phase 2: UI Development | 🔴 Not Started | 0% | 0/4 completed |
| Phase 3: Testing & Documentation | 🔴 Not Started | 0% | 0/2 completed |

**Overall**: 50% complete (7/14 tasks)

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
- `docker-compose.robotics.yml` - Complete DataHub stack with Redpanda
- `Makefile` - Simple commands for managing DataHub (make up/down)
- `Makefile.local` - Extended commands with more options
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

1. **Start DataHub**: `make up` (uses Docker Compose)
2. **Run structured properties**: `make props`
3. **Test ingestion**: `make ingest`
4. **Verify in UI**: http://localhost:9002 (login: datahub/datahub)

---

## Technical Decisions

- **Fresh implementation** - No Neo4j migration needed
- **Native DataHub features** - Full platform capabilities
- **Custom entities** - 4 types (Session, Asset, Entity, Table)
- **JSON storage** - Using customProperties for flexibility
- **Batch processing** - 100-500 MCPs per batch
- **Docker deployment** - Using pre-built images for faster setup
- **Redpanda** - Lightweight Kafka-compatible messaging (instead of full Kafka/Zookeeper)

---

## Revision History

| Date | Version | Changes | Author |
|------|---------|---------|--------|
| 2025-08-29 | 1.0 | Initial creation, Phase 1 progress | Claude |
| 2025-08-30 | 1.1 | Removed BigQuery SQL features | Claude |
| 2025-08-30 | 2.0 | Simplified to prototype without migration | Claude |
| 2025-08-30 | 2.1 | Added Docker infrastructure and Makefile | Claude |

---

_This document is a living document and will be updated as the project progresses._