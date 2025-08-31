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

### Key Clarifications on Custom Entities and Structured Properties

**Important Finding**: Custom entities in DataHub CAN support structured properties. This was confirmed through extensive research:

1. **Structured Properties Work with Custom Entities**: The `structuredProperties` aspect can be attached to any entity type defined in entity-registry.yml, including custom entities.

2. **Why We Got Errors**: The error "urn:li:entityType:roboticSession is invalid" occurred because:
   - We tried to create structured properties targeting entities that didn't exist yet
   - Custom entities must be registered in DataHub BEFORE creating structured properties for them
   - This is a deployment order issue, not a fundamental limitation

3. **Correct Approach**: 
   - Use custom entities (roboticSession, roboticAsset, etc.) as originally planned
   - Attach the `structuredProperties` aspect to them in entity-registry.yml
   - Deploy custom entities first, then create structured properties

4. **No Need for Dataset Workaround**: We don't need to map roboticSession to dataset entities as a workaround. Custom entities are the right approach.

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
# IMPORTANT: The structuredProperties aspect CAN be attached to custom entities!
# This was confirmed through research - DataHub supports structured properties on any entity type.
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
      - structuredProperties  # ✓ Custom entities support this!
      - customProperties

  - name: roboticAsset
    category: core
    keyAspect: roboticAssetKey
    aspects:
      - roboticAssetInfo
      - roboticAssetMetadata
      - upstreamLineage
      - browsePaths
      - structuredProperties  # ✓ Custom entities support this!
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

### 5.2 Schema Ingestion (UPDATED IMPLEMENTATION)

