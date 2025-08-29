# DataHub Transition Plan: From Neo4j/GraphQL to Entity/Aspect Model

## Executive Summary

This document outlines a comprehensive strategy for transitioning the `datahub_testing` robotics session data platform from its current Neo4j/GraphQL/React architecture to DataHub's entity/aspect metadata model. The transition preserves core data access patterns while leveraging DataHub's enterprise metadata management capabilities, search infrastructure, and governance features.

## Table of Contents

1. [Current Architecture Analysis](#1-current-architecture-analysis)
2. [Target DataHub Architecture](#2-target-datahub-architecture)
3. [Custom Entity Design](#3-custom-entity-design)
4. [Aspect Modeling Strategy](#4-aspect-modeling-strategy)
5. [Data Ingestion Pipeline](#5-data-ingestion-pipeline)
6. [Lineage and Relationship Modeling](#6-lineage-and-relationship-modeling)
7. [Property Management Strategy](#7-property-management-strategy)
8. [GraphQL API Extensions](#8-graphql-api-extensions)
9. [UI/Frontend Migration](#9-uifrontend-migration)
10. [Implementation Roadmap](#10-implementation-roadmap)
11. [Migration Strategy](#11-migration-strategy)
12. [Technical Considerations](#12-technical-considerations)

---

## 1. Current Architecture Analysis

### Neo4j Data Model

The current system uses a graph database with the following node types:

```
Nodes:
- Session: Collection points in time (50 sessions)
- Asset: Immutable snapshots within sessions (~1,400 assets)
- Entity: Persistent identities across sessions
- Table: Logical groupings with versioning (53 tables)
- Schema: Structure definitions with Avro schemas
- Team/Tag: Organizational metadata

Relationships:
- (Asset)-[:IN_SESSION]->(Session)
- (Entity)-[:HAS_SNAPSHOT]->(Asset)
- (Asset)-[:FROM_TABLE]->(Table)
- (Asset)-[:REFERENCES]->(Asset)
- (Table)-[:HAS_SCHEMA_VERSION]->(Schema)
```

### Key Design Patterns

1. **JSON Properties**: All asset properties stored as JSON in single field (avoiding property node explosion)
2. **Entity-Asset Separation**: Entities track objects across time, assets are immutable snapshots
3. **Schema Versioning**: Tables include version in name (e.g., `robot_tasks_database_v1`)
4. **Session-Based Organization**: All data organized around collection sessions

### Data Sources

- **GCS Schemas**: `gs://schema-management-mle-sandbox-401920/bdai/ingestion/`
- **BigQuery Tables**: `mle-sandbox-401920.data_platform`
- **JSON Sessions**: 50 files in `ingest_data/` directory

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

### DataHub Advantages

- **Search Infrastructure**: Elasticsearch-powered full-text and faceted search
- **Governance**: Built-in ownership, tags, glossary terms
- **Lineage Visualization**: Native support for multi-hop lineage
- **Schema Evolution**: Versioned aspects with backward compatibility
- **Access Control**: Fine-grained policies and permissions
- **API Ecosystem**: REST, GraphQL, Python SDK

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

  @Searchable = { "fieldType": "COUNT" }
  totalEpisodes: optional int

  @Searchable = { "fieldType": "KEYWORD", "facetable": true }
  collector: optional string

  @Searchable = { "fieldType": "BOOLEAN" }
  isRawData: optional boolean

  @Searchable = { "fieldType": "BOOLEAN" }
  simData: optional boolean

  @Searchable = { "fieldType": "TEXT", "queryByDefault": true }
  taskName: optional string

  @Searchable = { "fieldType": "KEYWORD" }
  taskId: optional string

  @Searchable = { "fieldType": "TEXT", "facetable": true }
  locationName: optional string

  @Searchable = { "fieldType": "KEYWORD" }
  locationId: optional string

  @Searchable = { "fieldType": "TEXT", "queryByDefault": true }
  description: optional string

  @TimeseriesField = {}
  collectedAt: long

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
  tableName: string

  @Searchable = { "fieldType": "KEYWORD" }
  tableBaseName: string

  @Searchable = { "fieldType": "KEYWORD", "facetable": true }
  databaseName: optional string

  @TimeseriesField = {}
  capturedAt: long

  // Store all dynamic properties as JSON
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
- **roboticSessionInfo**: Core metadata (task, location, collector)
- **roboticSessionMetadata**: Collection metadata from JSON
- **upstreamLineage**: Links to roboticTable entities
- **customProperties**: Dynamic session-level properties

#### Asset Aspects
- **roboticAssetInfo**: Asset identification and properties
- **roboticAssetMetadata**: References and relationships
- **upstreamLineage**: Links to entity, session, and table
- **customProperties**: JSON properties from original data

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
    """Fetch schemas from GCS and create roboticTable entities"""
    
    schemas = await self.schema_manager.fetch_all_schemas()
    
    for schema_name, schema_data in schemas.items():
        # Create roboticTable entity
        table_urn = f"urn:li:roboticTable:{schema_name}"
        
        # Create structured properties for enum fields
        for field in schema_data.get_enum_fields():
            self.structured_props.create_property(
                name=f"io.robotic.{schema_name}.{field.name}",
                values=field.enum_values,
                entity_types=["roboticAsset"]
            )
        
        # Emit table entity with schema
        mcp = MetadataChangeProposalWrapper(
            entityUrn=table_urn,
            aspect=RoboticTableInfo(
                displayName=schema_name,
                baseName=self.get_base_name(schema_name),
                currentVersion=self.get_version(schema_name),
                hasSchema=True,
                gcsPath=schema_data.gcs_path,
                bigqueryTable=schema_data.bq_table
            )
        )
        self.datahub_client.emit_mcp(mcp)
        
        # Attach schema metadata
        schema_mcp = MetadataChangeProposalWrapper(
            entityUrn=table_urn,
            aspect=SchemaMetadata(
                schemaName=schema_name,
                platform="urn:li:dataPlatform:robotics",
                version=schema_data.version,
                fields=self.convert_avro_to_datahub_fields(schema_data)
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

### 7.1 Structured Properties (Filterable)

Create structured properties for all enum and categorical fields:

```python
class StructuredPropertyManager:
    def register_table_properties(self, table_name, schema):
        """Register structured properties for a table's enum fields"""
        
        for field in schema.fields:
            if field.type == 'enum':
                property_def = {
                    "urn": f"urn:li:structuredProperty:io.robotic.{table_name}.{field.name}",
                    "type": "STRING",
                    "allowedValues": field.enum_values,
                    "cardinality": "SINGLE" if not field.is_array else "MULTIPLE",
                    "entityTypes": ["roboticAsset", "roboticSession"],
                    "displayName": field.display_name,
                    "description": field.description
                }
                
                self.datahub_client.emit_structured_property(property_def)
```

### 7.2 Custom Properties (Flexible)

Store all dynamic properties as JSON in customProperties aspect:

```python
def extract_custom_properties(self, record):
    """Extract non-system properties as custom properties"""
    
    custom_props = {}
    for key, value in record.items():
        if not self.is_system_field(key):
            # Flatten nested objects
            if isinstance(value, dict):
                for sub_key, sub_value in value.items():
                    custom_props[f"{key}.{sub_key}"] = str(sub_value)
            elif isinstance(value, list):
                custom_props[key] = json.dumps(value)
            else:
                custom_props[key] = str(value)
    
    return custom_props
```

### 7.3 Property Categories

| Category | Storage Method | Use Case |
|----------|---------------|----------|
| Enum Fields | Structured Properties | Faceted search, filtering |
| Text Fields | Searchable Aspects | Full-text search |
| Complex Objects | JSON in customProperties | Flexible storage |
| References | Relationship Aspects | Graph traversal |
| Metrics | Timeseries Aspects | Temporal analysis |

---

## 8. GraphQL API Extensions

### 8.1 Custom Resolvers

```graphql
extend type Query {
  # Session queries
  roboticSessions(
    limit: Int = 100
    offset: Int = 0
    filters: [RoboticFilterInput]
  ): RoboticSessionConnection!
  
  roboticSessionById(sessionId: String!): RoboticSession
  
  # Asset queries
  roboticAssets(
    tableName: String
    sessionId: String
    limit: Int = 100
  ): RoboticAssetConnection!
  
  # Entity evolution
  roboticEntityEvolution(
    entityId: String!
  ): RoboticEntityEvolution!
  
  # Property value aggregation
  roboticPropertyValues(
    tableName: String!
    fieldName: String!
    limit: Int = 100
  ): PropertyValueAggregation!
  
  # Cross-table query generation
  generateBigQuerySQL(
    filters: [RoboticFilterInput]!
    tables: [String!]!
  ): GeneratedQuery!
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

### 8.3 Resolver Implementation

```python
class RoboticGraphQLResolver:
    def resolve_robotic_sessions(self, info, limit=100, offset=0, filters=None):
        """Custom resolver for session queries"""
        
        # Build search query
        search_query = {
            "entity": "roboticSession",
            "limit": limit,
            "offset": offset
        }
        
        if filters:
            search_query["filters"] = self.build_filter_query(filters)
        
        # Execute search
        results = self.datahub_client.search(search_query)
        
        # Transform to GraphQL response
        return {
            "edges": [self.transform_session(r) for r in results],
            "pageInfo": {
                "hasNextPage": len(results) == limit,
                "totalCount": results.total
            }
        }
```

---

## 9. UI/Frontend Migration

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

## 10. Implementation Roadmap

### Phase 1: Foundation (Week 1-2)

#### Tasks
- [ ] Create PDL schema definitions for all custom entities
- [ ] Register entities in entity-registry.yml
- [ ] Build and deploy metadata models
- [ ] Setup development environment with DataHub
- [ ] Create structured property definitions
- [ ] Implement schema ingestion from GCS

#### Deliverables
- Working PDL models compiled and deployed
- Entity registration complete
- Structured properties registered
- Schema entities created in DataHub

### Phase 2: Data Ingestion (Week 2-3)

#### Tasks
- [ ] Port EntityResolver logic to DataHub
- [ ] Implement session ingestion pipeline
- [ ] Create asset ingestion with property extraction
- [ ] Build lineage relationships
- [ ] Implement reference resolution
- [ ] Add ingestion monitoring and error handling

#### Deliverables
- Python ingestion pipeline operational
- All 50 sessions ingested
- ~1,400 assets created with properties
- Lineage relationships established

### Phase 3: API Development (Week 3-4)

#### Tasks
- [ ] Extend GraphQL schema with custom types
- [ ] Implement custom resolvers for sessions/assets
- [ ] Add property value aggregation endpoints
- [ ] Create filter translation layer
- [ ] Implement BigQuery SQL generation API
- [ ] Add performance optimizations (caching, batching)

#### Deliverables
- GraphQL API extensions deployed
- Custom resolvers operational
- Filter APIs working
- SQL generation functional

### Phase 4: Frontend Migration (Week 4-6)

#### Tasks
- [ ] Setup custom entity renderers
- [ ] Port SessionList to DataHub browse
- [ ] Migrate filter components
- [ ] Implement asset discovery views
- [ ] Create custom profile pages
- [ ] Add BigQuery SQL generator UI
- [ ] Port existing React components

#### Deliverables
- Custom UI components integrated
- Session browse/search working
- Filter system operational
- SQL generation UI complete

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

### Phase 6: Migration & Cutover (Week 7-8)

#### Tasks
- [ ] Parallel run both systems
- [ ] Data reconciliation
- [ ] User migration planning
- [ ] Final data sync
- [ ] Cutover execution
- [ ] Neo4j decommissioning

#### Deliverables
- Systems running in parallel
- Data validated
- Users migrated
- Neo4j retired

---

## 11. Migration Strategy

### 11.1 Data Migration Approach

```python
class Neo4jToDataHubMigrator:
    def __init__(self):
        self.neo4j_client = Neo4jClient()
        self.datahub_client = DataHubClient()
        self.entity_cache = {}
        
    async def migrate_all(self):
        # 1. Export Neo4j data
        sessions = await self.export_sessions()
        assets = await self.export_assets()
        entities = await self.export_entities()
        
        # 2. Transform to DataHub format
        transformed_sessions = self.transform_sessions(sessions)
        transformed_assets = self.transform_assets(assets)
        transformed_entities = self.transform_entities(entities)
        
        # 3. Bulk ingest to DataHub
        await self.bulk_ingest(transformed_sessions, 'roboticSession')
        await self.bulk_ingest(transformed_entities, 'roboticEntity')
        await self.bulk_ingest(transformed_assets, 'roboticAsset')
        
        # 4. Rebuild relationships
        await self.rebuild_lineage()
        await self.rebuild_references()
        
        # 5. Validate migration
        await self.validate_migration()
```

### 11.2 Validation Strategy

| Validation Type | Method | Success Criteria |
|----------------|--------|------------------|
| Entity Count | Compare counts | 100% match |
| Property Completeness | Sample validation | >99% complete |
| Relationship Integrity | Graph traversal | All references valid |
| Search Functionality | Query comparison | Same results |
| Performance | Benchmark tests | <2s response time |

### 11.3 Rollback Plan

1. **Pre-Migration Backup**: Full Neo4j database export
2. **Staged Migration**: Migrate in batches with validation
3. **Parallel Operation**: Keep Neo4j running during transition
4. **Quick Rollback**: DNS/proxy switch to revert
5. **Data Sync**: Incremental sync if rollback needed

---

## 12. Technical Considerations

### 12.1 Performance Optimizations

#### Search Performance
- Use Elasticsearch aliases for zero-downtime reindexing
- Implement result caching with Redis
- Optimize filter queries with proper indexing
- Use pagination for large result sets

#### Ingestion Performance
- Batch MCPs for bulk ingestion
- Use async processing with connection pooling
- Implement checkpoint-based resume
- Monitor ingestion lag and throughput

#### UI Performance
- Implement virtual scrolling for large lists
- Use React.memo for expensive components
- Lazy load tabs and sections
- Cache GraphQL queries with Apollo

### 12.2 Scalability Considerations

| Component | Current Scale | Target Scale | Strategy |
|-----------|--------------|--------------|----------|
| Sessions | 50 | 10,000+ | Pagination, time-based partitioning |
| Assets | 1,400 | 1,000,000+ | Elasticsearch sharding, caching |
| Properties | JSON blobs | Structured + JSON | Hybrid storage approach |
| Relationships | Graph edges | Lineage + aspects | Denormalized for read performance |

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

### 12.5 Risk Mitigation

| Risk | Probability | Impact | Mitigation |
|------|------------|--------|------------|
| Data loss during migration | Low | High | Comprehensive backups, validation |
| Performance degradation | Medium | Medium | Load testing, optimization |
| User adoption challenges | Medium | Medium | Training, documentation, support |
| Schema evolution issues | Low | Low | Versioning, backward compatibility |
| Integration failures | Low | High | Thorough testing, rollback plan |

---

## Conclusion

This comprehensive transition plan provides a clear path from the Neo4j/GraphQL architecture to DataHub's entity/aspect model. The approach preserves the core value of the current system while leveraging DataHub's enterprise features:

### Key Benefits
1. **Unified Metadata Platform**: Single source of truth for all robotics data
2. **Enterprise Search**: Powerful full-text and faceted search capabilities
3. **Governance**: Built-in ownership, policies, and audit trails
4. **Scalability**: Proven architecture for millions of entities
5. **Ecosystem**: Rich APIs, SDKs, and integrations

### Success Factors
1. **Phased Approach**: Gradual migration with validation checkpoints
2. **Custom Entities**: Purpose-built for robotics domain
3. **Property Strategy**: Hybrid structured/unstructured approach
4. **UI Preservation**: Maintain familiar user experience
5. **Performance Focus**: Optimization at every layer

### Next Steps
1. Review and approve the transition plan
2. Set up DataHub development environment
3. Begin Phase 1: Foundation implementation
4. Establish migration timeline and milestones
5. Assign team resources and responsibilities

The transition represents a strategic investment in a modern, scalable metadata platform that will support the growing needs of robotics data management and discovery.