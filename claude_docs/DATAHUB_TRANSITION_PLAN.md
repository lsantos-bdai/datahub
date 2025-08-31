# DataHub Implementation Plan: Building Robotics Discovery Platform with Entity/Aspect Model

## Executive Summary

This document outlines a comprehensive strategy for implementing a robotics session discovery platform using DataHub's entity/aspect metadata model. The platform's core objective is to **find robotics sessions based on properties of assets associated with those sessions** - for example, "find all sessions using Spot robots with firmware > 4.1.1" or "find all sessions with props that have color='mauve'". This is a greenfield development approach where all data will be reingested fresh - there is no data migration or backwards compatibility requirement with existing systems.

## Table of Contents

1. [Current Architecture Analysis](#1-current-architecture-analysis)
2. [Target DataHub Architecture](#2-target-datahub-architecture)
3. [Custom Entity Design](#3-custom-entity-design)
4. [Aspect Modeling Strategy](#4-aspect-modeling-strategy)
5. [Data Ingestion Pipeline](#5-data-ingestion-pipeline)
6. [Lineage and Relationship Modeling](#6-lineage-and-relationship-modeling)
7. [Property Management Strategy](#7-property-management-strategy)
8. [GraphQL API Extensions](#8-graphql-api-extensions)
9. [UI/Frontend Development](#9-uifrontend-development)
10. [Correct Implementation Approach](#10-correct-implementation-approach)
11. [Implementation Roadmap](#11-implementation-roadmap)
12. [Technical Considerations](#12-technical-considerations)

---

## 1. Current Architecture Analysis

### Neo4j Data Model

The current system uses a graph database optimized for asset-based session discovery:

```
Nodes:
- Session: Collection points in time with collection_metadata properties
- Asset: Immutable snapshots within sessions (~1,400 assets) with schema-specific properties
- Entity: Persistent identities tracking objects across sessions
- Table: Schema containers with versioned Avro definitions (e.g., spot_db_v1, props_db_v1)
- Schema: Avro structure definitions from GCS
- Team/Tag: Organizational metadata

Relationships:
- (Asset)-[:IN_SESSION]->(Session) - Find sessions through asset properties
- (Entity)-[:HAS_SNAPSHOT]->(Asset) - Track object evolution
- (Asset)-[:FROM_TABLE]->(Table) - Link to schema definition
- (Asset)-[:REFERENCES]->(Asset) - Cross-references within session
- (Table)-[:HAS_SCHEMA_VERSION]->(Schema) - Schema versioning
```

### Key Design Patterns

1. **Schema-Driven Properties**: Each asset follows a specific Avro schema (e.g., SpotDB.avsc, PropsDB.avsc)
2. **Asset-Based Discovery**: Sessions are found through properties of their associated assets
3. **JSON Property Storage**: Asset properties stored as JSON to preserve schema flexibility
4. **Entity-Asset Separation**: Entities track objects across time, assets are immutable snapshots
5. **Schema Versioning**: Tables include version in name (e.g., `spot_db_v1`, `props_db_v1`)
6. **Collection Metadata**: Session-level properties from `collection_metadata_v*` schemas

### Data Sources

- **GCS Schemas**: `gs://schema-management-mle-sandbox-401920/bdai/ingestion/` - Avro schemas defining asset structures
- **BigQuery Tables**: `mle-sandbox-401920.data_platform` - Source data tables
- **JSON Sessions**: 50 files in `ingest_data/` directory containing session data with multiple asset tables
- **Asset Types**: Spot robots, props, cameras, robot tasks, and more - each with specific schemas

---

## 2. Target DataHub Architecture

### Core Transformation Mapping

| Neo4j Concept | DataHub Equivalent | Implementation |
|---------------|-------------------|----------------|
| Session Node | Custom Entity: `roboticSession` | Entity with session metadata aspects |
| Asset Node | Custom Entity: `roboticAsset` | Entity with JSON properties in customProperties |
| Entity Node | Custom Entity: `roboticEntity` | Tracks identity across sessions via lineage |
| Table Node | Custom Entity: `roboticTable` | Schema container with version management |
| Schema Node | SchemaMetadata Aspect | Attached to roboticTable entities |
| Relationships | Lineage + Aspects | UpstreamLineage and custom relationship aspects |

### DataHub Advantages vs Challenges for Asset Discovery

**Advantages:**
- **Search Infrastructure**: Elasticsearch-powered full-text and faceted search
- **Schema Management**: Strong schema validation through PDL
- **Lineage Visualization**: Native support for relationship traversal
- **API Ecosystem**: REST, GraphQL, Python SDK

**Challenges for Asset-Based Discovery:**
- **JSON Query Limitations**: DataHub lacks Neo4j's native JSON property querying
- **Complex Filtering**: No built-in support for deep property-based filtering
- **Dynamic Schemas**: Each asset type has different properties from Avro schemas
- **Cross-Table Queries**: Need custom resolvers for "find sessions with assets matching X"

---

## 3. Custom Entity Design

### Entity Definitions (PDL)

#### 3.1 RoboticSession Entity

```pdl
namespace com.robotic.metadata.key

@Aspect = { "name": "roboticSessionKey" }
record RoboticSessionKey {
  @Searchable = { "fieldType": "KEYWORD", "enableAutocomplete": false }
  sessionId: string
}
```

```pdl
namespace com.robotic.metadata.session

@Aspect = { "name": "roboticSessionInfo", "autoRender": true }
record RoboticSessionInfo {
  @Searchable = { "fieldType": "TEXT_PARTIAL", "enableAutocomplete": true }
  displayName: string

  @Searchable = { "fieldType": "KEYWORD" }
  dataset: string

  @Searchable = { "fieldType": "COUNT" }
  tablesFound: int

  // collection_metadata fields (these are the ONLY structured properties)
  @Searchable = { "fieldType": "COUNT" }
  totalEpisodes: optional int

  @Searchable = { "fieldType": "KEYWORD", "facetable": true }
  collector: optional string

  @Searchable = { "fieldType": "BOOLEAN" }
  isRawData: optional boolean

  @Searchable = { "fieldType": "BOOLEAN" }
  simData: optional boolean

  @Searchable = { "fieldType": "TEXT", "queryByDefault": true }
  taskModelName: optional string  // from task.model_name

  @Searchable = { "fieldType": "KEYWORD" }
  taskModelId: optional string    // from task.model_id

  @Searchable = { "fieldType": "TEXT", "facetable": true }
  locationModelName: optional string  // from location.model_name

  @Searchable = { "fieldType": "KEYWORD" }
  locationModelId: optional string    // from location.model_id

  @TimeseriesField = {}
  collectedAt: long

  // User-added metadata
  description: optional string

  customProperties: optional map[string, string]
}
```

#### 3.2 RoboticAsset Entity

```pdl
namespace com.robotic.metadata.key

@Aspect = { "name": "roboticAssetKey" }
record RoboticAssetKey {
  @Searchable = { "fieldType": "KEYWORD" }
  assetId: string
  
  @Searchable = { "fieldType": "KEYWORD" }
  sessionId: string
}
```

```pdl
namespace com.robotic.metadata.asset

@Aspect = { "name": "roboticAssetInfo", "autoRender": true }
record RoboticAssetInfo {
  @Searchable = { "fieldType": "TEXT_PARTIAL", "enableAutocomplete": true }
  name: string

  @Searchable = { "fieldType": "KEYWORD" }
  entityId: string

  @Searchable = { "fieldType": "KEYWORD", "facetable": true }
  tableName: string  // e.g., "spot_db_v1", "props_db_v1"

  @Searchable = { "fieldType": "KEYWORD" }
  tableBaseName: string  // e.g., "spot_db", "props_db"

  @Searchable = { "fieldType": "KEYWORD", "facetable": true }
  databaseName: optional string

  @TimeseriesField = {}
  capturedAt: long

  // CRITICAL: Store all schema-specific properties as JSON
  // Examples:
  // - Spot robot: {"firmware": "v4_1_1", "serial_number": 40750020, "wifi_ip": {...}}
  // - Props: {"color": ["mauve"], "material": ["Plastic"], "tags": [...]}
  // This JSON is queried to find sessions with specific asset properties
  properties: string

  @Relationship = {
    "/*": {
      "name": "ReferencesAsset",
      "entityTypes": ["roboticAsset"]
    }
  }
  assetReferences: optional array[Urn] = []
}
```

#### 3.3 RoboticEntity Entity

```pdl
namespace com.robotic.metadata.key

@Aspect = { "name": "roboticEntityKey" }
record RoboticEntityKey {
  @Searchable = { "fieldType": "KEYWORD", "enableAutocomplete": false }
  entityId: string
}
```

```pdl
namespace com.robotic.metadata.entity

@Aspect = { "name": "roboticEntityInfo", "autoRender": true }
record RoboticEntityInfo {
  @Searchable = { "fieldType": "TEXT_PARTIAL", "enableAutocomplete": true, "boostScore": 10.0 }
  canonicalName: string

  @Searchable = { "fieldType": "KEYWORD", "facetable": true }
  tableName: string

  @Searchable = { "fieldType": "COUNT" }
  totalSessions: int

  @Searchable = { "fieldType": "COUNT" }
  totalSnapshots: int

  @TimeseriesField = {}
  firstSeen: long

  @TimeseriesField = {}
  lastSeen: long

  // Track evolution across sessions
  @Relationship = {
    "/*": {
      "name": "HasSnapshot",
      "entityTypes": ["roboticAsset"]
    }
  }
  snapshots: array[Urn] = []
}
```

#### 3.4 RoboticTable Entity

```pdl
namespace com.robotic.metadata.key

@Aspect = { "name": "roboticTableKey" }
record RoboticTableKey {
  @Searchable = { "fieldType": "KEYWORD", "enableAutocomplete": true }
  tableName: string
}
```

```pdl
namespace com.robotic.metadata.table

@Aspect = { "name": "roboticTableInfo", "autoRender": true }
record RoboticTableInfo {
  @Searchable = { "fieldType": "TEXT_PARTIAL", "enableAutocomplete": true }
  displayName: string

  @Searchable = { "fieldType": "KEYWORD" }
  baseName: string

  @Searchable = { "fieldType": "KEYWORD" }
  currentVersion: string

  @Searchable = { "fieldType": "BOOLEAN" }
  hasSchema: boolean

  @TimeseriesField = {}
  lastUpdated: long

  // Reference to GCS location
  gcsPath: optional string

  // BigQuery table reference
  bigqueryTable: optional string
}
```

### Entity Registration

```yaml
# entity-registry.yml additions
entities:
  - name: roboticSession
    category: core
    keyAspect: roboticSessionKey
    aspects:
      - roboticSessionInfo
      - roboticSessionMetadata
      - ownership
      - globalTags
      - glossaryTerms
      - institutionalMemory
      - dataPlatformInstance
      - status
      - browsePaths
      - upstreamLineage
      - structuredProperties
      - customProperties

  - name: roboticAsset
    category: core
    keyAspect: roboticAssetKey
    aspects:
      - roboticAssetInfo
      - roboticAssetMetadata
      - upstreamLineage
      - browsePaths
      - structuredProperties
      - customProperties

  - name: roboticEntity
    category: core
    keyAspect: roboticEntityKey
    aspects:
      - roboticEntityInfo
      - roboticEntityEvolution
      - upstreamLineage
      - browsePaths
      - structuredProperties

  - name: roboticTable
    category: core
    keyAspect: roboticTableKey
    aspects:
      - roboticTableInfo
      - schemaMetadata
      - upstreamLineage
      - browsePaths
      - structuredProperties
```

---

## 4. Aspect Modeling Strategy

### Core Aspects Per Entity

#### Session Aspects
- **roboticSessionInfo**: Core metadata from collection_metadata (totalEpisodes, locationModelName, taskModelName, simData, collector, isRawData)
- **upstreamLineage**: Links to roboticTable entities used in session
- **customProperties**: Additional session-level metadata
- **structuredProperties**: ONLY for collection_metadata fields

#### Asset Aspects
- **roboticAssetInfo**: Asset identification with schema-specific JSON properties
- **upstreamLineage**: Links to entity, session, and table
- **customProperties**: Stores ALL schema-specific properties as JSON (firmware, color, serial_number, etc.)
- **Note**: NO structured properties for assets - all properties stored as JSON for flexible querying

#### Entity Aspects
- **roboticEntityInfo**: Identity and statistics
- **roboticEntityEvolution**: Tracks changes over time
- **upstreamLineage**: Links to all snapshots

#### Table Aspects
- **roboticTableInfo**: Version and schema information
- **schemaMetadata**: Full Avro schema definition
- **upstreamLineage**: Links to newer versions

### Custom Aspect Design Principles

1. **Searchability**: Mark fields with appropriate `@Searchable` annotations
2. **Relationships**: Use `@Relationship` for graph traversal
3. **Time Series**: Use `@TimeseriesField` for temporal data
4. **Auto-Rendering**: Enable `autoRender` for UI display
5. **JSON Storage**: Store complex nested data as JSON strings

---

## 5. Data Ingestion Pipeline

### 5.1 Three-Stage Ingestion Architecture

```python
class RoboticDataIngestion:
    def __init__(self):
        self.datahub_client = DataHubRestEmitter(...)
        self.schema_manager = SchemaManager()
        self.entity_resolver = EntityResolver()
        self.structured_props = StructuredPropertyRegistry()
    
    async def ingest_pipeline(self):
        # Stage 1: Schema Registration
        await self.ingest_schemas()
        
        # Stage 2: Session Processing
        await self.ingest_sessions()
        
        # Stage 3: Asset Creation
        await self.create_assets()
        
        # Stage 4: Relationship Building
        await self.build_relationships()
```

### 5.2 Schema Ingestion

```python
async def ingest_schemas(self):
    """Fetch Avro schemas from GCS and create roboticTable entities"""
    
    # Fetch from gs://schema-management-mle-sandbox-401920/bdai/ingestion/
    schemas = await self.schema_manager.fetch_all_schemas()
    
    for schema_name, schema_data in schemas.items():
        # Examples: SpotDB.avsc, PropsDB.avsc, RobotTasksDatabase.avsc
        table_urn = f"urn:li:roboticTable:{schema_name}"
        
        # NO structured properties for asset fields!
        # Asset properties will be stored as JSON and queried dynamically
        
        # Emit table entity with Avro schema
        mcp = MetadataChangeProposalWrapper(
            entityUrn=table_urn,
            aspect=RoboticTableInfo(
                displayName=schema_name,
                baseName=self.get_base_name(schema_name),  # e.g., "spot_db"
                currentVersion=self.get_version(schema_name),  # e.g., "v1"
                hasSchema=True,
                gcsPath=f"gs://schema-management-mle-sandbox-401920/bdai/ingestion/{schema_name}.avsc",
                bigqueryTable=schema_data.bq_table
            )
        )
        self.datahub_client.emit_mcp(mcp)
        
        # Attach Avro schema metadata for reference
        schema_mcp = MetadataChangeProposalWrapper(
            entityUrn=table_urn,
            aspect=SchemaMetadata(
                schemaName=schema_name,
                platform="urn:li:dataPlatform:robotics",
                version=schema_data.version,
                fields=self.parse_avro_schema(schema_data.avro_content)
            )
        )
        self.datahub_client.emit_mcp(schema_mcp)
```

### 5.3 Session Ingestion

```python
async def ingest_sessions(self):
    """Process JSON session files"""
    
    session_files = glob.glob("ingest_data/*.json")
    
    for session_file in session_files:
        with open(session_file) as f:
            session_data = json.load(f)
        
        session_urn = f"urn:li:roboticSession:{session_data['session_id']}"
        
        # Create session entity
        session_info = RoboticSessionInfo(
            displayName=f"Session {session_data['session_id'][:8]}",
            dataset=session_data.get('dataset'),
            tablesFound=session_data.get('tables_found', 0),
            totalEpisodes=session_data.get('total_episodes'),
            collector=session_data.get('collector'),
            isRawData=session_data.get('is_raw_data'),
            simData=session_data.get('sim_data'),
            taskName=session_data.get('task_name'),
            taskId=session_data.get('task_id'),
            locationName=session_data.get('location_name'),
            locationId=session_data.get('location_id'),
            collectedAt=int(time.time() * 1000),
            customProperties=self.extract_custom_props(session_data)
        )
        
        mcp = MetadataChangeProposalWrapper(
            entityUrn=session_urn,
            aspect=session_info
        )
        self.datahub_client.emit_mcp(mcp)
        
        # Process assets in session
        await self.process_session_assets(session_data, session_urn)
```

### 5.4 Asset Processing

```python
async def process_session_assets(self, session_data, session_urn):
    """Create asset entities from session data"""
    
    for table_name, records in session_data.get('results', {}).items():
        table_urn = f"urn:li:roboticTable:{table_name}"
        
        for record in records:
            # Resolve entity (persistent identity)
            entity_id = self.entity_resolver.resolve(
                table_name=table_name,
                asset_name=record.get('name'),
                asset_data=record
            )
            entity_urn = f"urn:li:roboticEntity:{entity_id}"
            
            # Create asset (snapshot)
            asset_id = f"{record['id']}_{session_data['session_id']}"
            asset_urn = f"urn:li:roboticAsset:{asset_id}"
            
            # Extract properties excluding system fields
            properties = {
                k: v for k, v in record.items()
                if not self.is_system_field(k)
            }
            
            # Find references to other assets
            references = self.extract_references(record)
            reference_urns = [
                f"urn:li:roboticAsset:{ref}_{session_data['session_id']}"
                for ref in references
            ]
            
            # Create asset entity
            asset_info = RoboticAssetInfo(
                name=record.get('name', 'Unnamed'),
                entityId=entity_id,
                tableName=table_name,
                tableBaseName=self.get_base_name(table_name),
                databaseName=record.get('database_name'),
                capturedAt=int(time.time() * 1000),
                properties=json.dumps(properties),
                assetReferences=reference_urns
            )
            
            mcp = MetadataChangeProposalWrapper(
                entityUrn=asset_urn,
                aspect=asset_info
            )
            self.datahub_client.emit_mcp(mcp)
            
            # Create lineage
            await self.create_asset_lineage(
                asset_urn, entity_urn, session_urn, table_urn
            )
```

### 5.5 Lineage Creation

```python
async def create_asset_lineage(self, asset_urn, entity_urn, session_urn, table_urn):
    """Build lineage relationships"""
    
    # Asset → Entity → Session → Table
    lineage = UpstreamLineage(
        upstreams=[
            Upstream(
                dataset=entity_urn,
                type=DatasetLineageType.TRANSFORMED,
                auditStamp=AuditStamp(
                    time=int(time.time() * 1000),
                    actor="urn:li:corpuser:ingestion"
                )
            )
        ]
    )
    
    mcp = MetadataChangeProposalWrapper(
        entityUrn=asset_urn,
        aspect=lineage
    )
    self.datahub_client.emit_mcp(mcp)
    
    # Similar for entity→session and session→table
```

---

## 6. Lineage and Relationship Modeling

### 6.1 Lineage Hierarchy

```
roboticTable (Schema Definition)
    ↑ upstream
roboticSession (Collection Point)
    ↑ upstream
roboticEntity (Persistent Identity)
    ↑ upstream
roboticAsset (Snapshot)
    ↔ references (other assets)
```

### 6.2 Relationship Types

| Relationship | Implementation | Purpose |
|--------------|---------------|---------|
| Asset → Entity | UpstreamLineage | Track which entity an asset represents |
| Entity → Session | UpstreamLineage | Show which sessions contain entity |
| Session → Table | UpstreamLineage | Link sessions to table schemas |
| Asset → Asset | Custom aspect with URN array | Cross-references within session |
| Table → Table | UpstreamLineage | Schema version evolution |

### 6.3 Cross-Reference Handling

```python
@Aspect = { "name": "assetCrossReferences" }
record AssetCrossReferences {
  references: array[
    record AssetReference {
      targetUrn: Urn
      fieldName: string
      referenceType: enum ReferenceType {
        RELATED_TO
        DEPENDS_ON
        CHILD_OF
        PARENT_OF
      }
    }
  ]
}
```

---

## 7. Property Management Strategy

### 7.1 Structured Properties (ONLY for collection_metadata)

Create structured properties ONLY for collection_metadata fields, NOT for asset properties:

```python
class StructuredPropertyManager:
    def register_collection_metadata_properties(self):
        """Register structured properties ONLY for collection_metadata fields"""
        
        # These are the ONLY structured properties we create
        collection_properties = [
            {
                "urn": "urn:li:structuredProperty:io.robotics.totalEpisodes",
                "type": "NUMBER",
                "entityTypes": ["roboticSession"],
                "displayName": "Total Episodes",
                "description": "Number of episodes in the session"
            },
            {
                "urn": "urn:li:structuredProperty:io.robotics.locationModelName",
                "type": "STRING",
                "entityTypes": ["roboticSession"],
                "displayName": "Location",
                "description": "Physical location where session was recorded"
            },
            {
                "urn": "urn:li:structuredProperty:io.robotics.taskModelName",
                "type": "STRING",
                "entityTypes": ["roboticSession"],
                "displayName": "Task",
                "description": "Task being performed in the session"
            },
            {
                "urn": "urn:li:structuredProperty:io.robotics.simData",
                "type": "BOOLEAN",
                "entityTypes": ["roboticSession"],
                "displayName": "Simulated Data",
                "description": "Whether this is simulated data"
            },
            {
                "urn": "urn:li:structuredProperty:io.robotics.collector",
                "type": "STRING",
                "entityTypes": ["roboticSession"],
                "displayName": "Collector",
                "description": "User who collected the data"
            },
            {
                "urn": "urn:li:structuredProperty:io.robotics.isRawData",
                "type": "BOOLEAN",
                "entityTypes": ["roboticSession"],
                "displayName": "Raw Data",
                "description": "Whether this is raw unprocessed data"
            }
        ]
        
        for prop in collection_properties:
            self.datahub_client.emit_structured_property(prop)
```

### 7.2 Asset Properties as JSON (Schema-Driven)

Store ALL asset properties as JSON for flexible schema-driven querying:

```python
def extract_asset_properties(self, record, table_name):
    """Extract ALL asset properties as JSON based on Avro schema"""
    
    # Examples of asset properties by table:
    # spot_db_v1: {"firmware": "v4_1_1", "serial_number": 40750020, "wifi_ip": {...}}
    # props_db_v1: {"color": ["mauve"], "material": ["Plastic"], "tags": [...]}
    # robot_tasks_database_v1: {"gripper_uni_or_bi": ["Bimanual"], ...}
    
    properties = {}
    for key, value in record.items():
        if not self.is_system_field(key):  # Exclude id, database_id, etc.
            properties[key] = value
    
    # Store as JSON string in asset's customProperties
    return json.dumps(properties)

# CRITICAL: This JSON will be queried to find sessions
# Example query: "Find sessions with Spot robots having firmware='v4_1_1'"
# This requires custom GraphQL resolvers to parse and filter JSON
```

### 7.3 Property Storage Strategy

| Property Type | Storage Method | Use Case | Example |
|---------------|---------------|----------|----------|
| Collection Metadata | Structured Properties | Session-level filtering | totalEpisodes, collector, simData |
| Asset Properties | JSON in customProperties | Schema-driven discovery | firmware, color, serial_number |
| Entity References | Relationship Aspects | Graph traversal | Asset → Entity → Session |
| Schema Definitions | SchemaMetadata Aspect | Understanding asset structure | Avro schemas from GCS |

---

## 8. GraphQL API Extensions

### 8.1 Custom Resolvers for Asset-Based Discovery

```graphql
extend type Query {
  # Core discovery query: Find sessions through asset properties
  findSessionsByAssetProperties(
    assetFilters: [AssetPropertyFilter!]!
    sessionFilters: SessionFilter
    limit: Int = 100
  ): RoboticSessionConnection!
  
  # Example usage:
  # findSessionsByAssetProperties(
  #   assetFilters: [
  #     { tableName: "spot_db_v1", property: "firmware", value: "v4_1_1" },
  #     { tableName: "props_db_v1", property: "color", value: "mauve" }
  #   ]
  # )
  
  # Session queries with collection_metadata filters
  roboticSessions(
    totalEpisodes: IntRange
    collector: String
    simData: Boolean
    locationModelName: String
    taskModelName: String
    limit: Int = 100
  ): RoboticSessionConnection!
  
  # Asset property discovery
  discoverAssetProperties(
    tableName: String!
  ): AssetPropertySchema!
  
  # Property value aggregation for UI filters
  getPropertyValues(
    tableName: String!
    propertyPath: String!
  ): PropertyValueAggregation!
  
  # Generate BigQuery SQL from filters
  generateBigQuerySQL(
    assetFilters: [AssetPropertyFilter!]!
    sessionFilters: SessionFilter
  ): GeneratedQuery!
}

input AssetPropertyFilter {
  tableName: String!  # e.g., "spot_db_v1"
  property: String!   # JSON path e.g., "firmware" or "wifi_ip.text"
  operator: FilterOperator!
  value: JSON!
}
```

### 8.2 Custom Types

```graphql
type RoboticSession {
  urn: String!
  sessionId: String!
  info: RoboticSessionInfo!
  metadata: RoboticSessionMetadata
  assets: RoboticAssetConnection!
  tables: [RoboticTable!]!
  lineage: EntityLineage!
}

type RoboticAsset {
  urn: String!
  assetId: String!
  info: RoboticAssetInfo!
  properties: JSON!
  entity: RoboticEntity!
  session: RoboticSession!
  references: [RoboticAsset!]!
}

type RoboticEntity {
  urn: String!
  entityId: String!
  info: RoboticEntityInfo!
  snapshots: [RoboticAsset!]!
  evolution: [EntitySnapshot!]!
}
```

### 8.3 Asset Property Query Implementation

```python
class RoboticGraphQLResolver:
    def find_sessions_by_asset_properties(self, info, asset_filters, session_filters=None, limit=100):
        """Find sessions through asset property matching"""
        
        # CRITICAL: This is the core discovery pattern
        # Users want: "Find sessions with Spot robots having firmware v4_1_1"
        
        matching_sessions = set()
        
        for filter in asset_filters:
            # 1. Search for assets with matching properties
            asset_query = {
                "entity": "roboticAsset",
                "filters": [
                    {"field": "tableName", "value": filter.tableName}
                ]
            }
            
            assets = self.datahub_client.search(asset_query)
            
            # 2. Parse JSON properties and filter
            for asset in assets:
                properties = json.loads(asset.customProperties.get('properties', '{}'))
                if self.match_json_property(properties, filter.property, filter.value, filter.operator):
                    # 3. Traverse to parent session via lineage
                    session_urn = self.get_parent_session(asset.urn)
                    if session_urn:
                        matching_sessions.add(session_urn)
        
        # 4. Apply session-level filters (collection_metadata)
        if session_filters:
            matching_sessions = self.apply_session_filters(matching_sessions, session_filters)
        
        # 5. Return paginated results
        return self.paginate_sessions(list(matching_sessions), limit)
    
    def match_json_property(self, properties, path, value, operator):
        """Match JSON property using dot notation path"""
        # Handle paths like "wifi_ip.text" or simple "firmware"
        # Support operators: EQUALS, CONTAINS, GREATER_THAN, etc.
        pass
```

---

## 9. UI/Frontend Development

### 9.1 Component Mapping Strategy

| Current Component | DataHub Equivalent | Customization Needed |
|------------------|-------------------|---------------------|
| SessionList | EntityBrowseList | Custom renderer for sessions |
| AssetDiscovery | SearchBar + Filters | Custom filter components |
| DynamicFilters | StructuredPropertyFilters | Map to structured properties |
| FilterExplorer | FacetFilterSidebar | Custom facet configuration |
| QueryPreview | Custom Component | New SQL preview component |
| SessionDetailPanel | EntityProfile | Custom tabs and sections |
| TableDetailPanel | EntityProfile | Schema visualization |

### 9.2 Custom Entity Renderers

```typescript
// EntityRegistry configuration
export const roboticEntityRegistry: EntityRegistry = {
  roboticSession: {
    type: 'roboticSession',
    icon: 'database',
    displayName: 'Robotic Session',
    collectionName: 'Robotic Sessions',
    
    renderProfile: (urn: string) => <RoboticSessionProfile urn={urn} />,
    renderPreview: (urn: string) => <RoboticSessionPreview urn={urn} />,
    renderSearchResult: (data: any) => <RoboticSessionSearchResult {...data} />,
    
    tabs: [
      { name: 'Overview', component: SessionOverviewTab },
      { name: 'Assets', component: SessionAssetsTab },
      { name: 'Lineage', component: SessionLineageTab },
      { name: 'Properties', component: SessionPropertiesTab }
    ],
    
    sidebarSections: [
      { component: SessionMetadataSection },
      { component: SessionTagsSection },
      { component: SessionStatsSection }
    ]
  }
}
```

### 9.3 Custom React Components

```typescript
// Custom session profile component
export const RoboticSessionProfile: React.FC<{ urn: string }> = ({ urn }) => {
  const { data, loading } = useGetRoboticSession(urn);
  
  if (loading) return <Spinner />;
  
  return (
    <EntityProfile>
      <EntityHeader
        entityType="roboticSession"
        entityData={data}
        titleRenderer={() => `Session ${data.sessionId.slice(0, 8)}`}
        subTitleRenderer={() => `${data.tablesFound} tables • ${data.totalEpisodes} episodes`}
      />
      
      <EntityTabs tabs={roboticEntityRegistry.roboticSession.tabs} />
      
      <EntitySidebar sections={roboticEntityRegistry.roboticSession.sidebarSections} />
    </EntityProfile>
  );
};
```

### 9.4 Filter Components

```typescript
// Dynamic filter component adapter
export const RoboticFilterPanel: React.FC = () => {
  const { structuredProperties } = useGetStructuredProperties({
    entityTypes: ['roboticAsset', 'roboticSession']
  });
  
  return (
    <FilterSidebar>
      {structuredProperties.map(prop => (
        <StructuredPropertyFilter
          key={prop.urn}
          property={prop}
          onFilterChange={handleFilterChange}
        />
      ))}
      
      <CustomFilters>
        <DateRangeFilter field="collectedAt" />
        <LocationFilter field="locationName" />
        <TaskFilter field="taskName" />
      </CustomFilters>
    </FilterSidebar>
  );
};
```

### 9.5 BigQuery SQL Generator

```typescript
// SQL generation component
export const BigQuerySQLGenerator: React.FC = () => {
  const { filters, selectedTables } = useFilterContext();
  const [generatedSQL, setGeneratedSQL] = useState('');
  
  const generateSQL = useCallback(() => {
    const query = buildBigQuerySQL({
      tables: selectedTables,
      filters: filters,
      joins: determineOptimalJoins(selectedTables),
      projections: getKeyFields(selectedTables)
    });
    
    setGeneratedSQL(query);
  }, [filters, selectedTables]);
  
  return (
    <SQLPreviewPanel>
      <Button onClick={generateSQL}>Generate BigQuery SQL</Button>
      <CodeBlock language="sql">{generatedSQL}</CodeBlock>
      <CopyButton text={generatedSQL} />
    </SQLPreviewPanel>
  );
};
```

---

## 10. Correct Implementation Approach

### Understanding the Core Requirement

The system's primary purpose is **asset-based session discovery**, not generic metadata management:

```
User Query: "Find all sessions with Spot robots having firmware v4_1_1 AND props with color='mauve'"
                ↓
1. Query spot_db_v1 assets for firmware="v4_1_1"
2. Query props_db_v1 assets for color="mauve"
3. Find sessions containing BOTH types of matching assets
4. Return session list with metadata
```

### Structured Properties Strategy (CORRECTED)

**ONLY create structured properties for collection_metadata fields:**

```python
# CORRECT - These are the ONLY structured properties
structured_properties = [
    "io.robotics.totalEpisodes",      # from collection_metadata
    "io.robotics.locationModelName",   # from collection_metadata
    "io.robotics.taskModelName",       # from collection_metadata
    "io.robotics.simData",            # from collection_metadata
    "io.robotics.collector",          # from collection_metadata
    "io.robotics.isRawData"           # from collection_metadata
]

# INCORRECT - Do NOT create these
# ✗ io.robotics.robotType
# ✗ io.robotics.taskType
# ✗ io.robotics.skillCategory
# ✗ io.robotics.environmentType
```

### Asset Properties Handling

**ALL asset properties stored as JSON based on their Avro schemas:**

```python
# Example: Spot robot asset
asset.customProperties = {
    "properties": json.dumps({
        "firmware": "v4_1_1",
        "serial_number": 40750020,
        "wifi_ip": {"text": "10.17.30.67"},
        "mac_address": {"text": "00:30:1a:39:ed:91"},
        "locations": [{"name": "7th_floor_spot_lab_pen_6/7"}]
    })
}

# Example: Props asset
asset.customProperties = {
    "properties": json.dumps({
        "color": ["mauve", "teal"],
        "material": ["Plastic"],
        "tags": ["capture", "mug"],
        "owner_s": ["EngOps"]
    })
}
```

### Critical Custom Resolver

The entire system depends on this custom GraphQL resolver:

```python
def findSessionsByAssetProperties(asset_filters):
    """
    Core discovery function - MUST be optimized
    """
    # This is where DataHub differs most from Neo4j
    # Neo4j: Single Cypher query with JSON matching
    # DataHub: Multi-step process with custom logic
    
    sessions = set()
    for filter in asset_filters:
        # Step 1: Get all assets of this table type
        assets = search_by_table(filter.table_name)
        
        # Step 2: Parse and filter by JSON properties
        matching = parse_and_filter_json(assets, filter)
        
        # Step 3: Traverse to sessions
        for asset in matching:
            session = traverse_to_session(asset)
            sessions.add(session)
    
    return intersect_results_by_filter_logic(sessions)
```

---

## 11. Implementation Roadmap

### Phase 1: Foundation (Week 1-2)

#### Tasks
- [ ] Create PDL schema definitions for 4 custom entities (roboticSession, roboticAsset, roboticEntity, roboticTable)
- [ ] Register entities in entity-registry.yml
- [ ] Build and deploy metadata models
- [ ] Setup development environment with DataHub
- [ ] Create structured properties for collection_metadata fields ONLY
- [ ] Implement Avro schema fetching from GCS

#### Deliverables
- Working PDL models compiled and deployed
- Entity registration complete
- Collection_metadata structured properties registered (6 properties)
- GCS schema fetching operational

### Phase 2: Data Ingestion (Week 2-3)

#### Tasks
- [ ] Parse Avro schemas to understand asset structures
- [ ] Implement session ingestion with collection_metadata extraction
- [ ] Create asset ingestion storing ALL properties as JSON
- [ ] Build lineage: Asset → Entity → Session → Table
- [ ] Implement cross-reference resolution within sessions
- [ ] Add schema validation for asset properties

#### Deliverables
- Schema-aware ingestion pipeline operational
- All 50 sessions ingested with correct collection_metadata
- ~1,400 assets with JSON properties from schemas
- Proper relationship graph for discovery

### Phase 3: Critical API Development (Week 3-4)

#### Tasks
- [ ] Implement findSessionsByAssetProperties resolver (CRITICAL)
- [ ] Create JSON property matching logic for asset filtering
- [ ] Build lineage traversal from assets to sessions
- [ ] Add property discovery endpoints for each table
- [ ] Implement BigQuery SQL generation from asset filters
- [ ] Add caching for JSON parsing and property extraction

#### Deliverables
- Asset-based session discovery working
- JSON property queries operational
- Dynamic schema discovery APIs
- SQL generation for cross-table queries

### Phase 4: Frontend for Asset Discovery (Week 4-6)

#### Tasks
- [ ] Create dynamic filter components based on table schemas
- [ ] Build session discovery UI with asset property filters
- [ ] Implement collection_metadata filters (episodes, location, task)
- [ ] Add schema-aware property selectors per table
- [ ] Create "Find sessions by asset properties" interface
- [ ] Add BigQuery SQL preview and export
- [ ] Port existing Neo4j UI patterns

#### Deliverables
- Dynamic asset property filters per table
- Session discovery through asset properties
- Schema-driven UI components
- SQL generation and export

### Phase 5: Testing & Validation (Week 6-7)

#### Tasks
- [ ] Data validation (completeness, accuracy)
- [ ] Performance testing (search, filters, lineage)
- [ ] User acceptance testing
- [ ] Documentation creation
- [ ] Training materials preparation
- [ ] Bug fixes and optimizations

#### Deliverables
- Test reports
- Performance benchmarks
- User feedback incorporated
- Documentation complete

---

## 12. Technical Considerations

### 12.1 Critical Implementation Challenges

#### JSON Property Querying Challenge
**Problem**: DataHub's Elasticsearch doesn't natively support complex JSON queries like Neo4j
**Solution**: 
- Implement custom GraphQL resolvers that parse JSON
- Consider secondary index in PostgreSQL with JSONB columns for complex queries
- Cache parsed JSON properties for frequently accessed assets
- Potentially maintain a denormalized view for common filter patterns

#### Asset-to-Session Discovery Pattern
**Challenge**: Finding sessions through asset properties requires multi-hop traversal
**Approach**:
```python
# Pattern: Asset (with properties) → Entity → Session
1. Query assets by table name
2. Parse JSON properties and filter
3. Traverse lineage to find parent sessions
4. Aggregate and deduplicate sessions
```

#### Schema Management from GCS
**Challenge**: Dynamic schema loading and version management
**Solution**:
- Cache schemas locally with TTL
- Build schema registry service
- Version schemas with semantic versioning
- Handle schema evolution gracefully

### 12.2 Architecture Trade-offs vs Neo4j

| Aspect | Neo4j (Current) | DataHub | Impact |
|--------|-----------------|---------|--------|
| JSON Queries | Native Cypher support | Custom resolvers needed | Higher complexity |
| Property Filtering | Direct property access | JSON parsing required | Performance overhead |
| Cross-references | Simple graph traversal | Lineage API traversal | Different patterns |
| Schema Flexibility | Dynamic properties | PDL validation | More rigid but safer |
| Discovery Pattern | Graph pattern matching | Search + traversal | Two-step process |

**Key Decision**: Accept these trade-offs for DataHub's benefits (governance, search, enterprise features) but implement custom solutions for asset discovery

### 12.3 Security & Governance

#### Access Control
```python
# Define policies for custom entities
policies = [
    {
        "type": "METADATA_POLICY",
        "name": "Robotic Data Viewers",
        "resources": ["urn:li:roboticSession:*", "urn:li:roboticAsset:*"],
        "privileges": ["VIEW_ENTITY", "VIEW_ENTITY_LINEAGE"],
        "actors": {"groups": ["robotic-data-viewers"]}
    },
    {
        "type": "METADATA_POLICY", 
        "name": "Robotic Data Editors",
        "resources": ["urn:li:roboticSession:*"],
        "privileges": ["EDIT_ENTITY", "EDIT_ENTITY_TAGS"],
        "actors": {"groups": ["robotic-data-editors"]}
    }
]
```

#### Data Classification
- Mark sensitive fields with classification tags
- Implement PII detection for custom properties
- Add data retention policies
- Enable audit logging for all changes

### 12.4 Monitoring & Observability

#### Key Metrics
- Ingestion success rate and latency
- Search query performance (p50, p95, p99)
- Entity count and growth rate
- User engagement metrics
- Error rates and types

#### Monitoring Stack
```yaml
monitoring:
  metrics:
    - prometheus
    - grafana
  logging:
    - elasticsearch
    - kibana
  tracing:
    - jaeger
  alerting:
    - pagerduty
    - slack
```

### 12.5 Critical Risks for Asset Discovery

| Risk | Probability | Impact | Mitigation |
|------|------------|--------|------------|
| JSON query performance issues | High | High | Implement caching, consider JSONB in PostgreSQL |
| Complex filter combinations fail | Medium | High | Extensive testing with real queries |
| Schema mismatch with GCS | Medium | High | Validation pipeline, schema registry |
| Asset-session traversal timeout | Medium | Medium | Query optimization, result limiting |
| Loss of Neo4j query capabilities | High | Medium | Document workarounds, custom resolvers |

**Critical Success Factor**: The custom GraphQL resolver for `findSessionsByAssetProperties` MUST perform well

---

## Conclusion

This implementation plan addresses the fundamental requirement: **finding robotics sessions based on properties of their associated assets**. The key realization is that this is NOT a generic metadata platform but a schema-driven asset discovery system.

### Critical Success Factors

1. **Correct Structured Properties**: ONLY create properties for collection_metadata fields (6 total)
2. **JSON Property Storage**: Store ALL asset properties as JSON from Avro schemas
3. **Custom Discovery Resolver**: The `findSessionsByAssetProperties` resolver is CRITICAL
4. **Schema Integration**: Must properly fetch and parse Avro schemas from GCS
5. **Performance Optimization**: JSON parsing and traversal must be fast

### Why DataHub is Challenging for This Use Case

DataHub's entity/aspect model wasn't designed for complex JSON property queries across related entities. The Neo4j implementation with Cypher provides more natural support for this pattern. However, DataHub can work with custom engineering:

- **Required**: Custom GraphQL resolvers for asset property discovery
- **Required**: JSON parsing and filtering logic
- **Required**: Efficient traversal from assets to sessions
- **Optional**: Secondary PostgreSQL JSONB index for complex queries
- **Optional**: Caching layer for frequently accessed properties

### Recommended Approach

1. **Acknowledge the Complexity**: This is not a straightforward DataHub use case
2. **Build Custom Solutions**: Invest in robust custom resolvers and caching
3. **Consider Hybrid Architecture**: Keep critical discovery queries in a specialized service
4. **Test Performance Early**: Validate that asset discovery performs acceptably
5. **Have a Fallback Plan**: Be prepared to maintain Neo4j for complex queries if needed

### Final Assessment

The implementation is **technically feasible but requires significant custom development** for the asset-based discovery pattern. Since this is a greenfield development with fresh data ingestion each time, there are no migration complexities to consider. The value proposition depends on whether DataHub's governance and enterprise features justify the custom development required for asset-based discovery.

**Key Decision Point**: If asset property discovery is the PRIMARY use case, consider whether DataHub is the right tool, or if a hybrid approach (DataHub for catalog + Neo4j for discovery) might be more appropriate.