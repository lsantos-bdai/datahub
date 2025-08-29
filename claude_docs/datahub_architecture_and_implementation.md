# DataHub internal architecture and implementation guide

## DataHub's entity/aspect model provides flexible metadata management

DataHub implements a sophisticated metadata architecture using an **entity/aspect model** that fundamentally differs from traditional graph databases like Neo4j. At its core, entities (datasets, users, dashboards) are composed of multiple **aspects** - atomic units of metadata that can be independently updated and versioned. This model uses **URNs** (Uniform Resource Names) as primary identifiers following the pattern `urn:li:entityType:id`, enabling strong typing and schema validation through **PDL** (Platform Data Language) schemas. The architecture supports both versioned aspects (maintaining complete history) and timeseries aspects (for analytics), with all changes tracked through **Metadata Change Proposals (MCPs)** and **Metadata Change Logs (MCLs)** for real-time synchronization across storage layers.

Unlike Neo4j's property graph model, DataHub abstracts relationships as foreign-key references within aspects marked with `@Relationship` annotations. This design choice enables schema-first validation, controlled evolution, and multi-backend storage optimization - storing primary data in MySQL/PostgreSQL, search indices in Elasticsearch, and optionally using Neo4j or Elasticsearch for graph traversal. The system maintains **eventual consistency** across these stores through Kafka-based event streaming, providing sub-second propagation of metadata changes while preserving a complete audit trail.

## User interface seamlessly translates metadata model to intuitive experiences

DataHub's React-based frontend architecture employs an **EntityRegistry pattern** that serves as the abstraction layer between the entity/aspect model and UI components. This registry, initialized in App.tsx and accessible via React Context, enables type-safe rendering where each entity provides standardized **profile pages** (comprehensive metadata views) and **preview components** (condensed cards for search and browse contexts). The UI automatically generates tabs and sections based on available aspects, with support for auto-rendering through PDL annotations like `@Aspect` with `autoRender: true` configurations.

The frontend communicates exclusively through **GraphQL**, with schemas automatically generated from PDL definitions during the build process. This creates a strongly-typed pipeline from backend models to TypeScript interfaces via `yarn run generate`. Search functionality leverages Elasticsearch for full-text queries with faceted navigation, while the **lineage visualization** uses React VX for interactive graph exploration, automatically downsampling when displaying over **100 entities** to maintain performance. The UI supports real-time updates through Kafka event streaming, with changes reflected within seconds across all connected clients.

## Creating custom entities requires PDL schema definitions and registration

Creating custom entities in DataHub follows a structured process that maintains schema consistency and type safety. First, define a **key aspect** in PDL that uniquely identifies your entity:

```pdl
namespace com.mycompany.metadata.key

@Aspect = { "name": "customEntityKey" }
record CustomEntityKey {
  @Searchable = { "fieldType": "KEYWORD", "enableAutocomplete": true }
  platform: string

  @Searchable = { "fieldType": "TEXT_PARTIAL", "enableAutocomplete": true }
  name: string
}
```

Next, create information aspects that attach to your entity:

```pdl
@Aspect = { "name": "customEntityInfo", "autoRender": true }
record CustomEntityInfo {
  @Searchable = { "fieldType": "TEXT_WITH_PARTIAL_MATCHING", "queryByDefault": true, "boostScore": 10.0 }
  displayName: string

  @Searchable = { "fieldType": "TEXT", "queryByDefault": true }
  description: optional string

  @Relationship = { "/*": { "name": "RelatedTo", "entityTypes": ["dataset", "dashboard"] } }
  relatedEntities: array[Urn] = []
}
```

Register the entity in `entity-registry.yaml`:

```yaml
entities:
  - name: customEntity
    keyAspect: customEntityKey
    aspects:
      - customEntityInfo
      - ownership
      - globalTags
```

Build and deploy using Gradle: `./gradlew :metadata-models-custom:build` followed by `./gradlew :metadata-models-custom:modelDeploy`. The system supports **versioned deployments** and maintains backward compatibility through careful schema evolution - allowing optional field additions but preventing breaking changes like field removals or type modifications.