```python
import json
from google.cloud import storage
from datahub.metadata.schema_classes import (
    SchemaMetadataClass,
    SchemaFieldClass,
    SchemaFieldDataTypeClass,
    StringTypeClass,
    NumberTypeClass,
    BooleanTypeClass,
    ArrayTypeClass,
)

class SchemaIngestionSource:
    """Ingest Avro schemas from GCS and create roboticTable entities with searchable metadata."""
    
    def __init__(self, config: GCSSchemaSourceConfig):
        self.config = config
        self.storage_client = storage.Client(project=config.project_id)
        self.bucket = self.storage_client.bucket(config.gcs_bucket)
        self.datahub_client = DataHubRestEmitter(gms_server=config.gms_server)
        
    async def ingest_schemas(self):
        """Fetch Avro schemas from GCS and create roboticTable entities."""
        
        # List all .avsc files in the bucket
        blobs = self.bucket.list_blobs(prefix=self.config.gcs_path_prefix)
        
        for blob in blobs:
            if blob.name.endswith('.avsc'):
                # Download and parse Avro schema
                schema_content = blob.download_as_text()
                avro_schema = json.loads(schema_content)
                
                # Extract table name from file (e.g., SpotDB.avsc -> spot_db_v1)
                schema_name = blob.name.split('/')[-1].replace('.avsc', '')
                table_name = self.convert_to_table_name(schema_name)  # SpotDB -> spot_db_v1
                table_urn = f"urn:li:roboticTable:{table_name}"
                
                # Create RoboticTableInfo aspect
                table_info = RoboticTableInfo(
                    displayName=table_name,
                    baseName=table_name.rsplit('_v', 1)[0],  # spot_db_v1 -> spot_db
                    currentVersion=table_name.split('_v')[-1] if '_v' in table_name else '1',
                    hasSchema=True,
                    gcsPath=f"gs://{self.config.gcs_bucket}/{blob.name}",
                    lastUpdated=int(time.time() * 1000),
                    bigqueryTable=f"{self.config.project_id}.data_platform.{table_name}"
                )
                
                # Emit table entity
                self.datahub_client.emit_mcp(
                    MetadataChangeProposalWrapper(
                        entityUrn=table_urn,
                        aspect=table_info
                    )
                )
                
                # Parse Avro schema to create SchemaMetadata
                schema_fields = self.parse_avro_to_schema_fields(avro_schema)
                
                # Create SchemaMetadata aspect with field definitions
                schema_metadata = SchemaMetadataClass(
                    schemaName=table_name,
                    platform="urn:li:dataPlatform:robotics",
                    version=0,
                    hash="",
                    platformSchema=SchemaMetadataClass.PlatformSchema(
                        documentSchema=json.dumps(avro_schema)  # Store original Avro
                    ),
                    fields=schema_fields,
                    primaryKeys=[],
                    foreignKeys=None,
                )
                
                # Emit schema metadata
                self.datahub_client.emit_mcp(
                    MetadataChangeProposalWrapper(
                        entityUrn=table_urn,
                        aspect=schema_metadata
                    )
                )
                
                log.info(f"Ingested schema for table: {table_name}")
                
    def parse_avro_to_schema_fields(self, avro_schema: dict) -> List[SchemaFieldClass]:
        """Convert Avro schema to DataHub SchemaField objects."""
        fields = []
        
        if 'fields' in avro_schema:
            for idx, field in enumerate(avro_schema['fields']):
                # Map Avro types to DataHub types
                field_type = self.map_avro_type_to_datahub(field['type'])
                
                schema_field = SchemaFieldClass(
                    fieldPath=field['name'],
                    type=field_type,
                    nativeDataType=str(field['type']),
                    nullable=self.is_nullable(field['type']),
                    description=field.get('doc', ''),
                    isPartOfKey=False,
                    recursive=False,
                )
                fields.append(schema_field)
                
        return fields
        
    def map_avro_type_to_datahub(self, avro_type) -> SchemaFieldDataTypeClass:
        """Map Avro types to DataHub schema types for UI generation."""
        if isinstance(avro_type, list):
            # Union type (nullable) - get the non-null type
            non_null_types = [t for t in avro_type if t != 'null']
            if non_null_types:
                avro_type = non_null_types[0]
                
        if isinstance(avro_type, dict):
            if avro_type.get('type') == 'array':
                return SchemaFieldDataTypeClass(type=ArrayTypeClass())
            elif avro_type.get('type') == 'enum':
                # Store enum values in description for UI
                return SchemaFieldDataTypeClass(
                    type=StringTypeClass(),
                )
            elif avro_type.get('type') == 'record':
                return SchemaFieldDataTypeClass(type=RecordTypeClass())
                
        # Simple types
        type_mapping = {
            'string': StringTypeClass(),
            'int': NumberTypeClass(),
            'long': NumberTypeClass(),
            'float': NumberTypeClass(),
            'double': NumberTypeClass(),
            'boolean': BooleanTypeClass(),
        }
        
        return SchemaFieldDataTypeClass(
            type=type_mapping.get(avro_type, StringTypeClass())
        )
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

### 5.4 Asset Processing (WITH PROPERTY FLATTENING)

```python
async def process_session_assets(self, session_data, session_urn):
    """Create asset entities with flattened properties for search."""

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

            # CRITICAL: Flatten properties for Elasticsearch searching
            flattened_properties = self.flatten_properties_for_search(properties)
            
            # Store both formats in customProperties
            custom_properties = {
                **flattened_properties,  # Flattened key=value pairs
                "_original_json": json.dumps(properties)  # Preserve original
            }

            # Find references to other assets
            references = self.extract_references(record)
            reference_urns = [
                f"urn:li:roboticAsset:{ref}_{session_data['session_id']}"
                for ref in references
            ]

            # Create asset entity with JSON properties
            asset_info = RoboticAssetInfo(
                name=record.get('name', 'Unnamed'),
                entityId=entity_id,
                tableName=table_name,
                tableBaseName=self.get_base_name(table_name),
                databaseName=record.get('database_name'),
                capturedAt=int(time.time() * 1000),
                properties=json.dumps(properties),  # Original JSON for complex queries
                assetReferences=reference_urns
            )

            # Emit asset info
            self.datahub_client.emit_mcp(
                MetadataChangeProposalWrapper(
                    entityUrn=asset_urn,
                    aspect=asset_info
                )
            )
            
            # Add custom properties with flattened values for search
            self.datahub_client.emit_mcp(
                MetadataChangeProposalWrapper(
                    entityUrn=asset_urn,
                    aspect=CustomPropertiesClass(
                        customProperties=custom_properties
                    )
                )
            )

            # Create lineage
            await self.create_asset_lineage(
                asset_urn, entity_urn, session_urn, table_urn
            )
            
