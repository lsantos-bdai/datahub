# Implementation Strategies for findSessionsByAssetProperties

## Executive Summary

The `findSessionsByAssetProperties` resolver is the critical component that enables the core functionality of finding robotics sessions based on properties of their associated assets (e.g., "find all sessions with Spot robots having firmware > 4.1.1"). This document presents five comprehensive strategies for implementing this functionality using DataHub's available tools and architecture.

## Core Requirement

**Query Pattern**: Users need to find sessions through asset property matching
```
User Query: "Find sessions with Spot robots having firmware v4_1_1 AND props with color='mauve'"
    ↓
1. Query spot_db_v1 assets for firmware="v4_1_1"
2. Query props_db_v1 assets for color="mauve"
3. Find sessions containing BOTH types of matching assets
4. Return session list with metadata
```

## Strategy 1: Elasticsearch-Based with Custom Mapping (Recommended for MVP)

### Overview
Leverage DataHub's native Elasticsearch integration by storing asset properties in a searchable format using the customProperties field.

### Implementation Approach

1. **Data Storage**:
   - Store JSON properties as flattened key-value pairs in customProperties
   - Format: `"firmware=v4_1_1"`, `"color=mauve"`
   - Maintain table name in a searchable field

2. **Query Execution**:
   ```java
   public class FindSessionsByAssetPropertiesResolver 
       implements DataFetcher<CompletableFuture<SessionSearchResult>> {
       
       private final EntityClient entityClient;
       private final SearchClient searchClient;
       
       @Override
       public CompletableFuture<SessionSearchResult> get(DataFetchingEnvironment env) {
           List<AssetPropertyFilter> filters = env.getArgument("assetFilters");
           
           return CompletableFuture.supplyAsync(() -> {
               Set<String> matchingSessions = new HashSet<>();
               
               for (AssetPropertyFilter filter : filters) {
                   // Step 1: Search for assets with matching properties
                   String searchQuery = String.format("%s=%s", 
                       filter.getProperty(), filter.getValue());
                   
                   SearchResult assets = searchClient.searchAcrossEntities(
                       List.of("roboticAsset"),
                       searchQuery,
                       buildFilter("tableName", filter.getTableName()),
                       0, 1000
                   );
                   
                   // Step 2: Get parent sessions via lineage
                   for (SearchEntity asset : assets.getEntities()) {
                       LineageResult lineage = entityClient.getLineage(
                           asset.getEntity(),
                           LineageDirection.UPSTREAM,
                           0, 1
                       );
                       
                       // Extract session URNs from lineage
                       matchingSessions.addAll(extractSessions(lineage));
                   }
               }
               
               // Step 3: Return aggregated results
               return buildSessionResult(matchingSessions);
           });
       }
   }
   ```

3. **GraphQL Schema**:
   ```graphql
   extend type Query {
     findSessionsByAssetProperties(
       assetFilters: [AssetPropertyFilter!]!
       sessionFilters: SessionFilter
       limit: Int = 100
       offset: Int = 0
     ): RoboticSessionConnection!
   }
   
   input AssetPropertyFilter {
     tableName: String!     # e.g., "spot_db_v1"
     property: String!      # e.g., "firmware"
     operator: FilterOperator!
     value: JSON!
   }
   ```

### Pros
- Uses DataHub's native search infrastructure
- No additional dependencies
- Good performance for simple equality queries
- Quick to implement

### Cons
- Limited JSON query capabilities (no nested object queries)
- Requires property flattening during ingestion
- Wildcards and complex operators limited

## Strategy 2: Hybrid with PostgreSQL JSONB Extension

### Overview
Maintain a shadow PostgreSQL table with JSONB columns for complex JSON queries while keeping DataHub as the source of truth.

### Implementation Approach

1. **Database Schema**:
   ```sql
   CREATE TABLE asset_properties (
     urn TEXT PRIMARY KEY,
     entity_urn TEXT NOT NULL,
     session_urn TEXT NOT NULL,
     table_name TEXT NOT NULL,
     properties JSONB NOT NULL,
     created_at TIMESTAMP DEFAULT NOW(),
     updated_at TIMESTAMP DEFAULT NOW()
   );
   
   -- Indexes for performance
   CREATE INDEX idx_table_name ON asset_properties(table_name);
   CREATE INDEX idx_session_urn ON asset_properties(session_urn);
   CREATE GIN INDEX idx_properties ON asset_properties(properties);
   ```