## PDL files define strongly-typed schemas with rich annotations

PDL (Platform Data Language) serves as DataHub's schema definition language, providing a Protobuf-like syntax with Java-style annotations. PDL files must follow strict naming conventions where the filename matches the record name and the directory structure mirrors the namespace. Each PDL schema can include **primitive types** (int, string, boolean), **complex types** (array, map, union, record), and **special types** like Urn for entity references.

Key PDL annotations control metadata behavior:
- **@Aspect**: Marks a record as a metadata aspect with a unique name
- **@Searchable**: Enables Elasticsearch indexing with field types (KEYWORD, TEXT, URN)
- **@Relationship**: Creates graph edges between entities
- **@TimeseriesField**: Marks fields for time-based aggregation

The PDL compilation process (`./gradlew build`) generates Java classes, Avro schemas, and JSON documentation. Schema evolution follows **semantic versioning** with reverse versioning where version 0 is always the latest, and higher numbers represent older versions. The system enforces backward compatibility rules - new optional fields are allowed, but removing fields or changing types requires creating new aspects rather than modifying existing ones.

## GraphQL implementation auto-generates from PDL with comprehensive query patterns

DataHub's GraphQL layer is built on **graphql-java** with schemas automatically generated from PDL models during the build process. The schema generation workflow transforms GMS PDL models into GraphQL schema files located in `datahub-graphql-core/src/main/resources/`, which then generate Java POJOs for runtime execution. All entities extend a base `Entity` interface, enabling consistent query patterns across different metadata types.

Common query patterns include entity retrieval by URN, search with faceted filters, and lineage traversal:

```graphql
query searchAcrossEntities {
  searchAcrossEntities(input: {
    types: [DATASET, CHART]
    query: "*"
    orFilters: [{ and: [{ field: "platform", condition: EQUAL, values: ["snowflake"] }] }]
    start: 0
    count: 20
  }) {
    searchResults {
      entity { urn type }
    }
  }
}
```

The GraphQL implementation uses **DataLoader patterns** to prevent N+1 queries and implements extensive caching strategies. For performance optimization, the system supports scrolling APIs for deep pagination beyond **50 results** and provides search flags to disable unnecessary features like highlighting or aggregations. Authentication uses Bearer tokens with JWT validation, while authorization leverages DataHub's policy framework for fine-grained access control.

## Kafka enables real-time metadata synchronization across systems

DataHub's event-driven architecture centers on Apache Kafka for metadata change propagation. The system uses distinct topics for different event types: **MetadataChangeProposal_v1** for inbound update requests, **MetadataChangeLog_Versioned_v1** for committed versioned aspect changes (7-day retention), and **MetadataChangeLog_Timeseries_v1** for timeseries aspects (90-day retention). Failed proposals route to **FailedMetadataChangeProposal_v1** as a dead letter queue.

Events follow a PDL→Avro→JSON serialization path with schema registry integration. The MCP structure includes entity type, URN, change type (CREATE, UPSERT, DELETE, PATCH), aspect name, and the serialized aspect value. Processing guarantees **at-least-once delivery** with synchronous offset commits and automatic retry for transient failures. Configuration best practices include:

```properties
# Producer optimization
batch.size=65536
linger.ms=50
compression.type=snappy
acks=all
enable.idempotence=true

# Consumer configuration
fetch.min.bytes=50000
max.poll.records=500
session.timeout.ms=30000
```

The system maintains **per-partition ordering** for entity-level consistency, with events for the same entity always routing to the same partition. End-to-end propagation typically completes within **5 seconds**, enabling near-real-time metadata updates across all storage layers.

## Build and deployment supports Docker, Kubernetes, and cloud platforms

DataHub uses **Gradle** as its primary build system with Java 17 as the required runtime. The multi-module project structure supports individual component builds: `./gradlew :metadata-service:war:build` for the backend GMS, `./gradlew :datahub-frontend:dist` for the UI, and `./gradlew :metadata-ingestion:installDev` for the CLI tool. Docker builds use multi-stage Dockerfiles with BuildKit optimization.