def flatten_properties_for_search(self, properties: dict, prefix: str = "") -> dict:
    """Flatten nested properties into searchable key=value format.
    
    Examples:
        {"color": ["black", "red"]} -> {"color=black": "true", "color=red": "true"}
        {"firmware": "v4_1_1"} -> {"firmware=v4_1_1": "true"}
        {"wifi_ip": {"text": "10.17.30.67"}} -> {"wifi_ip.text=10.17.30.67": "true"}
    """
    flattened = {}
    
    for key, value in properties.items():
        full_key = f"{prefix}.{key}" if prefix else key
        
        if isinstance(value, list):
            # Handle arrays - create entry for each value
            for item in value:
                if isinstance(item, dict):
                    # Nested object in array
                    flattened.update(self.flatten_properties_for_search(item, full_key))
                else:
                    # Simple value in array
                    search_key = f"{full_key}={str(item)}"
                    flattened[search_key] = "true"
                    
        elif isinstance(value, dict):
            # Handle nested objects
            if 'text' in value:
                # Special case for {"text": "value"} pattern
                search_key = f"{full_key}.text={value['text']}"
                flattened[search_key] = "true"
            else:
                # Recursively flatten
                flattened.update(self.flatten_properties_for_search(value, full_key))
                
        elif value is not None:
            # Simple value
            search_key = f"{full_key}={str(value)}"
            flattened[search_key] = "true"
            
    return flattened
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

**IMPORTANT UPDATE**: Research confirms that custom entities CAN support structured properties. The `structuredProperties` aspect can be attached to any entity type in the entity-registry.yml, including custom entities. Our initial error "urn:li:entityType:roboticSession is invalid" occurred because we tried to create structured properties targeting entities that weren't registered yet, NOT because custom entities don't support structured properties.

Create structured properties ONLY for collection_metadata fields, NOT for asset properties:

