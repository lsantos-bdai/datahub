# DataHub Transition Project - Master Todo List

## Project Overview

Transitioning from Neo4j/GraphQL/React architecture to DataHub's entity/aspect metadata model for robotics session data platform.

**Start Date**: 2025-08-29  
**Target Completion**: 8 weeks  
**Current Status**: Phase 1 in progress (50% complete)

---

## Phase 1: Foundation (Week 1-2)

**Status**: 🟡 In Progress (3/6 tasks completed)

### ✅ Completed Tasks

#### 1. Create PDL Schema Definitions for All Custom Entities

**Status**: ✅ Completed  
**Date**: 2025-08-29  
**Details**: Created 8 PDL schema files defining 4 custom entity types

**Files Created**:

- `metadata-models/src/main/pegasus/com/linkedin/robotic/key/RoboticSessionKey.pdl`
- `metadata-models/src/main/pegasus/com/linkedin/robotic/session/RoboticSessionInfo.pdl`
- `metadata-models/src/main/pegasus/com/linkedin/robotic/key/RoboticAssetKey.pdl`
- `metadata-models/src/main/pegasus/com/linkedin/robotic/asset/RoboticAssetInfo.pdl`
- `metadata-models/src/main/pegasus/com/linkedin/robotic/key/RoboticEntityKey.pdl`
- `metadata-models/src/main/pegasus/com/linkedin/robotic/entity/RoboticEntityInfo.pdl`
- `metadata-models/src/main/pegasus/com/linkedin/robotic/key/RoboticTableKey.pdl`
- `metadata-models/src/main/pegasus/com/linkedin/robotic/table/RoboticTableInfo.pdl`

**Key Features Implemented**:

- Searchable fields with appropriate field types (KEYWORD, TEXT_PARTIAL, COUNT, BOOLEAN)
- TimeseriesField annotations for temporal data
- Relationship annotations for entity connections
- CustomProperties inclusion for flexible JSON storage

#### 2. Register Entities in entity-registry.yml

**Status**: ✅ Completed  
**Date**: 2025-08-29  
**Details**: Added 4 custom entities to DataHub's entity registry

**Modified File**: `metadata-models/src/main/resources/entity-registry.yml`

**Entities Registered**:

- `roboticSession`: Collection points with aspects (ownership, tags, lineage, browsePaths)
- `roboticAsset`: Immutable snapshots with relationship aspects
- `roboticEntity`: Persistent identities with evolution tracking
- `roboticTable`: Schema containers with version management

#### 3. Build and Deploy Metadata Models

**Status**: ✅ Completed  
**Date**: 2025-08-29  
**Details**: Successfully compiled PDL schemas and generated all required artifacts

**Build Artifacts Generated**:

- Java classes in `metadata-models/src/mainGeneratedDataTemplate/java/com/linkedin/robotic/`
- Avro schemas in `metadata-models/src/mainGeneratedAvroSchema/avro/com/linkedin/robotic/`
- OpenAPI specifications in `metadata-models/build/openapi/generated/`
- PDSC schemas in `metadata-models/build/mainLegacySchemas/com/linkedin/robotic/`

**Build Command**: `./gradlew :metadata-models:compileJava`

### ⏳ Pending Tasks

#### 4. Setup Development Environment with DataHub

**Status**: ⏳ Pending  
**Priority**: High  
**Estimated Time**: 4 hours

**Tasks**:

- [ ] Start DataHub stack with Docker Compose
- [ ] Verify GMS (backend) is running
- [ ] Verify frontend is accessible
- [ ] Configure development settings
- [ ] Test entity creation via REST API
- [ ] Verify custom entities are recognized

**Commands**:

```bash
./gradlew quickstartDebug
docker compose logs datahub-gms
docker compose logs datahub-frontend-react
```

#### 5. Create Structured Property Definitions

**Status**: ⏳ Pending  
**Priority**: High  
**Estimated Time**: 6 hours

**Tasks**:

- [ ] Identify all enum fields from Avro schemas
- [ ] Create structured property definitions for filterable fields
- [ ] Register properties for each table type
- [ ] Map properties to entity types
- [ ] Test property filtering in UI

