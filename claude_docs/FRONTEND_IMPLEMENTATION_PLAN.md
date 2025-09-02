# DataHub Robotics Frontend Implementation Plan

**Version**: 1.0  
**Date**: 2025-08-31  
**Author**: Claude  
**Status**: Planning Phase

---

## Executive Summary

This document outlines the complete plan for exposing robotics data through the DataHub frontend, building on the successful backend implementation of custom entities (roboticSession, roboticAsset, roboticEntity, roboticTable). The goal is to create a discoverable, searchable, and user-friendly interface for robotics data while maintaining integration with DataHub's existing UI patterns.

---

## Part 1: Architecture Overview & What We Built

### Current DataHub Architecture

DataHub follows a three-tier architecture:

```
┌─────────────────────────────────────────────────────────────┐
│                     DataHub Frontend                        │
│                  (React + TypeScript + Ant Design)          │
└─────────────────────────────────────────────────────────────┘
                              │
                    GraphQL & REST APIs
                              │
┌─────────────────────────────────────────────────────────────┐
│                      GMS Backend                            │
│              (Spring Boot + Java + GraphQL)                 │
└─────────────────────────────────────────────────────────────┘
                              │
                    Storage & Search Layer
                              │
┌─────────────────────────────────────────────────────────────┐
│   MySQL (Metadata)  │  Elasticsearch (Search)  │  Kafka     │
└─────────────────────────────────────────────────────────────┘
```

### What We Added to the Stack

#### 1. **Custom Entity Types** (PDL Schemas)
We defined four new entity types in the metadata model:

- **roboticSession**: Recording sessions with metadata and collection properties
- **roboticAsset**: Individual assets with complex JSON properties from various tables
- **roboticEntity**: Persistent entities across sessions
- **roboticTable**: Schema containers for Avro definitions

#### 2. **Entity Registry Configuration**
Extended `entity-registry.yml` to register our custom entities with appropriate aspects:

```yaml
- name: roboticSession
  aspects: [roboticSessionInfo, status, upstreamLineage, browsePaths, structuredProperties]
  
- name: roboticAsset  
  aspects: [roboticAssetInfo, upstreamLineage, browsePaths, structuredProperties]
  
- name: roboticEntity
  aspects: [roboticEntityInfo, upstreamLineage, browsePaths, structuredProperties]
  
- name: roboticTable
  aspects: [roboticTableInfo, schemaMetadata, status, upstreamLineage, browsePaths]
```

#### 3. **Custom Ingestion Sources**
Created Python-based ingestion sources:

- **robotics-session**: Ingests JSON session data, creates entities and relationships
- **robotics-schema**: Fetches Avro schemas from GCS, creates roboticTable entities

#### 4. **Custom Docker Images**
Built specialized Docker images with our entities baked in:

- `datahub-gms-robotics:latest` - GMS with custom entity support
- `datahub-upgrade-robotics:latest` - Upgrade service with entity migrations

#### 5. **Data Flow Architecture**

```
JSON Files → Python Ingestion → GMS APIs → DataHub Storage
     ↓              ↓                ↓              ↓
Session Data   Parse & Map    Create MCPs    Store in MySQL
Asset Props    Build URNs     Send to GMS    Index in ES
                              Via REST
```

---

## Part 2: Current State Analysis

### Successfully Ingested Data

As of 2025-08-31, we have:

| Entity Type | Count | Description |
|------------|-------|-------------|
| roboticSession | 50+ | Recording sessions with metadata |
| roboticAsset | 1400+ | Assets with complex JSON properties |
| roboticEntity | 490+ | Persistent entities across sessions |
| roboticTable | Multiple | Schema definitions from GCS |

### Data Characteristics

1. **Session Metadata**: Timestamps, organization, bag files, version info
2. **Asset Properties**: Complex nested JSON from 20+ different tables
3. **Entity Tracking**: Persistent IDs with lineage relationships
4. **Schema Definitions**: Avro schemas for property validation and UI generation

### What's Working

- ✅ Custom entities appear in DataHub search
- ✅ Basic entity pages render with metadata
- ✅ GraphQL queries return entity data
- ✅ Lineage relationships are established
- ✅ Structured properties are attached
- ✅ REST APIs function correctly