2. **Sync Mechanism via Kafka Consumer**:
   ```java
   @Component
   public class AssetPropertySyncConsumer {
       @KafkaListener(topics = "MetadataChangeLog_Versioned_v1")
       public void consumeMetadataChange(ConsumerRecord<String, GenericRecord> record) {
           if (isRoboticAsset(record)) {
               RoboticAssetInfo assetInfo = parseAssetInfo(record);
               
               // Sync to PostgreSQL
               jdbcTemplate.update(
                   "INSERT INTO asset_properties (urn, entity_urn, session_urn, table_name, properties) " +
                   "VALUES (?, ?, ?, ?, ?::jsonb) " +
                   "ON CONFLICT (urn) DO UPDATE SET properties = EXCLUDED.properties",
                   assetInfo.getUrn(),
                   assetInfo.getEntityUrn(),
                   assetInfo.getSessionUrn(),
                   assetInfo.getTableName(),
                   assetInfo.getProperties()
               );
           }
       }
   }
   ```

3. **Query Implementation**:
   ```java
   public class PostgresAssetPropertyResolver {
       public Set<String> findSessionsByProperties(List<AssetPropertyFilter> filters) {
           StringBuilder sql = new StringBuilder();
           sql.append("SELECT DISTINCT session_urn FROM asset_properties WHERE ");
           
           List<String> conditions = new ArrayList<>();
           for (AssetPropertyFilter filter : filters) {
               String condition = buildJsonCondition(filter);
               conditions.add(String.format(
                   "(table_name = '%s' AND properties @> '%s'::jsonb)",
                   filter.getTableName(),
                   condition
               ));
           }
           
           sql.append(String.join(" OR ", conditions));
           
           return jdbcTemplate.queryForList(sql.toString(), String.class)
               .stream()
               .collect(Collectors.toSet());
       }
       
       private String buildJsonCondition(AssetPropertyFilter filter) {
           // Handle different operators
           switch (filter.getOperator()) {
               case EQUALS:
                   return String.format("{\"%s\": \"%s\"}", 
                       filter.getProperty(), filter.getValue());
               case CONTAINS:
                   // Use @? operator for complex queries
                   return String.format("@? '$.%s[*] ? (@ == \"%s\")'", 
                       filter.getProperty(), filter.getValue());
               case GREATER_THAN:
                   // Use @@ operator for comparisons
                   return String.format("@@ '$.%s > %s'", 
                       filter.getProperty(), filter.getValue());
               default:
                   throw new UnsupportedOperationException();
           }
       }
   }
   ```

### Pros
- Powerful JSON querying with PostgreSQL operators
- Excellent performance with GIN indexes
- Supports complex nested queries
- Can handle arrays and numeric comparisons

### Cons
- Additional infrastructure (PostgreSQL)
- Sync complexity and potential lag
- Data duplication

## Strategy 3: Custom GraphQL Resolver with In-Memory Processing

### Overview
Load and process assets entirely within the GraphQL resolver using DataHub's EntityClient, performing filtering in application memory.

### Implementation Approach

```java
public class InMemoryAssetPropertyResolver 
    implements DataFetcher<CompletableFuture<SessionSearchResult>> {
    
    private final EntityClient entityClient;
    private static final int BATCH_SIZE = 100;
    
    @Override
    public CompletableFuture<SessionSearchResult> get(DataFetchingEnvironment env) {
        List<AssetPropertyFilter> filters = env.getArgument("assetFilters");
        
        return CompletableFuture.supplyAsync(() -> {
            Map<String, Set<String>> tableToSessions = new HashMap<>();
            
            for (AssetPropertyFilter filter : filters) {
                // Step 1: Get all assets of this table type
                Set<String> matchingAssets = findMatchingAssets(filter);
                
                // Step 2: Get sessions for matching assets
                Set<String> sessions = getSessionsForAssets(matchingAssets);
                
                tableToSessions.put(filter.getTableName(), sessions);
            }
            
            // Step 3: Intersect results based on filter logic
            return buildIntersectedResult(tableToSessions);
        });
    }
    
    private Set<String> findMatchingAssets(AssetPropertyFilter filter) {
        Set<String> matchingAssets = new HashSet<>();
        String scrollId = null;
        
        do {
            // Fetch batch of assets
            ScrollResult result = entityClient.scrollAcrossEntities(
                List.of("roboticAsset"),
                String.format("tableName:\"%s\"", filter.getTableName()),
                null,
                scrollId,
                BATCH_SIZE
            );
            
            // Filter by properties in memory
            for (SearchEntity entity : result.getEntities()) {
                RoboticAssetInfo info = getAssetInfo(entity.getEntity());
                Map<String, Object> properties = parseJson(info.getProperties());
                
                if (matchesFilter(properties, filter)) {
                    matchingAssets.add(entity.getEntity());
                }
            }
            
            scrollId = result.getScrollId();
        } while (scrollId != null);
        
        return matchingAssets;
    }
    
    private boolean matchesFilter(Map<String, Object> properties, AssetPropertyFilter filter) {
        Object value = getNestedValue(properties, filter.getProperty());
        
        switch (filter.getOperator()) {
            case EQUALS:
                return Objects.equals(value, filter.getValue());
            case CONTAINS:
                if (value instanceof List) {
                    return ((List<?>) value).contains(filter.getValue());
                }
                return false;
            case GREATER_THAN:
                if (value instanceof Comparable && filter.getValue() instanceof Comparable) {
                    return ((Comparable) value).compareTo(filter.getValue()) > 0;
                }
                return false;
            default:
                return false;
        }
    }
}
```