**Properties to Create**:

- Robot task types
- Location identifiers
- Collection status values
- Database names
- Table versions

#### 6. Implement Schema Ingestion from GCS

**Status**: ⏳ Pending  
**Priority**: Medium  
**Estimated Time**: 8 hours

**Tasks**:

- [ ] Create GCS schema fetcher
- [ ] Parse Avro schemas from GCS
- [ ] Create roboticTable entities for each schema
- [ ] Attach SchemaMetadata aspects
- [ ] Build version lineage between schemas
- [ ] Test schema browsing in UI

**GCS Path**: `gs://schema-management-mle-sandbox-401920/bdai/ingestion/`

---

## Phase 2: Data Ingestion (Week 2-3)

**Status**: 🔴 Not Started (0/6 tasks completed)

### ⏳ Pending Tasks

#### 7. Port EntityResolver Logic to DataHub

**Status**: ⏳ Pending  
**Priority**: High  
**Estimated Time**: 8 hours

**Tasks**:

- [ ] Analyze existing EntityResolver in `datahub_testing/ingestion/lib/EntityResolver.js`
- [ ] Port entity resolution logic to Python
- [ ] Implement entity ID generation algorithm
- [ ] Create entity cache for performance
- [ ] Test entity resolution with sample data

#### 8. Implement Session Ingestion Pipeline

**Status**: ⏳ Pending  
**Priority**: High  
**Estimated Time**: 10 hours

**Tasks**:

- [ ] Create Python ingestion script
- [ ] Parse JSON session files from `ingest_data/`
- [ ] Create roboticSession entities
- [ ] Extract session metadata
- [ ] Implement batch processing
- [ ] Add progress tracking

**Sample Data**: 50 JSON files in `ingest_data/` directory

#### 9. Create Asset Ingestion with Property Extraction

**Status**: ⏳ Pending  
**Priority**: High  
**Estimated Time**: 10 hours

**Tasks**:

- [ ] Parse assets from session JSON
- [ ] Create roboticAsset entities
- [ ] Extract and store JSON properties
- [ ] Link assets to sessions
- [ ] Link assets to entities
- [ ] Implement property validation

#### 10. Build Lineage Relationships

**Status**: ⏳ Pending  
**Priority**: High  
**Estimated Time**: 6 hours

**Tasks**:

- [ ] Create Asset → Entity lineage
- [ ] Create Entity → Session lineage
- [ ] Create Session → Table lineage
- [ ] Implement cross-references between assets
- [ ] Test lineage visualization in UI

#### 11. Implement Reference Resolution

**Status**: ⏳ Pending  
**Priority**: Medium  
**Estimated Time**: 6 hours

**Tasks**:

- [ ] Parse asset references from JSON
- [ ] Resolve reference URNs
- [ ] Create relationship aspects
- [ ] Handle missing references
- [ ] Validate reference integrity

#### 12. Add Ingestion Monitoring and Error Handling

**Status**: ⏳ Pending  
**Priority**: Medium  
**Estimated Time**: 4 hours

**Tasks**:

- [ ] Add logging framework
- [ ] Implement retry logic
- [ ] Create error reporting
- [ ] Add ingestion metrics
- [ ] Create checkpoint system for resume

---

## Phase 3: API Development (Week 3-4)

**Status**: 🔴 Not Started (0/5 tasks completed)

### ⏳ Pending Tasks

#### 13. Extend GraphQL Schema with Custom Types

**Status**: ⏳ Pending  
**Priority**: High  
**Estimated Time**: 8 hours

**Tasks**:

- [ ] Define RoboticSession GraphQL type
- [ ] Define RoboticAsset GraphQL type
- [ ] Define RoboticEntity GraphQL type
- [ ] Define RoboticTable GraphQL type
- [ ] Add custom query endpoints
- [ ] Test GraphQL queries

#### 14. Implement Custom Resolvers for Sessions/Assets

**Status**: ⏳ Pending  
**Priority**: High  
**Estimated Time**: 10 hours