```python
class StructuredPropertyManager:
    def register_collection_metadata_properties(self):
        """Register structured properties ONLY for collection_metadata fields
        
        NOTE: These structured properties target custom entities (roboticSession).
        The custom entities must be registered in DataHub BEFORE creating these properties.
        """

        # These are the ONLY structured properties we create
        collection_properties = [
            {
                "urn": "urn:li:structuredProperty:io.robotics.totalEpisodes",
                "type": "NUMBER",
                "entityTypes": ["roboticSession"],  # Custom entity - must exist first!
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

### 8.3 Elasticsearch-Based Implementation (Recommended Route)

```java
public class FindSessionsByAssetPropertiesResolver
    implements DataFetcher<CompletableFuture<SessionSearchResult>> {

    private final EntityClient entityClient;
    private final SearchClient searchClient;
    private final AssetPropertyCache cache;

    @Override
    public CompletableFuture<SessionSearchResult> get(DataFetchingEnvironment env) {
        List<AssetPropertyFilter> filters = env.getArgument("assetFilters");
        Integer limit = env.getArgument("limit");

        return CompletableFuture.supplyAsync(() -> {
            Set<String> matchingSessions = new HashSet<>();

            for (AssetPropertyFilter filter : filters) {
                // Step 1: Build search query for flattened properties
                String searchQuery = buildPropertySearchQuery(filter);

                // Check cache first
                String cacheKey = filter.getTableName() + ":" + searchQuery;
                Set<String> cachedAssets = cache.getCachedAssets(cacheKey);

                if (cachedAssets != null) {
                    matchingSessions.addAll(getSessionsFromAssets(cachedAssets));
                    continue;
                }

                // Step 2: Search Elasticsearch for matching assets
                SearchResult assets = searchClient.searchAcrossEntities(
                    List.of("roboticAsset"),
                    searchQuery,
                    buildTableFilter(filter.getTableName()),
                    0, 1000
                );

                Set<String> assetUrns = new HashSet<>();

                // Step 3: Additional filtering if needed for complex properties
                for (SearchEntity asset : assets.getEntities()) {
                    if (requiresJsonParsing(filter)) {
                        // Parse JSON for nested properties
                        String properties = getCustomProperty(asset, "properties");
                        if (matchesJsonProperty(properties, filter)) {
                            assetUrns.add(asset.getEntity());
                        }
                    } else {
                        assetUrns.add(asset.getEntity());
                    }
                }

                // Cache the results
                cache.putAssets(cacheKey, assetUrns);

                // Step 4: Traverse to parent sessions via lineage
                Set<String> sessions = traverseToSessions(assetUrns);
                matchingSessions.addAll(sessions);
            }

            // Step 5: Intersect results based on filter logic
            return buildSessionResult(matchingSessions, limit);
        });
    }

    private String buildPropertySearchQuery(AssetPropertyFilter filter) {
        // For MVP: Use flattened key=value format
        // Properties stored as: "firmware=v4_1_1", "color=mauve"
        return String.format("%s=%s", filter.getProperty(), filter.getValue());
    }

    private Set<String> traverseToSessions(Set<String> assetUrns) {
        Set<String> sessionUrns = new HashSet<>();

        for (String assetUrn : assetUrns) {
            // Use DataHub's lineage API for traversal
            LineageResult lineage = entityClient.getLineage(
                assetUrn,
                LineageDirection.UPSTREAM,
                0,  // offset
                1,  // depth - immediate parent only
                100 // max results
            );

            // Extract session URNs from lineage
            for (LineageRelationship rel : lineage.getRelationships()) {
                if (isRoboticSession(rel.getEntity())) {
                    sessionUrns.add(rel.getEntity());
                }
            }
        }

        return sessionUrns;
    }
}
```

#### Property Storage During Ingestion (Flattened Format)

```python
def store_asset_with_flattened_properties(self, asset_data, table_name):
    """Store asset with flattened properties for Elasticsearch querying"""

    # Original properties
    properties = {
        "firmware": "v4_1_1",
        "serial_number": 40750020,
        "wifi_ip": {"text": "10.17.30.67"}
    }

    # Flatten for Elasticsearch (stored in customProperties)
    flattened = {
        "firmware=v4_1_1": "true",
        "serial_number=40750020": "true",
        "wifi_ip.text=10.17.30.67": "true",
        "properties": json.dumps(properties)  # Keep original for complex queries
    }

    asset_mcp = MetadataChangeProposalWrapper(
        entityUrn=asset_urn,
        aspect=CustomProperties(customProperties=flattened)
    )

    self.datahub_client.emit_mcp(asset_mcp)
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

### Critical Custom Resolver Implementation

The entire system depends on this custom GraphQL resolver, implemented in phases:

#### Phase 1: Elasticsearch-Based MVP
```java
// Wire in GmsGraphQLEngine.java
public class GmsGraphQLEngine {
    private void configureQueryResolvers(RuntimeWiring.Builder builder) {
        builder.type("Query", typeWiring -> typeWiring
            .dataFetcher("findSessionsByAssetProperties",
                new FindSessionsByAssetPropertiesResolver(
                    this.entityClient,
                    this.searchClient,
                    new AssetPropertyCache()  // Caffeine cache
                )
            )
        );
    }
}
```

#### Phase 2: PostgreSQL JSONB Enhancement (When Needed)
```java
// Enhanced resolver with PostgreSQL for complex queries
public class EnhancedAssetPropertyResolver extends FindSessionsByAssetPropertiesResolver {
    private final PostgresAssetPropertyService postgresService;

    @Override
    protected Set<String> findMatchingAssets(AssetPropertyFilter filter) {
        if (isComplexQuery(filter)) {
            // Use PostgreSQL JSONB for complex queries
            return postgresService.queryByJsonProperty(
                filter.getTableName(),
                filter.getProperty(),
                filter.getOperator(),
                filter.getValue()
            );
        } else {
            // Fall back to Elasticsearch for simple queries
            return super.findMatchingAssets(filter);
        }
    }
}
```