### What Needs Frontend Work

- ❌ Custom entity detail pages (using default dataset view)
- ❌ Property-based search interface
- ❌ Schema-driven filter generation
- ❌ Session discovery workflows
- ❌ Asset property visualization
- ❌ Cross-entity navigation

---

## Part 3: Frontend Implementation Strategy

### Design Principles

1. **Consistency**: Follow DataHub's existing UI patterns
2. **Discoverability**: Make robotics data easily searchable
3. **Performance**: Optimize for large property sets
4. **Extensibility**: Build reusable components
5. **User Experience**: Focus on robotics team workflows

### Key User Workflows

1. **Session Discovery**
   - Search by date range, organization, metadata
   - Filter by asset properties (e.g., "find sessions with black Spots")
   - Browse related entities and lineage

2. **Asset Investigation**
   - View all properties for an asset
   - Compare assets across sessions
   - Track entity persistence

3. **Schema Exploration**
   - Browse available tables and fields
   - Understand property structures
   - Generate appropriate filters

### UI Component Architecture

```
RoboticsApp
├── SessionExplorer
│   ├── SessionSearchBar
│   ├── SessionFilters
│   │   ├── DateRangePicker
│   │   ├── MetadataFilters
│   │   └── AssetPropertyFilters (dynamic)
│   ├── SessionResultsList
│   └── SessionDetailView
│       ├── SessionMetadata
│       ├── AssetList
│       └── EntityLineage
├── AssetBrowser
│   ├── AssetSearchBar
│   ├── PropertyFilters (schema-driven)
│   ├── AssetGrid
│   └── AssetDetailView
│       ├── PropertyViewer (JSON)
│       ├── RelatedSessions
│       └── EntityInfo
└── SchemaExplorer
    ├── TableList
    ├── SchemaViewer
    └── FilterGenerator
```

---

## Part 4: Technical Implementation Details

### 1. GraphQL Schema Extensions

```graphql
extend type Query {
  # Find sessions by asset properties
  findSessionsByAssetProperties(
    input: AssetPropertySearchInput!
  ): SessionSearchResults!
  
  # Get unique property values for filtering
  getPropertyValues(
    tableName: String!
    fieldPath: String!
  ): PropertyValueAggregation!
  
  # Get robotics entity details
  getRoboticSession(urn: String!): RoboticSession
  getRoboticAsset(urn: String!): RoboticAsset
  getRoboticEntity(urn: String!): RoboticEntity
  getRoboticTable(urn: String!): RoboticTable
}

input AssetPropertySearchInput {
  filters: [PropertyFilter!]!
  dateRange: DateRange
  limit: Int = 100
  offset: Int = 0
}

input PropertyFilter {
  tableName: String!
  fieldPath: String!
  operator: FilterOperator!
  value: String!
}

enum FilterOperator {
  EQUALS
  CONTAINS
  IN
  GREATER_THAN
  LESS_THAN
}

type SessionSearchResults {
  sessions: [RoboticSession!]!
  totalCount: Int!
  facets: [PropertyFacet!]!
}
```

### 2. React Component Structure

#### Custom Entity Pages

```typescript
// src/app/entity/roboticSession/RoboticSessionProfile.tsx
export const RoboticSessionProfile: React.FC<{ urn: string }> = ({ urn }) => {
  const { data, loading } = useGetRoboticSessionQuery({ variables: { urn } });
  
  return (
    <EntityProfile>
      <SessionHeader session={data?.roboticSession} />
      <Tabs>
        <Tab key="overview" label="Overview">
          <SessionMetadata />
          <StructuredProperties />
        </Tab>
        <Tab key="assets" label="Assets">
          <AssetExplorer sessionUrn={urn} />
        </Tab>
        <Tab key="lineage" label="Lineage">
          <LineageVisualization />
        </Tab>
      </Tabs>
    </EntityProfile>
  );
};
```

#### Property-Based Search