**Tasks**:

- [ ] Create sessionById resolver
- [ ] Create roboticAssets resolver with filtering
- [ ] Create entityEvolution resolver
- [ ] Implement pagination
- [ ] Add sorting capabilities

#### 15. Add Property Value Aggregation Endpoints

**Status**: ⏳ Pending  
**Priority**: Medium  
**Estimated Time**: 6 hours

**Tasks**:

- [ ] Create property value aggregation resolver
- [ ] Implement distinct value extraction
- [ ] Add count aggregations
- [ ] Support multiple field aggregation
- [ ] Optimize for performance

#### 16. Create Filter Translation Layer

**Status**: ⏳ Pending  
**Priority**: High  
**Estimated Time**: 8 hours

**Tasks**:

- [ ] Map Neo4j filters to DataHub filters
- [ ] Implement filter combination logic
- [ ] Support complex filter expressions
- [ ] Add filter validation
- [ ] Test with existing filter patterns

#### 17. Add Performance Optimizations

**Status**: ⏳ Pending  
**Priority**: Low  
**Estimated Time**: 6 hours

**Tasks**:

- [ ] Implement Redis caching
- [ ] Add query batching
- [ ] Optimize resolver performance
- [ ] Add connection pooling
- [ ] Implement lazy loading

---

## Phase 4: Frontend Migration (Week 4-6)

**Status**: 🔴 Not Started (0/6 tasks completed)

### ⏳ Pending Tasks

#### 18. Setup Custom Entity Renderers

**Status**: ⏳ Pending  
**Priority**: High  
**Estimated Time**: 8 hours

**Tasks**:

- [ ] Create RoboticSessionRenderer
- [ ] Create RoboticAssetRenderer
- [ ] Create RoboticEntityRenderer
- [ ] Create RoboticTableRenderer
- [ ] Register renderers in entity registry

#### 19. Port SessionList to DataHub Browse

**Status**: ⏳ Pending  
**Priority**: High  
**Estimated Time**: 10 hours

**Tasks**:

- [ ] Migrate SessionList component
- [ ] Implement browse functionality
- [ ] Add session cards
- [ ] Port session metadata display
- [ ] Test browse experience

#### 20. Migrate Filter Components

**Status**: ⏳ Pending  
**Priority**: High  
**Estimated Time**: 12 hours

**Tasks**:

- [ ] Port DynamicFilter component
- [ ] Port StringFilter component
- [ ] Port ArrayFilter component
- [ ] Port FilterExplorer component
- [ ] Integrate with structured properties

#### 21. Implement Asset Discovery Views

**Status**: ⏳ Pending  
**Priority**: High  
**Estimated Time**: 10 hours

**Tasks**:

- [ ] Port AssetDiscovery component
- [ ] Implement search functionality
- [ ] Add result rendering
- [ ] Port asset cards
- [ ] Test discovery experience

#### 22. Create Custom Profile Pages

**Status**: ⏳ Pending  
**Priority**: Medium  
**Estimated Time**: 10 hours

**Tasks**:

- [ ] Create SessionProfile component
- [ ] Create AssetProfile component
- [ ] Create EntityProfile component
- [ ] Create TableProfile component
- [ ] Add custom tabs and sections

#### 23. Port Existing React Components

**Status**: ⏳ Pending  
**Priority**: Low  
**Estimated Time**: 10 hours

**Tasks**:

- [ ] Port SessionDetailPanel
- [ ] Port TableDetailPanel
- [ ] Port utility components
- [ ] Update component styling

---

## Phase 5: Testing & Validation (Week 6-7)

**Status**: 🔴 Not Started (0/6 tasks completed)

### ⏳ Pending Tasks

#### 24. Data Validation (Completeness, Accuracy)

**Status**: ⏳ Pending  
**Priority**: High  
**Estimated Time**: 8 hours

**Tasks**:

- [ ] Verify all 50 sessions imported
- [ ] Validate ~1,400 assets created
- [ ] Check property completeness
- [ ] Verify entity resolution
- [ ] Compare with Neo4j data

