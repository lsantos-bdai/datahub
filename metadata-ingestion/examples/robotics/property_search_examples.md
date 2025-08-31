# Property Search Examples for Robotics Data

## Overview

After ingesting robotics data with property flattening, you can search for sessions based on asset properties using DataHub's search API. The properties are stored in a flattened format in the `customProperties` field for efficient Elasticsearch queries.

## Property Storage Format

When assets are ingested, their properties are flattened into searchable key=value pairs:

### Original JSON:
```json
{
  "color": ["black", "red"],
  "material": ["plastic"],
  "firmware": "v4_1_1",
  "wifi_ip": {
    "text": "10.17.30.67"
  }
}
```

### Flattened Format (in customProperties):
```json
{
  "color=black": "true",
  "color=red": "true",
  "material=plastic": "true",
  "firmware=v4_1_1": "true",
  "wifi_ip.text=10.17.30.67": "true",
  "_table_name": "props_db_v1",
  "_original_json": "{...}"
}
```

## Search Examples

### 1. Find Sessions with Props of a Specific Color

**Query**: Find all sessions containing props with color="black"

```python
from datahub.emitter.rest_emitter import DatahubRestEmitter

emitter = DatahubRestEmitter(gms_server="http://localhost:8080")

# Search for assets with color=black
search_result = emitter.get_search_results(
    entity="roboticAsset",
    query="customProperties:color=black",
    start=0,
    count=100
)

# Extract session URNs from asset lineage
session_urns = set()
for asset in search_result:
    # Get lineage to find parent session
    lineage = emitter.get_lineage(asset.urn, direction="UPSTREAM")
    for upstream in lineage:
        if upstream.type == "roboticSession":
            session_urns.add(upstream.urn)
```

### 2. Find Sessions with Spot Robots Having Specific Firmware

**Query**: Find all sessions with Spot robots running firmware v4_1_1

```python
# Search for Spot robots with specific firmware
search_result = emitter.get_search_results(
    entity="roboticAsset",
    query="customProperties:_table_name=spot_db_v1 AND customProperties:firmware=v4_1_1",
    start=0,
    count=100
)
```

### 3. Complex Property Query

**Query**: Find sessions with props that are black plastic cubes

```python
# Combine multiple property filters
search_result = emitter.get_search_results(
    entity="roboticAsset",
    query="customProperties:_table_name=props_db_v1 AND customProperties:color=black AND customProperties:material=plastic AND name:cube",
    start=0,
    count=100
)
```

### 4. Query by Nested Properties

**Query**: Find Spot robots at a specific IP address

```python
# Search using flattened nested properties
search_result = emitter.get_search_results(
    entity="roboticAsset",
    query="customProperties:wifi_ip.text=10.17.30.67",
    start=0,
    count=100
)
```

## GraphQL Queries

You can also use GraphQL to search for assets and sessions:

```graphql
# Search for assets with specific properties
query SearchAssets {
  searchAcrossEntities(
    input: {
      type: ROBOTIC_ASSET,
      query: "customProperties:color=black",
      start: 0,
      count: 100
    }
  ) {
    total
    searchResults {
      entity {
        urn
        type
        ... on RoboticAsset {
          info {
            name
            tableName
            properties
          }
          customProperties {
            customProperties
          }
        }
      }
    }
  }
}
```

## REST API Examples

### Search using curl:

```bash
# Find assets with color=black
curl -X GET "http://localhost:8080/entities?action=search" \
  -H "Content-Type: application/json" \
  -d '{
    "entity": "roboticAsset",
    "query": "customProperties:color=black",
    "start": 0,
    "count": 100
  }'
```

## Future: Custom GraphQL Resolver

Once the custom GraphQL resolver is implemented, you'll be able to use more intuitive queries:

```graphql
query FindSessionsByProperties {
  findSessionsByAssetProperties(
    assetFilters: [
      {
        tableName: "props_db_v1",
        property: "color",
        operator: EQUALS,
        value: "black"
      },
      {
        tableName: "spot_db_v1",
        property: "firmware",
        operator: EQUALS,
        value: "v4_1_1"
      }
    ]
  ) {
    sessions {
      urn
      sessionId
      info {
        displayName
        tablesFound
        totalEpisodes
      }
    }
  }
}
```

## Tips for Effective Property Searches

1. **Use Table Name Filter**: Always include `_table_name` to narrow down searches
2. **Lowercase Values**: All values are lowercased during flattening
3. **Exact Matches**: The flattened format uses exact string matching
4. **Array Values**: Each array item creates a separate searchable entry
5. **Nested Objects**: Use dot notation for nested properties (e.g., `wifi_ip.text`)

## Debugging Property Storage

To see how properties are stored for an asset:

```python
# Get an asset's custom properties
asset_urn = "urn:li:roboticAsset:some-asset-id"
asset_metadata = emitter.get_entity_raw(asset_urn)

# View flattened properties
custom_props = asset_metadata.get("aspects", {}).get("customProperties", {})
print("Flattened properties:", json.dumps(custom_props, indent=2))

# View original JSON
original_json = custom_props.get("_original_json")
if original_json:
    print("Original properties:", json.dumps(json.loads(original_json), indent=2))
```

## Performance Considerations

1. **Indexing**: Flattened properties are indexed by Elasticsearch for fast searching
2. **Query Complexity**: Simple key=value queries are fastest
3. **Result Limits**: Use pagination for large result sets
4. **Caching**: Results can be cached client-side for repeated queries