Deployment options range from single-node Docker Compose for development to production Kubernetes clusters via Helm charts. The Helm deployment includes separate charts for prerequisites (Elasticsearch, MySQL, Kafka) and the main DataHub services:

```bash
helm repo add datahub https://helm.datahubproject.io/
helm install prerequisites datahub/datahub-prerequisites
helm install datahub datahub/datahub
```

Production infrastructure requirements scale with metadata volume:
- **Small** (<10k entities): 2 CPU, 4GB RAM for GMS; 3-node Elasticsearch cluster
- **Medium** (10k-100k): 4 CPU, 8GB RAM with 2-5 GMS replicas
- **Large** (100k+): 8 CPU, 16GB RAM with 3-10 replicas and managed database services

The system supports cloud-native deployments on AWS EKS, GCP GKE, and Azure AKS with appropriate autoscaling, monitoring via Prometheus/Grafana, and security configurations including OIDC authentication and mTLS between services.

## Data access patterns optimize for search and lineage over complex graph queries

DataHub implements a **multi-layered storage architecture** fundamentally different from Neo4j's native graph approach. Primary storage uses MySQL/PostgreSQL with a single `metadata_aspects_v2` table storing entities and aspects as JSON documents. Elasticsearch provides search indexing with per-entity-type indexes optimized for full-text search and faceted filtering. Graph relationships can be stored in either Elasticsearch (recommended) or Neo4j, with built-in migration tools to move from Neo4j to the Elasticsearch graph service.

Query execution follows three primary patterns: direct URN lookups for entity retrieval, Elasticsearch queries for search and discovery, and graph service calls for lineage traversal. Unlike Neo4j's Cypher language that excels at complex pattern matching and deep traversals, DataHub optimizes for **2-3 hop traversals** with automatic downsampling for entities with over **100 relationships**. The system implements the Lightning Cache for large result sets exceeding **300 assets**.

For organizations migrating from Neo4j, key considerations include:
- **Query complexity**: Complex Cypher queries may require application-level logic
- **Traversal depth**: DataHub efficiently handles only 2-3 hop traversals vs Neo4j's unlimited depth
- **Pattern matching**: No direct equivalent to Cypher's sophisticated pattern matching
- **Performance trade-offs**: DataHub excels at search and simple lookups but lacks Neo4j's graph algorithm capabilities

The recommended migration strategy involves cataloging existing Cypher queries by complexity, potentially maintaining a hybrid architecture where DataHub handles metadata cataloging and search while Neo4j manages complex graph computations, connected via API abstraction layers.

## Internal storage combines relational, search, and graph capabilities

DataHub's storage architecture distributes data across specialized backends for optimal performance. The **MySQL/PostgreSQL** primary store maintains the source of truth with full versioning history, using JSON columns for flexible schema evolution. The schema centers on the `metadata_aspects_v2` table with URN, aspect type, version, metadata JSON, system metadata, and audit fields. This design enables atomic aspect-level updates while preserving complete change history.

**Elasticsearch** indexes support full-text search, autocomplete, and aggregations with real-time synchronization from the primary store via MCL consumers. Index mappings are customized per entity type with careful field type selection - KEYWORD for exact matches, TEXT for full-text search, and specialized types for URNs and relationships. The dual-write pattern ensures consistency between storage layers.

Lineage is stored as aspects (`upstreamLineage` and `dataJobInputOutput`) with **column-level granularity** achieving 97-99% SQL parsing accuracy. The system supports table-level and column-level lineage across platforms, with transformation logic preserved in the metadata. Multi-hop lineage queries leverage either Elasticsearch aggregations or Neo4j traversals depending on the configured graph service, with performance optimizations like result caching and query timeouts for large graphs.

The architecture provides several advantages over pure graph databases: simpler operations with fewer specialized systems, superior search capabilities via Elasticsearch, better ecosystem integration with modern data stacks, and flexible JSON schema evolution. However, it trades off some graph-specific capabilities like complex algorithm execution, unlimited traversal depth, and native pattern matching that Neo4j provides. Organizations should evaluate whether their primary needs align with DataHub's strengths in metadata discovery and governance versus Neo4j's advantages in complex graph analytics.