#### 25. Performance Testing

**Status**: ⏳ Pending  
**Priority**: High  
**Estimated Time**: 8 hours

**Tasks**:

- [ ] Test search performance
- [ ] Test filter performance
- [ ] Test lineage traversal
- [ ] Measure API response times
- [ ] Load test with concurrent users

#### 26. User Acceptance Testing

**Status**: ⏳ Pending  
**Priority**: High  
**Estimated Time**: 6 hours

**Tasks**:

- [ ] Create UAT test cases
- [ ] Conduct user sessions
- [ ] Gather feedback
- [ ] Document issues
- [ ] Prioritize fixes

#### 27. Documentation Creation

**Status**: ⏳ Pending  
**Priority**: Medium  
**Estimated Time**: 8 hours

**Tasks**:

- [ ] Write user guide
- [ ] Create API documentation
- [ ] Document entity schemas
- [ ] Create migration guide
- [ ] Write troubleshooting guide

#### 28. Training Materials Preparation

**Status**: ⏳ Pending  
**Priority**: Medium  
**Estimated Time**: 6 hours

**Tasks**:

- [ ] Create training slides
- [ ] Record demo videos
- [ ] Write quick start guide
- [ ] Create FAQ document
- [ ] Prepare workshop materials

#### 29. Bug Fixes and Optimizations

**Status**: ⏳ Pending  
**Priority**: High  
**Estimated Time**: 10 hours

**Tasks**:

- [ ] Fix identified bugs
- [ ] Optimize slow queries
- [ ] Improve UI responsiveness
- [ ] Address user feedback
- [ ] Final polish

---

## Phase 6: Migration & Cutover (Week 7-8)

**Status**: 🔴 Not Started (0/6 tasks completed)

### ⏳ Pending Tasks

#### 30. Parallel Run Both Systems

**Status**: ⏳ Pending  
**Priority**: High  
**Estimated Time**: 4 hours

**Tasks**:

- [ ] Deploy DataHub to production
- [ ] Configure parallel operation
- [ ] Monitor both systems
- [ ] Compare outputs
- [ ] Document differences

#### 31. Data Reconciliation

**Status**: ⏳ Pending  
**Priority**: High  
**Estimated Time**: 6 hours

**Tasks**:

- [ ] Compare entity counts
- [ ] Validate relationships
- [ ] Check property values
- [ ] Verify search results
- [ ] Document discrepancies

#### 32. User Migration Planning

**Status**: ⏳ Pending  
**Priority**: High  
**Estimated Time**: 4 hours

**Tasks**:

- [ ] Create migration schedule
- [ ] Notify users
- [ ] Plan training sessions
- [ ] Prepare support resources
- [ ] Schedule cutover window

#### 33. Final Data Sync

**Status**: ⏳ Pending  
**Priority**: High  
**Estimated Time**: 4 hours

**Tasks**:

- [ ] Stop Neo4j writes
- [ ] Final data export
- [ ] Import to DataHub
- [ ] Verify completeness
- [ ] Final validation

#### 34. Cutover Execution

**Status**: ⏳ Pending  
**Priority**: High  
**Estimated Time**: 4 hours

**Tasks**:

- [ ] Update DNS/routing
- [ ] Switch user traffic
- [ ] Monitor system health
- [ ] Verify functionality
- [ ] Rollback plan ready

#### 35. Neo4j Decommissioning

**Status**: ⏳ Pending  
**Priority**: Low  
**Estimated Time**: 2 hours

**Tasks**:

- [ ] Backup Neo4j data
- [ ] Archive for compliance
- [ ] Stop Neo4j services
- [ ] Release resources
- [ ] Update documentation

---

## Progress Summary

### Overall Progress

- **Total Tasks**: 35
- **Completed**: 3 (9%)
- **In Progress**: 0 (0%)
- **Pending**: 32 (91%)

### Phase Progress