#### Caching Strategy
```java
@Component
public class AssetPropertyCache {
    private final Cache<String, Set<String>> propertyToAssetsCache;
    private final Cache<String, String> assetToSessionCache;

    public AssetPropertyCache() {
        this.propertyToAssetsCache = Caffeine.newBuilder()
            .maximumSize(10_000)
            .expireAfterWrite(5, TimeUnit.MINUTES)
            .recordStats()  // Enable metrics
            .build();

        this.assetToSessionCache = Caffeine.newBuilder()
            .maximumSize(50_000)
            .expireAfterWrite(10, TimeUnit.MINUTES)
            .recordStats()
            .build();
    }
}
```

---

## 11. Implementation Roadmap (Recommended Phased Approach)

### Critical Implementation Order

**IMPORTANT**: The order of operations matters to avoid errors:

1. **First**: Create and register custom entities (roboticSession, roboticAsset, etc.)
   - Define PDL schemas for custom entities
   - Add entities to entity-registry.yml with `structuredProperties` aspect
   - Build and deploy DataHub with custom entities
   
2. **Second**: Create structured properties targeting those entities
   - Only after entities are registered can you create structured properties for them
   - Otherwise you'll get "urn:li:entityType:roboticSession is invalid" errors

3. **Third**: Begin data ingestion
   - Custom entities and structured properties must exist before ingesting data

### Phase 1: MVP with Elasticsearch (Weeks 1-2)

#### Tasks
- [ ] Create PDL schema definitions for 4 custom entities
- [ ] Register entities in entity-registry.yml (with structuredProperties aspect)
- [ ] Build and deploy DataHub with custom entities
- [ ] Verify custom entities are registered via GraphQL/REST API
- [ ] Create structured properties for collection_metadata ONLY (after entities exist)
- [ ] Implement property flattening during ingestion
- [ ] Create Elasticsearch-based findSessionsByAssetProperties resolver
- [ ] Build lineage traversal logic
- [ ] Implement basic caching with Caffeine

#### Deliverables
- Working PDL models compiled and deployed
- Elasticsearch resolver operational
- Basic property queries working (equality only)
- Response time < 2 seconds for simple queries
- Handles 50 sessions with 1,400 assets

#### Success Criteria
- Can query: "Find sessions with Spot robots having firmware=v4_1_1"
- Can query: "Find sessions with props having color=mauve"
- Basic AND/OR logic between filters
- Results return within 2 seconds

### Phase 2: Enhanced Queries with PostgreSQL JSONB (Weeks 3-4)

#### Tasks
- [ ] Set up PostgreSQL with JSONB support
- [ ] Implement Kafka consumer for PostgreSQL sync
- [ ] Create JSONB indexes for performance
- [ ] Extend resolver to use PostgreSQL for complex queries
- [ ] Support operators: CONTAINS, GREATER_THAN, IN
- [ ] Implement nested property queries
- [ ] Add query complexity detection

#### Deliverables
- PostgreSQL JSONB tables created and indexed
- Kafka sync consumer operational
- Complex JSON queries supported
- Response time < 1 second for most queries
- Handles nested properties and arrays

#### Success Criteria
- Can query: "firmware > v4_0_0"
- Can query: "tags CONTAINS 'capture'"
- Can query nested: "wifi_ip.text = '10.17.30.67'"
- Array queries: "color IN ['mauve', 'teal']"

### Phase 3: Scale Optimization (Weeks 5-6)

#### Tasks
- [ ] Implement multi-tier caching strategy
- [ ] Add query result pagination
- [ ] Optimize lineage traversal with batch queries
- [ ] Implement query monitoring and metrics
- [ ] Add rate limiting and query timeout
- [ ] Consider Neo4j sidecar if graph patterns emerge
- [ ] Performance testing with 10,000+ sessions

#### Deliverables
- Multi-tier cache operational (L1: in-memory, L2: Redis)
- Query metrics dashboard in Grafana
- Optimized for concurrent users
- Sub-second response for cached queries
- Handles 10,000+ sessions

#### Success Criteria
- P50 latency < 500ms
- P95 latency < 2 seconds
- Supports 100 concurrent queries
- Cache hit rate > 60%
- No timeouts under normal load

