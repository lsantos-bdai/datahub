# DataHub Robotics Ingestion Guide

## Overview

This guide explains how to ingest robotics data into DataHub using custom entities and enable property-based discovery of sessions. The system supports ingesting session data with assets (robots, props, etc.) and searching for sessions based on asset properties.

## Key Features

- **Custom Entities**: roboticSession, roboticAsset, roboticEntity, roboticTable
- **Schema Ingestion**: Fetch Avro schemas from GCS and create schema metadata
- **Property Search**: Find sessions by asset properties (e.g., "props with color=black")
- **Property Flattening**: Optimized storage for Elasticsearch queries
- **Lineage Tracking**: Relationships between sessions, assets, and entities

## Setup

### 1. Build and Deploy Custom Entities

First, ensure your DataHub instance has the custom robotic entities deployed:

```bash
# From repository root
make build    # Builds custom Docker images with robotic entities
make up       # Starts DataHub with custom entities
```

### 2. Install Robotics Ingestion Package

```bash
# Activate virtual environment
source /home/lsantos/projects/datahub/datahub/.venv/bin/activate

# Install the package
make install
# Or directly:
cd metadata-ingestion && uv pip install -e .
```

### 3. Create Structured Properties

Create structured properties for session-level filtering:

```bash
make props
# Or directly:
python metadata-ingestion/examples/robotics/create_structured_properties.py
```

## Ingestion Workflow

### Step 1: Ingest Schemas (Optional but Recommended)

Ingest Avro schemas to create roboticTable entities with field definitions:

```bash
# Using configuration file
datahub ingest -c examples/robotics/schema_ingestion.yml

# Or with CLI parameters
datahub ingest \
  --source-type robotics.schema_source \
  --source-config '{
    "gcs_bucket": "schema-management-mle-sandbox-401920",
    "gcs_path_prefix": "bdai/ingestion",
    "project_id": "mle-sandbox-401920"
  }' \
  --sink-type datahub-rest \
  --sink-config '{"server": "http://localhost:8080"}'
```

This creates roboticTable entities with:
- Schema metadata for each table (spot_db_v1, props_db_v1, etc.)
- Field definitions for UI filter generation
- Version tracking

### Step 2: Ingest Session Data

Ingest the actual session data with assets:

```bash
# Using make command
make ingest

# Or using configuration file
datahub ingest -c examples/robotics/robotics_ingestion.yml

# Or with CLI parameters
datahub ingest \
  --source-type robotics-session \
  --source-config '{
    "data_path": "/home/lsantos/projects/datahub/datahub_testing/ingest_data",
    "include_properties": true,
    "batch_size": 100
  }' \
  --sink-type datahub-rest \
  --sink-config '{"server": "http://localhost:8080"}'
```

This creates:
- **roboticSession** entities for each session
- **roboticAsset** entities with flattened properties for search
- **roboticEntity** entities tracking objects across sessions
- Lineage relationships between all entities

## Property Storage and Search

### How Properties are Stored

Asset properties are stored in two formats:

1. **Original JSON** (in `properties` field):
   ```json
   {
     "color": ["black", "red"],
     "material": ["plastic"],
     "firmware": "v4_1_1"
   }
   ```

2. **Flattened for Search** (in `customProperties`):
   ```json
   {
     "color=black": "true",
     "color=red": "true",
     "material=plastic": "true",
     "firmware=v4_1_1": "true",
     "_table_name": "props_db_v1"
   }
   ```

### Search Examples

#### Find Sessions with Black Props

```python
from datahub.emitter.rest_emitter import DatahubRestEmitter

emitter = DatahubRestEmitter(gms_server="http://localhost:8080")

# Search for props with color=black
results = emitter.get_search_results(
    entity="roboticAsset",
    query="customProperties:color=black AND customProperties:_table_name=props_db_v1",
    start=0,
    count=100
)

# Get parent sessions
for asset in results:
    lineage = emitter.get_lineage(asset.urn, direction="UPSTREAM")
    # Process session URNs...
```