| Phase                         | Status         | Progress | Completed | Total |
| ----------------------------- | -------------- | -------- | --------- | ----- |
| Phase 1: Foundation           | 🟡 In Progress | 50%      | 3         | 6     |
| Phase 2: Data Ingestion       | 🔴 Not Started | 0%       | 0         | 6     |
| Phase 3: API Development      | 🔴 Not Started | 0%       | 0         | 5     |
| Phase 4: Frontend Migration   | 🔴 Not Started | 0%       | 0         | 6     |
| Phase 5: Testing & Validation | 🔴 Not Started | 0%       | 0         | 6     |
| Phase 6: Migration & Cutover  | 🔴 Not Started | 0%       | 0         | 6     |

### Time Estimates

- **Total Estimated Hours**: ~262 hours
- **Completed Work**: ~20 hours
- **Remaining Work**: ~242 hours

---

## Key Files and Resources

### Documentation

- **Transition Plan**: `/home/lsantos/projects/datahub/datahub/claude_docs/DATAHUB_TRANSITION_PLAN.md`
- **Architecture Docs**: `/home/lsantos/projects/datahub/datahub/claude_docs/DATAHUB_ARCHITECTURE_COMPLETE.md`
- **Repository Audit**: `/home/lsantos/projects/datahub/datahub/claude_docs/DATAHUB_REPOSITORY_AUDIT.md`

### Source Code

- **PDL Schemas**: `/home/lsantos/projects/datahub/datahub/metadata-models/src/main/pegasus/com/linkedin/robotic/`
- **Entity Registry**: `/home/lsantos/projects/datahub/datahub/metadata-models/src/main/resources/entity-registry.yml`
- **Sample Data**: `/home/lsantos/projects/datahub/datahub_testing/ingest_data/`
- **Neo4j Implementation**: `/home/lsantos/projects/datahub/datahub_testing/`

### External Resources

- **GCS Schemas**: `gs://schema-management-mle-sandbox-401920/bdai/ingestion/`

---

## Risk Register

| Risk                              | Impact | Probability | Mitigation                                 |
| --------------------------------- | ------ | ----------- | ------------------------------------------ |
| Schema evolution breaking changes | High   | Low         | Version management, backward compatibility |
| Performance degradation           | Medium | Medium      | Caching, optimization, load testing        |
| User adoption resistance          | Medium | Medium      | Training, documentation, gradual rollout   |
| Data loss during migration        | High   | Low         | Comprehensive backups, validation          |
| Integration complexity            | High   | Medium      | Phased approach, thorough testing          |

---

## Next Actions

### Immediate (Today)

1. ✅ Complete PDL schema definitions
2. ✅ Register entities in entity-registry.yml
3. ✅ Build metadata models
4. ⏳ Start DataHub development environment

### This Week

1. Setup development environment with DataHub
2. Create structured property definitions
3. Begin schema ingestion implementation

### Next Week

1. Start Phase 2: Data Ingestion
2. Port EntityResolver logic
3. Implement session ingestion pipeline

---

## Notes and Decisions

### Architecture Decisions

- Using JSON storage in customProperties for dynamic fields (maintains Neo4j pattern)
- Implementing 4 custom entity types to preserve existing data model
- Using structured properties for enum fields to enable filtering
- Maintaining entity-asset separation for temporal tracking

### Technical Decisions

- Python for ingestion (DataHub standard)
- React components to be ported, not rewritten
- GraphQL API extensions for backward compatibility
- Batch processing for performance

### Open Questions

1. How to handle schema version migrations?
2. Should we implement real-time ingestion?
3. What's the backup strategy for DataHub?
4. How to handle user permissions migration?

---

## Revision History

| Date       | Version | Changes                                                  | Author |
| ---------- | ------- | -------------------------------------------------------- | ------ |
| 2025-08-29 | 1.0     | Initial creation, Phase 1 progress                       | Claude |
| 2025-08-30 | 1.1     | Removed BigQuery SQL generation features (Tasks 17 & 24) | Claude |

---

## Contact Information

**Project Lead**: TBD  
**Technical Lead**: TBD  
**DataHub Admin**: TBD  
**Support Channel**: TBD

---

_This document is a living document and will be updated as the project progresses._