### Pros
- Full control over filtering logic
- No infrastructure changes needed
- Can handle any JSON structure
- Easy to debug and test

### Cons
- Poor performance at scale (loads all assets into memory)
- High memory consumption
- Network overhead fetching all assets
- Not suitable for large datasets

## Strategy 4: Structured Properties with Dynamic Registration

### Overview
Dynamically create DataHub structured properties for frequently queried asset fields based on Avro schema analysis.

### Implementation Approach

1. **Schema Analysis and Property Registration**:
   ```python
   class StructuredPropertyManager:
       def register_asset_properties(self, table_name: str, avro_schema: dict):
           """Analyze schema and register structured properties for key fields"""
           
           # Identify frequently queried fields
           key_fields = self.identify_key_fields(avro_schema)
           
           for field in key_fields:
               if self.should_create_property(field):
                   property_urn = f"urn:li:structuredProperty:io.robotics.{table_name}.{field.name}"
                   
                   # Create structured property
                   self.datahub_client.emit_mcp(
                       MetadataChangeProposalWrapper(
                           entityUrn=property_urn,
                           aspect=StructuredPropertyDefinition(
                               qualifiedName=f"io.robotics.{table_name}.{field.name}",
                               displayName=field.display_name,
                               valueType=self.map_avro_to_datahub_type(field.type),
                               allowedValues=field.enum_values if field.is_enum else None,
                               entityTypes=["roboticAsset"],
                               cardinality="SINGLE"
                           )
                       )
                   )
       
       def identify_key_fields(self, schema: dict) -> List[Field]:
           """Identify fields that should be searchable"""
           key_fields = []
           
           for field in schema.get("fields", []):
               # Register enums, common field names, and annotated fields
               if (field.get("type") == "enum" or 
                   field.get("name") in COMMON_SEARCH_FIELDS or
                   field.get("searchable", False)):
                   key_fields.append(field)
           
           return key_fields
   ```

2. **Ingestion with Structured Properties**:
   ```python
   def ingest_asset_with_properties(self, asset_data: dict, table_name: str):
       asset_urn = f"urn:li:roboticAsset:{asset_data['id']}"
       
       # Extract structured properties
       structured_props = {}
       for field_name, field_value in asset_data.items():
           property_urn = f"urn:li:structuredProperty:io.robotics.{table_name}.{field_name}"
           if self.is_registered_property(property_urn):
               structured_props[property_urn] = field_value
       
       # Emit asset with structured properties
       self.datahub_client.emit_mcp(
           MetadataChangeProposalWrapper(
               entityUrn=asset_urn,
               aspect=StructuredProperties(
                   properties=structured_props
               )
           )
       )
   ```

3. **Query Using Native DataHub Filters**:
   ```graphql
   query findSessions {
     searchAcrossEntities(
       input: {
         types: [ROBOTIC_ASSET]
         query: "*"
         orFilters: [
           {
             and: [
               {
                 field: "structuredProperties.io.robotics.spot_db_v1.firmware"
                 condition: EQUAL
                 values: ["v4_1_1"]
               }
             ]
           }
         ]
       }
     ) {
       searchResults {
         entity {
           ... on RoboticAsset {
             upstream {
               ... on RoboticSession {
                 urn
               }
             }
           }
         }
       }
     }
   }
   ```

### Pros
- Native DataHub support with UI integration
- Good performance using Elasticsearch
- Automatic faceting and aggregation
- Type-safe with schema validation