#### Find Spot Robots with Specific Firmware

```python
results = emitter.get_search_results(
    entity="roboticAsset",
    query="customProperties:firmware=v4_1_1 AND customProperties:_table_name=spot_db_v1",
    start=0,
    count=100
)
```

See [property_search_examples.md](property_search_examples.md) for more examples.

## Configuration Options

### RoboticsSessionSourceConfig

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `data_path` | str | Required | Path to JSON session files |
| `platform` | str | "robotics" | Platform name |
| `platform_instance` | str | None | Instance (dev, prod) |
| `batch_size` | int | 100 | MCPs per batch |
| `include_lineage` | bool | True | Generate lineage |
| `include_properties` | bool | True | Include asset properties |

### GCSSchemaSourceConfig

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `gcs_bucket` | str | Required | GCS bucket name |
| `gcs_path_prefix` | str | "" | Path prefix in bucket |
| `project_id` | str | None | GCP project ID |
| `credentials_path` | str | None | Service account JSON |
| `platform` | str | "robotics" | Platform name |

## File Structure

```
metadata-ingestion/
├── src/datahub/ingestion/source/robotics/
│   ├── __init__.py
│   ├── config.py                    # Configuration classes
│   ├── entity_resolver.py          # Entity resolution logic
│   ├── models.py                   # Data models
│   ├── robotics_session_source.py  # Main ingestion source
│   └── schema_source.py           # Schema ingestion source
├── examples/robotics/
│   ├── create_structured_properties.py  # Create structured props
│   ├── robotics_ingestion.yml          # Session ingestion config
│   ├── schema_ingestion.yml           # Schema ingestion config
│   ├── property_search_examples.md    # Search examples
│   └── README.md                      # This file
└── tests/unit/robotics/
    └── test_entity_resolver.py        # Unit tests
```

## Troubleshooting

### Common Issues

1. **"Entity type roboticSession not found"**
   - Ensure custom entities are deployed (check docker images)
   - Verify entity-registry.yml includes robotic entities

2. **Properties not searchable**
   - Check that `include_properties: true` in config
   - Verify customProperties aspect is created
   - Check Elasticsearch indexing status

3. **Schema ingestion fails**
   - Verify GCS credentials and bucket access
   - Check that .avsc files exist in bucket
   - Falls back to hardcoded schemas if GCS unavailable

4. **Slow search performance**
   - Use table name filter: `customProperties:_table_name=...`
   - Limit result count with pagination
   - Consider adding caching layer

### Debugging Tips

```python
# Check if custom entities are registered
emitter = DatahubRestEmitter(gms_server="http://localhost:8080")
entity_types = emitter.get_entity_types()
print("roboticSession" in entity_types)  # Should be True

# View asset's flattened properties
asset_metadata = emitter.get_entity_raw("urn:li:roboticAsset:some-id")
custom_props = asset_metadata["aspects"]["customProperties"]["customProperties"]
print(json.dumps(custom_props, indent=2))

# Test search query
results = emitter.get_search_results(
    entity="roboticAsset",
    query="*",  # Get all assets
    start=0,
    count=10
)
print(f"Found {len(results)} assets")
```

## Next Steps

### Phase 4: Advanced Discovery Features (In Progress)

- [ ] Create custom GraphQL resolver for `findSessionsByAssetProperties`
- [ ] Add property value aggregation for filter dropdowns
- [ ] Build dynamic UI filter components

### Phase 5: Performance Optimization (Future)

- [ ] PostgreSQL JSONB for complex queries
- [ ] Caching layer with Caffeine/Redis
- [ ] Query monitoring and metrics

## Additional Resources

- [DataHub Transition Plan](../../claude_docs/DATAHUB_TRANSITION_PLAN.md)
- [DataHub Transition TODO](../../claude_docs/DATAHUB_TRANSITION_TODO.md)
- [Property Search Examples](property_search_examples.md)
- [DataHub Documentation](https://datahubproject.io/docs/)