```typescript
// src/app/search/robotics/PropertySearchBuilder.tsx
export const PropertySearchBuilder: React.FC = () => {
  const [filters, setFilters] = useState<PropertyFilter[]>([]);
  const { data: schemas } = useGetRoboticTablesQuery();
  
  const generateFilterUI = (schema: SchemaMetadata) => {
    return schema.fields.map(field => {
      switch(field.type) {
        case 'enum':
          return <Select options={field.enumValues} />;
        case 'string':
          return <Input placeholder={field.description} />;
        case 'number':
          return <NumberRange />;
        default:
          return <Input />;
      }
    });
  };
  
  return (
    <FilterBuilder>
      {schemas?.map(schema => generateFilterUI(schema))}
    </FilterBuilder>
  );
};
```

### 3. Entity Registry Frontend Extension

```typescript
// src/app/entity/robotics/registry.ts
export const ROBOTICS_ENTITY_REGISTRY = {
  roboticSession: {
    type: EntityType.ROBOTIC_SESSION,
    icon: ExperimentOutlined,
    route: '/robotics/session/:urn',
    component: RoboticSessionProfile,
    searchConfig: {
      placeholder: 'Search sessions...',
      filters: ['date', 'organization', 'properties']
    }
  },
  roboticAsset: {
    type: EntityType.ROBOTIC_ASSET,
    icon: RobotOutlined,
    route: '/robotics/asset/:urn',
    component: RoboticAssetProfile,
    searchConfig: {
      placeholder: 'Search assets...',
      filters: ['table', 'properties']
    }
  }
};
```

### 4. Search Integration

```typescript
// src/app/search/robotics/RoboticsSearchPage.tsx
export const RoboticsSearchPage: React.FC = () => {
  const [searchMode, setSearchMode] = useState<'simple' | 'advanced'>('simple');
  
  return (
    <SearchLayout>
      <SearchModeToggle value={searchMode} onChange={setSearchMode} />
      
      {searchMode === 'simple' ? (
        <SimpleSearch entityTypes={['roboticSession', 'roboticAsset']} />
      ) : (
        <AdvancedSearch>
          <PropertySearchBuilder />
          <DateRangeFilter />
          <MetadataFilters />
        </AdvancedSearch>
      )}
      
      <SearchResults 
        renderItem={(item) => {
          switch(item.type) {
            case 'roboticSession':
              return <SessionCard session={item} />;
            case 'roboticAsset':
              return <AssetCard asset={item} />;
          }
        }}
      />
    </SearchLayout>
  );
};
```

---

## Part 5: Implementation Roadmap

### Phase 1: Foundation (Week 1)

| Task | Priority | Effort | Description |
|------|----------|--------|-------------|
| GraphQL Type Generation | P0 | 2d | Generate TypeScript types for custom entities |
| Entity Registry Frontend | P0 | 1d | Register robotics entities in frontend |
| Basic Entity Pages | P0 | 2d | Create profile pages for each entity type |
| Route Configuration | P0 | 1d | Set up routing for robotics entities |

### Phase 2: Core Features (Week 2)

| Task | Priority | Effort | Description |
|------|----------|--------|-------------|
| Session Search UI | P0 | 3d | Build session discovery interface |
| Asset Browser | P0 | 2d | Create asset browsing components |
| Property Viewer | P0 | 2d | JSON property visualization |
| Basic Filters | P1 | 1d | Date range and metadata filters |

### Phase 3: Advanced Search (Week 3)

| Task | Priority | Effort | Description |
|------|----------|--------|-------------|
| Property Search Builder | P0 | 3d | Dynamic filter generation from schemas |
| GraphQL Resolvers | P0 | 3d | Backend resolver implementation |
| Search Integration | P0 | 2d | Integrate with Elasticsearch |
| Faceted Search | P1 | 2d | Add facet aggregations |

### Phase 4: Polish & Optimization (Week 4)

| Task | Priority | Effort | Description |
|------|----------|--------|-------------|
| Performance Optimization | P1 | 2d | Query optimization, caching |
| UI Polish | P1 | 2d | Improve UX, add loading states |
| Documentation | P1 | 1d | User and developer docs |
| Testing | P0 | 3d | Unit and integration tests |

---

## Part 6: Technical Considerations

### Performance

1. **Large Property Sets**: Implement virtual scrolling for assets with many properties
2. **Search Optimization**: Use Elasticsearch aggregations for facets
3. **Caching Strategy**: Cache schema definitions and common queries
4. **Lazy Loading**: Load asset details on demand

### Security

