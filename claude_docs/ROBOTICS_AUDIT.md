# DataHub Robotics Implementation Audit

## Executive Summary

This document audits the current DataHub robotics implementation against the actual requirements. Several misunderstandings have been identified, particularly around structured properties and the data model.

## 1. System Requirements (Actual)

### Core Objective
Find robotics sessions based on properties of assets associated with those sessions. The system should enable queries like:
- "Find all sessions using a Spot robot with firmware > 4.1.1"
- "Find all sessions with props that have color='mauve'"
- "Find all sessions using cameras with specific serial numbers"

### Data Architecture
```
Session (roboticSession)
    ├── collection_metadata_v* (session-level properties)
    │   ├── total_episodes
    │   ├── location.model_name
    │   ├── task.model_name
    │   ├── sim_data
    │   ├── collector
    │   └── is_raw_data
    │
    └── Asset Tables (multiple schemas, e.g., spot_db_v1, props_db_v1)
        └── Individual Assets (with schema-specific properties)
            ├── Spot robots (firmware, serial_number, wifi_ip, etc.)
            ├── Props (color, material, tags, etc.)
            ├── Cameras (model, serial_number, etc.)
            └── Other equipment...
```

## 2. Current Implementation Issues

### 2.1 Structured Properties Mistakes

**What was implemented (INCORRECT):**
```python
# These properties don't exist in the actual data
- io.robotics.taskType (navigation, manipulation, etc.)
- io.robotics.robotType (arm, mobile, drone, humanoid)
- io.robotics.skillCategory
- io.robotics.location (lab1, lab2, warehouse)
- io.robotics.sessionStatus
- io.robotics.dataQualityScore
- io.robotics.environmentType
```

**What should be implemented (CORRECT):**
Based on `collection_metadata_v6` actual fields:
```python
- io.robotics.totalEpisodes (integer)
- io.robotics.locationModelName (string from location.model_name)
- io.robotics.taskModelName (string from task.model_name)
- io.robotics.simData (boolean)
- io.robotics.collector (string)
- io.robotics.isRawData (boolean)
```

### 2.2 Data Model Misunderstanding

**Current assumption:** Custom entities with generic properties
**Reality:** Sessions contain references to assets from multiple typed tables, each following specific Avro schemas

## 3. Actual Data Structure Analysis

### 3.1 Session Structure
Each session JSON file contains:
- `session_id`: UUID identifier
- `dataset`: BigQuery dataset location
- `tables_found`: Count of asset tables
- `results`: Dictionary of asset tables with their records

### 3.2 Example Asset Tables

#### spot_db_v1 (Spot Robots)
```json
{
  "id": "1eeed28d-3849-8145-8801-f5a06a3538cd",
  "name": "Seashell",
  "firmware": "v4_1_1",
  "serial_number": 40750020.0,
  "wifi_ip": {"text": "10.17.30.67"},
  "mac_address": {"text": "00:30:1a:39:ed:91"},
  "locations": [{"name": "7th_floor_spot_lab_pen_6/7"}]
}
```

#### props_db_v1 (Physical Props)
```json
{
  "id": "1eeed28d-3849-81cd-ba14-d9fe3aeab83b",
  "name": "mug_024",
  "color": ["mauve"],
  "material": ["Plastic"],
  "tags": ["capture", "mug"],
  "owner_s": ["EngOps"]
}
```

#### collection_metadata_v6 (Session Metadata)
```json
{
  "total_episodes": 17,
  "location": {
    "model_name": "Office in Cambridge",
    "model_id": "1eeed28d-3849-8110-82cb-f36b1770d733"
  },
  "task": {
    "model_name": "putting_mugs_on_the_mug_tree",
    "model_id": "211ed28d-3849-8121-a842-cb438fd67777"
  },
  "sim_data": false,
  "collector": "test_user",
  "is_raw_data": true
}
```

## 4. Schema Management

### 4.1 Schema Location
- GCS: `gs://schema-management-mle-sandbox-401920/bdai/ingestion/`
- Local examples: `/schema_examples/`

### 4.2 Schema Types Found
- `BlackmagicDesignStudio4KPROG2.avsc` - Camera equipment
- `RobotTasksDatabase.avsc` - Task definitions
- `PropsDB.avsc` - Physical props
- `SpotDB.avsc` - Spot robots
- And many more...

### 4.3 Schema Versioning
Tables use versioned names (e.g., `props_db_v1`, `collection_metadata_v6`) to handle schema evolution.

## 5. Correct Implementation Plan

### 5.1 Entity Model
```
roboticSession (Key: session_id)
├── roboticSessionInfo (aspect)
│   ├── dataset
│   ├── tables_found
│   └── structured properties from collection_metadata
│
├── roboticAsset (Key: asset_id) [HAS relationship]
│   ├── roboticAssetInfo (aspect)
│   │   ├── name
│   │   ├── table_name (e.g., "spot_db_v1")
│   │   └── properties (JSON blob of all asset properties)
│   │
│   └── roboticTable (Key: table_name) [CONFORMS_TO relationship]
│       └── roboticTableInfo (aspect)
│           └── schema (Avro schema definition)
```

### 5.2 Structured Properties (Corrected)

