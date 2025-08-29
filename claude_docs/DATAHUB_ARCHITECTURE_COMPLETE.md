# DataHub Complete Architecture Documentation

## Executive Summary

DataHub is a graph-based data exploration platform designed to discover and analyze BigQuery sessions. It uses Neo4j as the graph database, GraphQL as the API layer, and React/TypeScript for the frontend. The system ingests JSON session data, creates a rich graph model with entities and assets, and provides powerful filtering and query generation capabilities.

## Table of Contents

1. [Data Model Overview](#data-model-overview)
2. [Neo4j Graph Structure](#neo4j-graph-structure)
3. [Data Ingestion Pipeline](#data-ingestion-pipeline)
4. [GraphQL API Layer](#graphql-api-layer)
5. [Frontend Architecture](#frontend-architecture)
6. [Data Flow Patterns](#data-flow-patterns)
7. [Schema Management](#schema-management)
8. [Transaction and Consistency Model](#transaction-and-consistency-model)

---

## 1. Data Model Overview

### Core Concepts

The DataHub data model revolves around these key concepts:

- **Session**: A collection of data captured at a specific point in time
- **Asset**: A snapshot of an entity at a specific session (immutable)
- **Entity**: The persistent identity of an object across sessions
- **Table**: A logical grouping of similar assets (versioned)
- **Schema**: The structure definition for a table version

### Data Philosophy

- **Immutable Snapshots**: Assets are immutable snapshots within a session
- **Entity Tracking**: Entities track the same logical object across sessions
- **Schema Evolution**: Tables can have multiple versions with different schemas
- **JSON Properties**: All asset properties stored as JSON in a single field (no Property nodes)

---

## 2. Neo4j Graph Structure

### Node Types

#### Session Node
```cypher
(:Session {
  session_id: String!         // UUID
  dataset: String             // BigQuery dataset
  tables_found: Int           // Number of tables in session
  total_episodes: Int         // Episode count
  collector: String           // Who collected the data
  is_raw_data: Boolean        // Raw vs processed
  sim_data: Boolean           // Simulation vs real
  task_name: String           // Task being performed
  task_id: String            // Task identifier
  location_name: String       // Location of collection
  location_id: String        // Location identifier
  description: String        // User-added description
})
```

#### Asset Node
```cypher
(:Asset {
  id: String!                // Asset UUID
  session_id: String!        // Session UUID (compound key with id)
  entity_id: String!         // Reference to Entity
  name: String               // Asset name
  table_name: String         // Full table name with version
  table_base_name: String    // Table name without version
  database_name: String      // Source database
  captured_at: String        // ISO timestamp
  properties: String         // JSON string of all properties
})
```

#### Entity Node
```cypher
(:Entity {
  entity_id: String!         // Generated ID
  canonical_name: String!    // Display name
  table_name: String!        // Base table name (no version)
  total_sessions: Int        // Count of sessions
  total_snapshots: Int       // Count of assets
})
```

#### Table Node
```cypher
(:Table {
  name: String!              // Full name with version (e.g., robot_tasks_database_v1)
  base_name: String!         // Base name without version
  current_version: String    // Latest schema version
  has_schema: Boolean        // Whether schema exists
  last_updated: String       // ISO timestamp
})
```

#### Schema Node
```cypher
(:Schema {
  schema_id: String!         // Unique identifier
  version: String!           // Semantic version (e.g., 1.0.0)
  major_version: Int         // Major version number
  avro_name: String          // Original Avro schema name
  is_current: Boolean        // Whether this is the latest
  created_at: String         // ISO timestamp
  field_definitions: String  // JSON of field definitions
  field_metadata: String     // JSON of field metadata
  nested_schemas: String     // JSON of nested schemas
})
```

#### Team Node
```cypher
(:Team {
  team_id: String!           // UUID
  name: String!              // Team name
  description: String        // Team description
  created_at: String!        // ISO timestamp
  updated_at: String!        // ISO timestamp
})
```

#### Tag Node
```cypher
(:Tag {
  tag_id: String!            // UUID
  name: String!              // Tag name
  description: String        // Tag description
  created_at: String!        // ISO timestamp
  updated_at: String!        // ISO timestamp
})
```

### Relationship Types

#### Core Data Relationships
- `(Asset)-[:IN_SESSION]->(Session)` - Asset belongs to session
- `(Session)-[:HAS_ASSET]->(Asset)` - Session contains asset (bidirectional)
- `(Entity)-[:HAS_SNAPSHOT]->(Asset)` - Entity has asset as snapshot
- `(Asset)-[:FROM_TABLE]->(Table)` - Asset came from table
- `(Session)-[:USES_TABLE]->(Table)` - Session uses table
- `(Asset)-[:REFERENCES]->(Asset)` - Cross-references between assets

#### Schema Relationships
- `(Table)-[:HAS_SCHEMA_VERSION]->(Schema)` - Table has schema version
- `(Schema)-[:EVOLVED_TO]->(Schema)` - Schema evolution chain
- `(Table)-[:SUPERSEDED_BY]->(Table)` - Table version succession

#### Metadata Relationships
- `(Tag)-[:BELONGS_TO]->(Team)` - Tag belongs to team
- `(Session)-[:HAS_TAG]->(Tag)` - Session tagged with tag

### Indexes

```cypher
// Core indexes for performance
CREATE INDEX ON :Session(session_id)
CREATE INDEX ON :Asset(id, session_id)  // Compound for uniqueness
CREATE INDEX ON :Asset(session_id)      // For session queries
CREATE INDEX ON :Entity(entity_id)
CREATE INDEX ON :Table(name)
CREATE INDEX ON :Table(base_name)
CREATE INDEX ON :Schema(version)
CREATE INDEX ON :Schema(avro_name)
CREATE INDEX ON :Team(team_id)
CREATE INDEX ON :Tag(tag_id)
```

---

## 3. Data Ingestion Pipeline

### Ingestion Flow

```
JSON Files → Schema Discovery → Entity Resolution → Asset Creation → Relationship Building
```

### Step-by-Step Process

#### 1. Session File Processing
```javascript
// Read JSON file with session data
{
  "session_id": "uuid",
  "dataset": "bigquery.dataset",
  "tables_found": 12,
  "results": {
    "table_name_v1": [...assets...],
    "table_name_v2": [...assets...]
  }
}
```

#### 2. Schema Discovery
```javascript
// SchemaManager fetches schemas from GCS or uses local fallback
class SchemaManager {
  async fetchSchemaBundle(tableName) {
    // 1. Extract base name and version
    // 2. Fetch schema from GCS bucket
    // 3. Parse Avro schema
    // 4. Extract field definitions and metadata
    // 5. Cache for performance
  }
}
```

#### 3. Entity Resolution
```javascript
// EntityResolver creates/finds entities based on asset names
class EntityResolver {
  async resolveEntity(assetData, tableName, sessionId) {
    // Generate entity_id from table + name
    const entityId = `e-${tableName}-${assetData.name}`;
    
    // Check cache, then database
    // Create if new, return if exists
    // Track in cache for session
  }
}
```

#### 4. Asset Creation
```javascript
// Create asset with all properties as JSON
async createAssetWithProperties(record, tableName, sessionId, schemaBundle, tx) {
  // 1. Resolve entity
  const entity = await entityResolver.resolveEntity(record, tableName, sessionId);
  
  // 2. Extract properties (excluding system fields)
  const properties = {};
  for (const [key, value] of Object.entries(record)) {
    if (!isSystemField(key)) {
      properties[key] = value;
    }
  }
  
  // 3. Create asset with JSON properties
  const assetData = {
    id: record.id,
    entity_id: entity.entity_id,
    session_id: sessionId,
    name: record.name,
    table_name: tableName,
    properties: JSON.stringify(properties)  // Stored as JSON string
  };
  
  // 4. Execute creation query with relationships
  await tx.run(`
    MATCH (s:Session {session_id: $sessionId})
    MATCH (e:Entity {entity_id: $entityId})
    MATCH (t:Table {name: $tableName})
    
    MERGE (a:Asset {id: $id, session_id: $sessionId})
    SET a += $assetData
    
    MERGE (e)-[:HAS_SNAPSHOT]->(a)
    MERGE (a)-[:IN_SESSION]->(s)
    MERGE (s)-[:HAS_ASSET]->(a)
    MERGE (a)-[:FROM_TABLE]->(t)
  `);
}
```

#### 5. Reference Processing
```javascript
// Create REFERENCES relationships for cross-asset links
async processReferences(referenceQueue, tx) {
  for (const ref of referenceQueue) {
    await tx.run(`
      MATCH (from:Asset {id: $fromId, session_id: $sessionId})
      MATCH (to:Asset {id: $toId, session_id: $sessionId})
      MERGE (from)-[:REFERENCES {field: $field}]->(to)
    `);
  }
}
```

### Transaction Management

All ingestion operations for a session run in a single transaction:
```javascript
const tx = session.beginTransaction();
try {
  // Create session
  // Process all tables
  // Create all assets
  // Build all relationships
  await tx.commit();
} catch (error) {
  await tx.rollback();
}
```

---

## 4. GraphQL API Layer

### Schema Overview

The GraphQL API provides a type-safe interface to the Neo4j graph:

```graphql
type Query {
  # Session queries
  sessions(limit: Int, offset: Int, filters: [FilterInput]): [Session!]!
  sessionById(id: String!): Session
  
  # Asset queries
  assets(tableName: String, limit: Int): [Asset!]!
  
  # Table queries
  tables: [Table!]!
  tableByName(name: String!): Table
  
  # Property queries for filtering
  propertyValues(tableName: String!, fieldName: String!): PropertyValues!
  
  # Filter metadata
  filterMetadata(table: String!): [FilterMetadata!]!
}

type Mutation {
  # Session management
  updateSessionDescription(sessionId: String!, description: String): Session!
  addTagToSession(sessionId: String!, tagId: String!): Session!
  
  # Team/Tag management
  createTeam(name: String!, description: String): Team!
  createTag(name: String!, description: String, teamId: String!): Tag!
}
```

### Resolver Implementation

#### Session Resolver
```javascript
sessions: async (_, { limit = 100, offset = 0, filters }) => {
  let query = 'MATCH (s:Session)';
  
  // Build filter conditions
  if (filters && filters.length > 0) {
    // Handle property filters using JSON
    for (const filter of filters) {
      if (filter.table) {
        // Query assets in session with JSON properties
        query += `
          EXISTS { 
            MATCH (s)-[:HAS_ASSET]->(a:Asset {table_name: $table})
            WHERE a.properties CONTAINS $value
          }
        `;
      }
    }
  }
  
  // Execute and return
  const results = await neo4jClient.run(query, params);
  return results;
}
```

#### Property Values Resolver
```javascript
propertyValues: async (_, { tableName, fieldName, limit }) => {
  // Extract unique values from JSON properties
  const query = `
    MATCH (a:Asset {table_name: $tableName})
    WITH a, apoc.convert.fromJsonMap(a.properties) as props
    WHERE props[$fieldName] IS NOT NULL
    WITH props[$fieldName] as value, count(DISTINCT a.session_id) as sessionCount
    RETURN value, sessionCount
    ORDER BY sessionCount DESC
    LIMIT $limit
  `;
  
  const results = await neo4jClient.run(query, { tableName, fieldName, limit });
  return { tableName, fieldName, values: results };
}
```

### Filter System

The API supports complex filtering through the `FilterInput` type:

```graphql
input FilterInput {
  field: String!           # Field to filter on
  operator: FilterOperator! # EQUALS, CONTAINS, IN, etc.
  value: JSON!             # Filter value
  table: String            # Table context
  database: String         # Database context
}
```

Filters are processed hierarchically:
1. Session-level filters (task, location, collector)
2. Asset-level filters (properties within tables)
3. Cross-reference filters (related assets)

---

## 5. Frontend Architecture

### Technology Stack

- **React 18** - UI framework
- **TypeScript** - Type safety
- **Apollo Client** - GraphQL client with caching
- **TanStack Query** - Additional query management
- **Zustand** - State management
- **Tailwind CSS** - Styling

### Component Structure

```
src/
├── components/
│   ├── discovery/        # Asset discovery UI
│   ├── filters/          # Filter components
│   ├── sessions/         # Session management
│   ├── results/          # Results display
│   └── tables/           # Table views
├── hooks/
│   ├── useAssetDiscovery.ts     # Asset discovery logic
│   ├── useEnhancedFilters.ts    # Filter management
│   └── useQueryGeneration.ts    # SQL generation
├── services/
│   ├── graphqlClient.ts         # Apollo configuration
│   └── queryBuilder.ts          # BigQuery SQL builder
└── types/                       # TypeScript definitions
```

### Data Fetching Pattern

#### Apollo Client Configuration
```typescript
const apolloClient = new ApolloClient({
  uri: 'http://localhost:4000/graphql',
  cache: new InMemoryCache({
    typePolicies: {
      Session: { keyFields: ['session_id'] },
      Asset: { keyFields: ['id', 'session_id'] },
      Table: { keyFields: ['name'] }
    }
  })
});
```

#### Hook-Based Data Access
```typescript
// Custom hook for asset discovery
export function useAssetDiscovery(tableName: string) {
  const { data, loading, error } = useQuery(GET_TABLE_ASSETS, {
    variables: { tableName },
    fetchPolicy: 'cache-first'
  });
  
  // Process and categorize assets
  const categories = useMemo(() => {
    // Group by type, sort by count
    // Extract schemas and sample values
  }, [data]);
  
  return { categories, loading, error };
}
```

### BigQuery SQL Generation

The frontend generates optimized BigQuery SQL from filters:

```typescript
class QueryBuilder {
  generateCrossTableQuery(config: QueryBuilderConfig): GeneratedQuery {
    // 1. Build SELECT clause with key fields
    // 2. Build FROM clause with JOINs on session_id
    // 3. Build WHERE clause from filters
    // 4. Add LIMIT and OFFSET
    
    return {
      sql: generatedSQL,
      tables: usedTables,
      optimizationHints: hints
    };
  }
}
```

### Filter Management

Filters are managed through a hierarchical system:

```typescript
interface FilterSet {
  sessionFilters: SessionFilter[];      // Top-level session filters
  assetFilters: Map<string, Filter[]>;  // Per-table asset filters
  crossReferences: CrossReference[];    // Cross-table references
}
```

---

## 6. Data Flow Patterns

### Session-Based Organization

All data is organized around sessions:

```
Session
├── Metadata (task, location, collector)
├── Assets (snapshots from this session)
│   ├── robot_tasks_database_v1
│   ├── spot_db_v2
│   └── collection_metadata_v6
└── References (cross-asset links)
```

### Entity Evolution Tracking

Entities track objects across sessions:

```
Entity: "robot-001"
├── Session 1: Asset{state: "idle"}
├── Session 2: Asset{state: "moving"}
└── Session 3: Asset{state: "complete"}
```

### Cross-Reference Resolution

Assets can reference other assets within the same session:

```cypher
// Asset A references Asset B
(a:Asset)-[:REFERENCES {field: "related_robot"}]->(b:Asset)
```

### Query Optimization Patterns

1. **Index Usage**: All queries start with indexed lookups
2. **Relationship Traversal**: Use specific relationships for performance
3. **JSON Parsing**: Minimize JSON parsing in queries
4. **Caching**: Apollo Client caches at multiple levels

---

## 7. Schema Management

### Schema Versioning Strategy

Tables follow semantic versioning with major version in the name:

```
robot_tasks_database_v1  → Schema 1.0.0, 1.0.1, 1.1.0
robot_tasks_database_v2  → Schema 2.0.0, 2.1.0
```

### Schema Discovery Process

1. **GCS Integration**: Fetch schemas from Google Cloud Storage
2. **Version Resolution**: Find highest semantic version per major version
3. **Field Extraction**: Parse Avro schemas for field definitions
4. **Metadata Enrichment**: Add searchability, filterability flags

### Schema Evolution Handling

```cypher
// Schema evolution chain
(s1:Schema {version: "1.0.0"})-[:EVOLVED_TO]->(s2:Schema {version: "1.1.0"})

// Table succession
(t1:Table {name: "table_v1"})-[:SUPERSEDED_BY]->(t2:Table {name: "table_v2"})
```

### Field Type Mapping

Avro types are mapped to filter types:

| Avro Type | Filter Type | UI Component |
|-----------|-------------|--------------|
| string    | string      | Text input   |
| enum      | enum        | Dropdown     |
| array     | array       | Multi-select |
| boolean   | boolean     | Checkbox     |
| record    | object      | Nested form  |

---

## 8. Transaction and Consistency Model

### Transaction Isolation Issue

Current architecture has a transaction isolation challenge:

```javascript
// Problem: EntityResolver uses separate session
class EntityResolver {
  async findOrCreateEntity() {
    const session = this.driver.session(); // Separate session!
    // Creates entity not visible to main transaction
  }
}

// Main ingestion uses transaction
const tx = mainSession.beginTransaction();
// Cannot see entities created by EntityResolver
```

### Solution Architecture

Pass transaction to EntityResolver:

```javascript
class EntityResolver {
  async resolveEntity(assetData, tableName, sessionId, tx) {
    // Use passed transaction instead of new session
    const result = await tx.run(`
      MERGE (e:Entity {entity_id: $entityId})
      ON CREATE SET e.canonical_name = $name
      RETURN e
    `);
  }
}
```

### Consistency Guarantees

1. **Session Atomicity**: All data for a session is committed atomically
2. **Reference Integrity**: Cross-references only within same session
3. **Entity Uniqueness**: Entities unique per table/name combination
4. **Schema Immutability**: Schemas are immutable once created

### Performance Considerations

1. **Batch Processing**: Process sessions sequentially to avoid deadlocks
2. **Index Usage**: All queries use indexes for initial node lookup
3. **JSON Storage**: Properties stored as JSON to avoid Property node explosion
4. **Relationship Limits**: Bidirectional relationships for query flexibility

---

## Appendix: Key Design Decisions

### Why JSON Properties?

Instead of creating individual Property nodes:
- **Performance**: Avoids node explosion (millions of Property nodes)
- **Flexibility**: Easy to add new fields without schema changes
- **Querying**: Can still query JSON with Neo4j functions
- **Storage**: More efficient storage in Neo4j

### Why Bidirectional Relationships?

Both `IN_SESSION` and `HAS_ASSET` exist because:
- **GraphQL Flexibility**: Different queries traverse different directions
- **Performance**: Avoid relationship direction checks
- **Clarity**: Explicit relationships improve query readability

### Why Entity-Asset Separation?

- **Temporal Tracking**: Track objects across time
- **Immutability**: Assets are immutable snapshots
- **Analytics**: Can analyze object evolution
- **Deduplication**: Avoid storing redundant identity data

### Why Schema Versioning in Table Names?

- **Backward Compatibility**: Old sessions keep working
- **Clear Separation**: Different schemas are different tables
- **Migration Path**: Can run old and new versions in parallel
- **Query Optimization**: No need to check schema version per query

---

## Conclusion

DataHub's architecture provides a robust, scalable solution for exploring BigQuery session data through a graph model. The combination of Neo4j's graph capabilities, GraphQL's type safety, and React's responsive UI creates a powerful data exploration platform. The JSON property storage strategy and entity-asset separation provide both flexibility and performance, while the schema versioning system ensures data integrity across evolution.

Key strengths:
- **Graph Model**: Natural representation of relationships
- **Type Safety**: End-to-end type safety with GraphQL/TypeScript
- **Flexibility**: JSON properties allow schema evolution
- **Performance**: Optimized indexes and query patterns
- **Scalability**: Can handle millions of assets across thousands of sessions

Areas for continued improvement:
- Transaction isolation fixes for entity resolution
- Enhanced caching strategies
- Query optimization for complex filters
- Schema migration automation