1. **Access Control**: Respect DataHub's existing RBAC
2. **Data Validation**: Validate property queries to prevent injection
3. **Rate Limiting**: Implement rate limits for expensive queries

### Scalability

1. **Pagination**: Implement cursor-based pagination for large result sets
2. **Batch Operations**: Support bulk asset operations
3. **Async Processing**: Use background jobs for heavy computations

---

## Part 7: Migration from Existing UI

### Current State
- Users currently access data through default DataHub entity pages
- No custom filtering or property search
- Limited visibility into relationships

### Migration Strategy
1. **Parallel Deployment**: Deploy new UI alongside existing
2. **Feature Flags**: Gradually enable features for testing
3. **User Training**: Provide documentation and training
4. **Feedback Loop**: Iterate based on user feedback

---

## Part 8: Success Metrics

### Quantitative Metrics
- Search query response time < 500ms
- Page load time < 2s
- 90% of searches return relevant results
- Zero critical bugs in production

### Qualitative Metrics
- User satisfaction with discovery workflows
- Reduced time to find relevant sessions
- Improved data understanding
- Positive feedback from robotics team

---

## Part 9: Risks & Mitigations

| Risk | Impact | Probability | Mitigation |
|------|--------|-------------|------------|
| GraphQL performance issues | High | Medium | Implement DataLoader, optimize queries |
| Complex property queries slow | High | High | Add PostgreSQL JSONB, use materialized views |
| Schema changes break UI | Medium | Medium | Version schemas, backward compatibility |
| User adoption challenges | Medium | Low | Training, documentation, iterative improvement |

---

## Part 10: Next Steps

### Immediate Actions (This Week)
1. Set up frontend development environment
2. Generate TypeScript types from GraphQL schema
3. Create basic entity profile pages
4. Implement simple search functionality

### Short Term (Next 2 Weeks)
1. Build property search UI
2. Implement GraphQL resolvers
3. Integrate with Elasticsearch
4. Add filtering capabilities

### Long Term (Next Month)
1. Optimize performance
2. Add advanced features
3. Polish UI/UX
4. Deploy to production

---

## Appendix A: File Structure

```
datahub-web-react/src/
├── app/
│   ├── entity/
│   │   └── robotics/
│   │       ├── session/
│   │       │   ├── RoboticSessionProfile.tsx
│   │       │   ├── SessionMetadata.tsx
│   │       │   └── SessionAssets.tsx
│   │       ├── asset/
│   │       │   ├── RoboticAssetProfile.tsx
│   │       │   ├── AssetProperties.tsx
│   │       │   └── AssetLineage.tsx
│   │       ├── entity/
│   │       │   └── RoboticEntityProfile.tsx
│   │       └── table/
│   │           └── RoboticTableProfile.tsx
│   ├── search/
│   │   └── robotics/
│   │       ├── RoboticsSearchPage.tsx
│   │       ├── PropertySearchBuilder.tsx
│   │       └── SearchResults.tsx
│   └── shared/
│       └── robotics/
│           ├── PropertyViewer.tsx
│           ├── FilterBuilder.tsx
│           └── utils.ts
└── graphql/
    └── robotics/
        ├── queries.graphql
        └── mutations.graphql
```

---

## Appendix B: GraphQL Queries

### Get Session with Assets

```graphql
query GetRoboticSession($urn: String!) {
  roboticSession(urn: $urn) {
    urn
    info {
      sessionId
      timestamp
      organization
      version
    }
    assets {
      edges {
        node {
          urn
          info {
            tableName
            properties
          }
        }
      }
    }
    structuredProperties {
      properties {
        key
        value
      }
    }
  }
}
```

### Search Sessions by Properties

```graphql
query FindSessionsByProperties($input: AssetPropertySearchInput!) {
  findSessionsByAssetProperties(input: $input) {
    sessions {
      urn
      info {
        sessionId
        timestamp
      }
      matchedAssets {
        tableName
        matchedProperties
      }
    }
    totalCount
    facets {
      fieldPath
      values {
        value
        count
      }
    }
  }
}
```

---

## Revision History

| Date | Version | Changes | Author |
|------|---------|---------|--------|
| 2025-08-31 | 1.0 | Initial creation with comprehensive plan | Claude |

---

_This document is a living document and will be updated as implementation progresses._