### Phase 4: Frontend Integration (Weeks 6-7)

#### Tasks
- [ ] Build dynamic filter UI components
- [ ] Implement session discovery interface
- [ ] Add property value autocomplete
- [ ] Add saved searches functionality
- [ ] Implement filter templates for common queries

#### Deliverables
- Dynamic asset property filters
- Session discovery UI complete
- SQL generation and export
- Saved searches functionality

### Phase 5: Production Readiness (Week 8)

#### Tasks
- [ ] Complete integration testing
- [ ] Load testing with production data volume
- [ ] Security review and penetration testing
- [ ] Documentation and runbooks
- [ ] Training for operations team
- [ ] Rollout plan with feature flags

#### Deliverables
- All tests passing
- Performance SLAs met
- Security review complete
- Documentation complete
- Team trained

---

## 12. Technical Considerations

### 12.1 Implementation Details for Recommended Route

#### PostgreSQL JSONB Setup (Phase 2)
```sql
-- Create asset properties table
CREATE TABLE asset_properties (
  urn TEXT PRIMARY KEY,
  entity_urn TEXT NOT NULL,
  session_urn TEXT NOT NULL,
  table_name TEXT NOT NULL,
  properties JSONB NOT NULL,
  created_at TIMESTAMP DEFAULT NOW(),
  updated_at TIMESTAMP DEFAULT NOW()
);

-- Create indexes for performance
CREATE INDEX idx_table_name ON asset_properties(table_name);
CREATE INDEX idx_session_urn ON asset_properties(session_urn);
CREATE GIN INDEX idx_properties ON asset_properties(properties);

-- Example queries
-- Find by exact match
SELECT DISTINCT session_urn FROM asset_properties
WHERE table_name = 'spot_db_v1'
AND properties @> '{"firmware": "v4_1_1"}';

-- Find by nested property
SELECT DISTINCT session_urn FROM asset_properties
WHERE table_name = 'spot_db_v1'
AND properties @@ '$.wifi_ip.text == "10.17.30.67"';

-- Find by array contains
SELECT DISTINCT session_urn FROM asset_properties
WHERE table_name = 'props_db_v1'
AND properties @? '$.color[*] ? (@ == "mauve")';
```

#### Kafka Sync Consumer (Phase 2)
```java
@Component
public class PostgresAssetSyncConsumer {
    private final JdbcTemplate jdbcTemplate;

    @KafkaListener(topics = "MetadataChangeLog_Versioned_v1")
    public void syncToPostgres(ConsumerRecord<String, GenericRecord> record) {
        if (!isRoboticAsset(record)) return;

        RoboticAssetInfo asset = parseAsset(record);

        jdbcTemplate.update(
            "INSERT INTO asset_properties (urn, entity_urn, session_urn, table_name, properties) " +
            "VALUES (?, ?, ?, ?, ?::jsonb) " +
            "ON CONFLICT (urn) DO UPDATE SET " +
            "properties = EXCLUDED.properties, updated_at = NOW()",
            asset.getUrn(),
            asset.getEntityUrn(),
            asset.getSessionUrn(),
            asset.getTableName(),
            asset.getProperties()
        );
    }
}
```

#### Performance Monitoring (Phase 3)
```java
@Component
public class QueryPerformanceMonitor {
    private final MeterRegistry meterRegistry;

    @Around("@annotation(MonitorQuery)")
    public Object monitorQuery(ProceedingJoinPoint joinPoint) throws Throwable {
        Timer.Sample sample = Timer.start(meterRegistry);

        try {
            Object result = joinPoint.proceed();

            // Record success metrics
            sample.stop(meterRegistry.timer("asset.query.duration",
                "status", "success",
                "method", joinPoint.getSignature().getName()
            ));

            return result;
        } catch (Exception e) {
            // Record failure metrics
            sample.stop(meterRegistry.timer("asset.query.duration",
                "status", "failure",
                "error", e.getClass().getSimpleName()
            ));
            throw e;
        }
    }
}
```