### Cons
- Limited to predefined fields
- Schema changes require re-registration
- Cannot handle arbitrary JSON queries
- May hit structured property limits

## Strategy 5: Graph Service with Neo4j Sidecar

### Overview
Maintain a dedicated Neo4j instance optimized for asset property queries, synchronized via Kafka.

### Implementation Approach

1. **Neo4j Schema**:
   ```cypher
   // Create constraints and indexes
   CREATE CONSTRAINT asset_id ON (a:Asset) ASSERT a.id IS UNIQUE;
   CREATE INDEX asset_table_name FOR (a:Asset) ON (a.table_name);
   CREATE INDEX session_id FOR (s:Session) ASSERT s.session_id IS UNIQUE;
   
   // Relationship
   CREATE CONSTRAINT ON ()-[r:IN_SESSION]-() ASSERT exists(r.timestamp);
   ```

2. **Sync Consumer**:
   ```java
   @Component
   public class Neo4jAssetSyncConsumer {
       private final Driver neo4jDriver;
       
       @KafkaListener(topics = "MetadataChangeLog_Versioned_v1")
       public void syncToNeo4j(ConsumerRecord<String, GenericRecord> record) {
           if (isRoboticAsset(record)) {
               RoboticAssetInfo asset = parseAsset(record);
               
               try (Session session = neo4jDriver.session()) {
                   session.writeTransaction(tx -> {
                       // Create or update asset with properties
                       tx.run(
                           "MERGE (a:Asset {id: $id}) " +
                           "SET a.table_name = $tableName, " +
                           "    a.properties = $properties, " +
                           "    a.updated_at = timestamp() " +
                           "WITH a " +
                           "MATCH (s:Session {session_id: $sessionId}) " +
                           "MERGE (a)-[:IN_SESSION]->(s)",
                           parameters(
                               "id", asset.getUrn(),
                               "tableName", asset.getTableName(),
                               "properties", asset.getProperties(),
                               "sessionId", asset.getSessionUrn()
                           )
                       );
                       return null;
                   });
               }
           }
       }
   }
   ```

3. **Query Implementation**:
   ```java
   public class Neo4jPropertyQueryService {
       public Set<String> findSessionsByAssetProperties(List<AssetPropertyFilter> filters) {
           try (Session session = driver.session()) {
               return session.readTransaction(tx -> {
                   StringBuilder cypher = new StringBuilder();
                   cypher.append("MATCH (s:Session) WHERE ");
                   
                   List<String> conditions = new ArrayList<>();
                   Map<String, Object> params = new HashMap<>();
                   
                   for (int i = 0; i < filters.size(); i++) {
                       AssetPropertyFilter filter = filters.get(i);
                       String paramPrefix = "filter" + i;
                       
                       conditions.add(String.format(
                           "EXISTS { " +
                           "  MATCH (a:Asset)-[:IN_SESSION]->(s) " +
                           "  WHERE a.table_name = $%s_table " +
                           "  AND a.properties.%s = $%s_value " +
                           "}",
                           paramPrefix, filter.getProperty(), paramPrefix
                       ));
                       
                       params.put(paramPrefix + "_table", filter.getTableName());
                       params.put(paramPrefix + "_value", filter.getValue());
                   }
                   
                   cypher.append(String.join(" AND ", conditions));
                   cypher.append(" RETURN DISTINCT s.session_id");
                   
                   Result result = tx.run(cypher.toString(), params);
                   return result.stream()
                       .map(record -> record.get("session_id").asString())
                       .collect(Collectors.toSet());
               });
           }
       }
   }
   ```

### Pros
- Excellent for complex graph queries
- Native JSON property support in Neo4j
- Can handle arbitrary property paths
- Good performance with proper indexes
- Supports complex pattern matching

### Cons
- Additional infrastructure (Neo4j)
- Sync complexity
- Operational overhead
- Data duplication

## Recommended Implementation Plan

### Phase 1: MVP with Strategy 1 (Weeks 1-2)
- Implement Elasticsearch-based resolver
- Flatten properties during ingestion
- Support basic equality queries
- Test with real data

**Success Criteria**: 
- Basic property queries work
- Response time < 2 seconds for simple queries
- Handles 50 sessions with 1,400 assets

### Phase 2: Enhanced Queries with Strategy 2 (Weeks 3-4)
- Add PostgreSQL JSONB support
- Implement Kafka sync consumer
- Support complex operators (contains, greater than)
- Add query optimization

