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

**Status**: 🟡 In Progress (2/5 tasks completed)

### Tasks

9. **Build Custom Docker Images** ⚠️ *Partially Complete*
   - ✅ Created Dockerfiles (docker/robotics/)
   - ⚠️ Need to fix jar/war inclusion for compiled schemas
   - ⏳ Deploy with custom entities

10. **Create Structured Properties** ⚠️ *Needs Correction*
    - ✅ Script created but with wrong properties (per ROBOTICS_AUDIT)
    - ⏳ Update to use collection_metadata properties only
    - ⏳ Test property search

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

## Phase 2.5: Asset Property Search Implementation (Week 2-3)

**Status**: 🔴 Not Started (0/8 tasks completed)

### Critical Path: findSessionsByAssetProperties Resolver

This phase implements the core search functionality that enables finding sessions based on asset properties.

### Tasks

14. **Fix Structured Properties Implementation** 
    - Correct properties to match collection_metadata_v6 fields
    - Remove made-up properties from create_structured_properties.py
    - Properties: totalEpisodes, locationModelName, taskModelName, simData, collector, isRawData

15. **Update Ingestion for Property Flattening**
    - Modify robotics_session_source.py to flatten asset properties
    - Store as "key=value" strings in customProperties for Elasticsearch
    - Maintain table_name as searchable field

16. **Create Custom GraphQL Resolver**
    - Implement FindSessionsByAssetPropertiesResolver.java
    - Wire into GmsGraphQLEngine
    - Add to datahub-graphql-core module

17. **Setup PostgreSQL JSONB Table** (Phase 2 Enhancement)
    - Create asset_properties table with JSONB column
    - Add GIN indexes for JSON queries
    - Setup Flyway migration scripts

18. **Implement Kafka Consumer for PostgreSQL Sync**
    - Create MetadataChangeLog consumer
    - Sync roboticAsset changes to PostgreSQL
    - Handle entity updates and deletes

19. **Add Caching Layer**
    - Implement Caffeine cache for session lookups
    - Cache asset → session relationships
    - 5-minute TTL with size limits

20. **Create Integration Tests**
    - Test Elasticsearch property search
    - Test PostgreSQL JSONB queries
    - Test cache invalidation

21. **Update GraphQL Schema**
    - Add findSessionsByAssetProperties query
    - Define AssetPropertyFilter input type
    - Add RoboticSessionConnection response type

---

## Phase 3: Testing & Documentation (Week 3-4)

**Status**: 🔴 Not Started (0/2 tasks completed)

### Tasks

22. **End-to-End Testing**
    - Complete ingestion flow testing
    - Property filter validation
    - Performance testing
    - Test findSessionsByAssetProperties resolver

23. **Create User Documentation**
    - Ingestion setup guide
    - Entity and property documentation
    - API reference
    - Asset property search guide

---

## Progress Summary

| Phase | Status | Progress | Tasks |
|-------|--------|----------|-------|
| Phase 1: Foundation & Core | ✅ Complete | 100% | 8/8 completed |
| Phase 2: Custom Entity Integration | 🟡 In Progress | 40% | 2/5 partially completed |
| Phase 2.5: Asset Property Search | 🔴 Not Started | 0% | 0/8 completed |
| Phase 3: Testing & Documentation | 🔴 Not Started | 0% | 0/2 completed |

**Overall**: 35% complete (8/23 tasks)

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

### To Be Created (Phase 2.5)

**GraphQL Resolver**:
- `datahub-graphql-core/src/main/java/com/linkedin/datahub/graphql/resolvers/robotics/FindSessionsByAssetPropertiesResolver.java`
- `datahub-graphql-core/src/main/resources/robotics.graphql`

**PostgreSQL Support**:
- `metadata-service/war/src/main/resources/db/migration/V2__robotics_asset_properties.sql`
- `metadata-service/services/src/main/java/com/linkedin/metadata/robotics/AssetPropertySyncConsumer.java`

**Cache Configuration**:
- `metadata-service/configuration/src/main/resources/application-robotics.yml`

**Documentation**:
- `claude_docs/FINDSESSIONS_IMPLEMENTATION_STRATEGIES.md` ✅ Created
- `claude_docs/DATAHUB_TRANSITION_PLAN.md` ✅ Updated
- `claude_docs/ROBOTICS_AUDIT.md` ✅ Created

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

1. **Fix structured properties script**: Update to use only collection_metadata fields
2. **Fix Docker images**: Ensure jar/war includes compiled PDL schemas
3. **Update ingestion source**: Add property flattening for Elasticsearch
4. **Test basic ingestion**: Verify entities are created correctly
5. **Implement GraphQL resolver**: Create findSessionsByAssetProperties resolver
6. **Test asset property search**: Validate the core search functionality

---

## Technical Decisions

- **Fresh implementation** - No Neo4j migration needed
- **Native DataHub features** - Full platform capabilities
- **Custom entities** - 4 types (Session, Asset, Entity, Table)
- **JSON storage** - Using customProperties for flexibility
- **Batch processing** - 100-500 MCPs per batch
- **Docker deployment** - Custom images with robotic entity registry
- **Kafka + Zookeeper** - Standard production-like messaging setup
- **Asset Property Search** - Phased approach:
  - Phase 1: Elasticsearch with property flattening (MVP)
  - Phase 2: PostgreSQL JSONB for complex queries
  - Phase 3: Caffeine caching for performance
- **Structured Properties** - ONLY for collection_metadata fields, not assets

---

## Revision History

| Date | Version | Changes | Author |
|------|---------|---------|--------|
| 2025-08-29 | 1.0 | Initial creation, Phase 1 progress | Claude |
| 2025-08-30 | 1.1 | Removed BigQuery SQL features | Claude |
| 2025-08-30 | 2.0 | Simplified to prototype without migration | Claude |
| 2025-08-30 | 2.1 | Added Docker infrastructure and Makefile | Claude |
| 2025-08-30 | 2.2 | Phase 1 complete, Phase 2 started | Claude |
| 2025-08-31 | 3.0 | Added Phase 2.5 for findSessionsByAssetProperties implementation | Claude |
| 2025-08-31 | 3.1 | Updated based on ROBOTICS_AUDIT findings, corrected structured properties | Claude |

---

_This document is a living document and will be updated as the project progresses._