#### Query Complexity Detection
```java
private boolean isComplexQuery(AssetPropertyFilter filter) {
    return filter.getOperator() != FilterOperator.EQUALS ||
           filter.getProperty().contains(".") ||  // Nested property
           filter.getValue() instanceof List ||     // Array value
           requiresNumericComparison(filter);      // > < operators
}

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

### 12.6 GraphQL Schema and Wiring

#### GraphQL Schema Definition
```graphql
# In entity.graphql or robotics.graphql
extend type Query {
  findSessionsByAssetProperties(
    assetFilters: [AssetPropertyFilter!]!
    sessionFilters: SessionFilter
    limit: Int = 100
    offset: Int = 0
    sortBy: SessionSortField = COLLECTED_AT
    sortOrder: SortOrder = DESC
  ): RoboticSessionConnection!
}

input AssetPropertyFilter {
  tableName: String!        # e.g., "spot_db_v1"
  property: String!          # JSON path e.g., "firmware" or "wifi_ip.text"
  operator: FilterOperator!  # EQUALS, CONTAINS, GREATER_THAN, etc.
  value: JSON!
  negated: Boolean = false
}

enum FilterOperator {
  EQUALS
  NOT_EQUALS
  CONTAINS
  NOT_CONTAINS
  GREATER_THAN
  LESS_THAN
  EXISTS
  NOT_EXISTS
  IN
  NOT_IN
}

type RoboticSessionConnection {
  edges: [RoboticSessionEdge!]!
  pageInfo: PageInfo!
  totalCount: Int!
  facets: [PropertyFacet!]
}

type RoboticSessionEdge {
  node: RoboticSession!
  cursor: String!
}

type PropertyFacet {
  fieldName: String!
  values: [FacetValue!]!
}
```

#### Testing Strategy
```java
@Test
public void testFindSessionsByAssetProperties() {
    // Given
    List<AssetPropertyFilter> filters = List.of(
        new AssetPropertyFilter("spot_db_v1", "firmware", EQUALS, "v4_1_1"),
        new AssetPropertyFilter("props_db_v1", "color", CONTAINS, "mauve")
    );

    DataFetchingEnvironment mockEnv = mock(DataFetchingEnvironment.class);
    when(mockEnv.getArgument("assetFilters")).thenReturn(filters);
    when(mockEnv.getArgument("limit")).thenReturn(100);

    // When
    SessionSearchResult result = resolver.get(mockEnv).get();

    // Then
    assertNotNull(result);
    assertTrue(result.getTotalCount() > 0);
    assertEquals("Expected session URN", result.getEdges().get(0).getNode().getUrn());
}

@Test
public void testPerformanceUnderLoad() {
    // Test with 1000 concurrent queries
    // Assert P95 < 2 seconds
    // Assert no memory leaks
    // Assert cache effectiveness > 60%
}
```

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

### Recommended Implementation Approach

1. **Start with Elasticsearch MVP** (Phase 1)
   - Implement property flattening during ingestion
   - Use simple key=value queries
   - Focus on getting basic discovery working
   - Validate performance with real data

2. **Add PostgreSQL JSONB for Complex Queries** (Phase 2)
   - Set up as secondary index for complex JSON operations
   - Sync via Kafka consumers
   - Use for nested properties and array queries
   - Keep Elasticsearch for simple queries

3. **Optimize for Scale** (Phase 3)
   - Implement multi-tier caching (Caffeine + Redis)
   - Add query monitoring and metrics
   - Consider Neo4j sidecar only if graph patterns become complex
   - Focus on sub-second response times

4. **Monitor and Iterate**
   - Track query patterns to optimize common paths
   - Pre-compute frequently used aggregations
   - Adjust caching strategies based on usage
   - Be prepared to add specialized indexes

### Final Assessment

The implementation is **technically feasible but requires significant custom development** for the asset-based discovery pattern. Since this is a greenfield development with fresh data ingestion each time, there are no migration complexities to consider. The value proposition depends on whether DataHub's governance and enterprise features justify the custom development required for asset-based discovery.

**Key Decision Point**: If asset property discovery is the PRIMARY use case, consider whether DataHub is the right tool, or if a hybrid approach (DataHub for catalog + Neo4j for discovery) might be more appropriate.