**Success Criteria**:
- Complex JSON queries supported
- Response time < 1 second for most queries
- Handles nested properties and arrays

### Phase 3: Scale Optimization (Weeks 5-6)
- Implement caching layer
- Add query result pagination
- Optimize relationship traversal
- Consider Strategy 5 if needed

**Success Criteria**:
- Handles 10,000+ sessions
- Sub-second response for cached queries
- Supports concurrent users

## Critical Implementation Details

### 1. Wire the Resolver in GmsGraphQLEngine.java

```java
public class GmsGraphQLEngine {
    private void configureQueryResolvers(RuntimeWiring.Builder builder) {
        builder.type("Query", typeWiring -> typeWiring
            .dataFetcher("findSessionsByAssetProperties", 
                new FindSessionsByAssetPropertiesResolver(
                    this.entityClient,
                    this.searchClient,
                    this.assetPropertyService  // Custom service for property queries
                )
            )
        );
    }
}
```

### 2. GraphQL Schema Definition

```graphql
# In entity.graphql or custom robotics.graphql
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
  operator: FilterOperator!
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
```

### 3. Relationship Traversal Pattern

```java
private Set<String> traverseToSessions(Set<String> assetUrns) {
    Set<String> sessionUrns = new HashSet<>();
    
    for (String assetUrn : assetUrns) {
        // Use DataHub's lineage API
        LineageResult lineage = entityClient.getLineage(
            assetUrn,
            LineageDirection.UPSTREAM,
            0,  // offset
            1,  // depth - immediate parent only
            1000 // max results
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
```

### 4. Caching Strategy

```java
@Component
public class AssetPropertyCache {
    private final Cache<String, Set<String>> propertyToAssetsCache;
    private final Cache<String, String> assetToSessionCache;
    
    public AssetPropertyCache() {
        this.propertyToAssetsCache = Caffeine.newBuilder()
            .maximumSize(10_000)
            .expireAfterWrite(5, TimeUnit.MINUTES)
            .build();
            
        this.assetToSessionCache = Caffeine.newBuilder()
            .maximumSize(50_000)
            .expireAfterWrite(10, TimeUnit.MINUTES)
            .build();
    }
    
    public Set<String> getCachedAssets(String cacheKey) {
        return propertyToAssetsCache.getIfPresent(cacheKey);
    }
}
```

### 5. Performance Monitoring

```java
@Component
public class QueryPerformanceMonitor {
    private final MeterRegistry meterRegistry;
    
    public <T> T measureQuery(String queryType, Supplier<T> query) {
        return Timer.Sample.start(meterRegistry)
            .stop(meterRegistry.timer("asset.query.duration", 
                "type", queryType))
            .recordCallable(query);
    }
    
    public void recordQueryComplexity(int filterCount, int resultCount) {
        meterRegistry.counter("asset.query.complexity",
            "filters", String.valueOf(filterCount),
            "results", String.valueOf(resultCount)
        ).increment();
    }
}
```

## Testing Strategy

### Unit Tests
```java
@Test
public void testFindSessionsByAssetProperties() {
    // Given
    List<AssetPropertyFilter> filters = List.of(
        new AssetPropertyFilter("spot_db_v1", "firmware", EQUALS, "v4_1_1"),
        new AssetPropertyFilter("props_db_v1", "color", CONTAINS, "mauve")
    );
    
    // When
    SessionSearchResult result = resolver.get(mockEnvironment).get();
    
    // Then
    assertNotNull(result);
    assertTrue(result.getTotalCount() > 0);
    assertEquals("Expected session URN", result.getEdges().get(0).getNode().getUrn());
}
```

### Integration Tests
- Test with real Elasticsearch instance
- Verify relationship traversal
- Test pagination and sorting
- Validate filter combinations

### Performance Tests
- Load test with 10,000+ assets
- Measure query response times
- Test concurrent queries
- Monitor memory usage

## Conclusion

The implementation of `findSessionsByAssetProperties` is critical for the robotics discovery platform. Starting with Strategy 1 provides a quick MVP, while Strategy 2 offers the best balance of functionality and complexity for production use. The modular approach allows evolution based on actual usage patterns and performance requirements.

Key success factors:
1. Start simple with Elasticsearch
2. Add PostgreSQL JSONB for complex queries
3. Implement robust caching
4. Monitor performance closely
5. Be prepared to add Neo4j if graph patterns become complex

This multi-strategy approach ensures the system can handle current requirements while remaining flexible for future enhancements.