```python
# For roboticSession entities only
structured_properties = [
    {
        "urn": "io.robotics.totalEpisodes",
        "displayName": "Total Episodes",
        "valueType": "NUMBER",
        "entityTypes": ["roboticSession"],
        "description": "Number of episodes in the session"
    },
    {
        "urn": "io.robotics.locationModelName",
        "displayName": "Location",
        "valueType": "STRING",
        "entityTypes": ["roboticSession"],
        "description": "Physical location where session was recorded"
    },
    {
        "urn": "io.robotics.taskModelName",
        "displayName": "Task",
        "valueType": "STRING",
        "entityTypes": ["roboticSession"],
        "description": "Task being performed in the session"
    },
    {
        "urn": "io.robotics.simData",
        "displayName": "Simulated Data",
        "valueType": "BOOLEAN",
        "entityTypes": ["roboticSession"],
        "description": "Whether this is simulated data"
    },
    {
        "urn": "io.robotics.collector",
        "displayName": "Collector",
        "valueType": "STRING",
        "entityTypes": ["roboticSession"],
        "description": "User who collected the data"
    },
    {
        "urn": "io.robotics.isRawData",
        "displayName": "Raw Data",
        "valueType": "BOOLEAN",
        "entityTypes": ["roboticSession"],
        "description": "Whether this is raw unprocessed data"
    }
]
```

### 5.3 Asset Property Search Strategy

Instead of structured properties on assets, implement:

1. **JSON Query Support**: Store asset properties as JSON in DataHub custom properties
2. **Dynamic Schema Loading**: Load Avro schemas to understand property types
3. **Relationship Traversal**: Find sessions through asset relationships

Example query flow:
```
User Query: "Sessions with Spot robots having firmware v4_1_1"
↓
1. Search roboticAsset where:
   - table_name = "spot_db_v1"
   - properties.firmware = "v4_1_1"
↓
2. Traverse HAS relationship to find parent roboticSession
↓
3. Return matching sessions
```

## 6. Frontend UI Requirements

### 6.1 Session-Level Filters
Simple filters for collection_metadata properties:
- Total episodes (numeric range)
- Location (dropdown from known locations)
- Task (dropdown from known tasks)
- Sim data (checkbox)
- Collector (text input)
- Raw data (checkbox)

### 6.2 Asset-Based Filters
Dynamic UI component per asset table:

```
┌─────────────────────────────────────┐
│ Filter by Asset Properties          │
├─────────────────────────────────────┤
│ Table: [spot_db_v1         ▼]      │
│                                     │
│ ○ Specific Asset: [________]       │
│ ● Advanced Search:                 │
│   Firmware: [________]              │
│   Serial Number: [________]         │
│   Location: [________]              │
│                                     │
│ [+ Add Another Table Filter]        │
└─────────────────────────────────────┘
```

### 6.3 Props Special Handling
For `props_db_v1`, provide both:
- Specific prop search (e.g., "mug_041")
- Property-based search (e.g., color="mauve")

## 7. Gap Analysis

| Component | Current State | Required State | Gap |
|-----------|--------------|----------------|-----|
| Entity Model | ✅ 4 entity types defined | ✅ Correct | None |
| PDL Schemas | ✅ Compiled | ✅ Correct | None |
| Docker Images | ⚠️ Built but failing | Need to include compiled schemas | Fix jar/war inclusion |
| Structured Properties | ❌ Incorrect properties | Need collection_metadata properties | Complete rewrite |
| Ingestion Source | ⚠️ Partially implemented | Need schema-aware ingestion | Add schema parsing |
| Frontend UI | ❌ Not started | Need dynamic filter components | To be built |
| GCS Schema Integration | ❌ Not implemented | Need schema fetching | To be built |

## 8. Recommended Next Steps

### Phase 1: Fix Core Infrastructure
1. Fix Docker images to properly include compiled PDL schemas
2. Correct the structured properties script for collection_metadata
3. Update ingestion source to properly parse asset tables

### Phase 2: Implement Asset Search
1. Create JSON query capability for asset properties
2. Implement relationship traversal in GraphQL
3. Build schema registry integration for GCS

### Phase 3: Build UI Components
1. Create session-level filter component
2. Build dynamic asset filter component
3. Implement schema-aware property selectors

## 9. Corrected File Updates Needed

### 9.1 `/metadata-ingestion/examples/robotics/create_structured_properties.py`
- Remove all made-up properties
- Add only collection_metadata properties
- Follow exact field names from data

### 9.2 `/metadata-ingestion/src/datahub/ingestion/source/robotics/robotics_session_source.py`
- Parse collection_metadata correctly
- Create proper asset entities with JSON properties
- Establish correct relationships

### 9.3 `/docker/robotics/Dockerfile.upgrade`
- Ensure jar includes compiled PDL schemas
- Verify entity registry path

## 10. Conclusion

The core misunderstanding was treating this as a generic metadata system rather than a schema-driven asset discovery platform. The correct approach requires:

1. **Schema awareness**: Each asset table has a specific Avro schema
2. **Relationship-based search**: Find sessions through their associated assets
3. **Dynamic UI**: Generate filters based on discovered schemas
4. **JSON storage**: Use DataHub's custom properties for flexible asset data

The system's power comes from traversing the graph relationships between sessions and their diverse, schema-validated assets, not from flat structured properties.