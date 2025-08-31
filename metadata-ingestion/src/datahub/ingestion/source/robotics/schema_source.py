"""Schema ingestion source for robotics data - fetches Avro schemas from GCS."""

import json
import logging
import time
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Union

from pydantic import Field

from datahub.configuration.common import ConfigModel
from datahub.emitter.mcp import MetadataChangeProposalWrapper
from datahub.emitter.mce_builder import make_data_platform_urn
from datahub.ingestion.api.common import PipelineContext
from datahub.ingestion.api.decorators import config_class, platform_name, support_status, SupportStatus
from datahub.ingestion.api.source import Source, SourceReport
from datahub.ingestion.api.workunit import MetadataWorkUnit
from datahub.metadata.schema_classes import (
    ArrayTypeClass,
    BooleanTypeClass,
    NumberTypeClass,
    OtherSchemaClass,
    RecordTypeClass,
    SchemaFieldClass,
    SchemaFieldDataTypeClass,
    SchemaMetadataClass,
    StatusClass,
    StringTypeClass,
)

from datahub.ingestion.source.robotics.config import GCSSchemaSourceConfig

# Import generated robotic table classes
try:
    from datahub.metadata.schemas import RoboticTableInfo
except ImportError:
    # Fallback for development
    RoboticTableInfo = None

log = logging.getLogger(__name__)


class SchemaIngestionReport(SourceReport):
    """Report for schema ingestion."""
    
    schemas_found: int = 0
    schemas_ingested: int = 0
    schemas_failed: int = 0
    tables_created: int = 0
    
    def report_schema_found(self, schema_name: str) -> None:
        self.schemas_found += 1
        log.info(f"Found schema: {schema_name}")
    
    def report_schema_ingested(self, schema_name: str) -> None:
        self.schemas_ingested += 1
        log.info(f"Ingested schema: {schema_name}")
    
    def report_schema_failed(self, schema_name: str, error: str) -> None:
        self.schemas_failed += 1
        log.error(f"Failed to ingest schema {schema_name}: {error}")
    
    def report_table_created(self, table_name: str) -> None:
        self.tables_created += 1
        log.info(f"Created table entity: {table_name}")


@platform_name("RoboticsSchema")
@config_class(GCSSchemaSourceConfig)
@support_status(SupportStatus.TESTING)
class RoboticsSchemaSource(Source):
    """Ingests Avro schemas from GCS and creates roboticTable entities."""
    
    def __init__(self, config: GCSSchemaSourceConfig, ctx: PipelineContext):
        super().__init__(ctx)
        self.config = config
        self.report = SchemaIngestionReport()
        self.platform = self.config.platform
        
        # Try to import GCS client
        self.storage_client = None
        self.use_local_fallback = False
        
        try:
            from google.cloud import storage
            if self.config.credentials_path:
                self.storage_client = storage.Client.from_service_account_json(
                    self.config.credentials_path,
                    project=self.config.project_id
                )
            else:
                self.storage_client = storage.Client(project=self.config.project_id)
            log.info(f"Connected to GCS bucket: {self.config.gcs_bucket}")
        except Exception as e:
            log.warning(f"Could not connect to GCS: {e}. Will use local schemas if available.")
            self.use_local_fallback = True
    
    @classmethod
    def create(cls, config_dict: dict, ctx: PipelineContext) -> "RoboticsSchemaSource":
        config = GCSSchemaSourceConfig.parse_obj(config_dict)
        return cls(config, ctx)
    
    def get_workunits_internal(self) -> Iterable[MetadataWorkUnit]:
        """Main entry point for ingestion."""
        
        # Get schemas either from GCS or local fallback
        schemas = self._fetch_schemas()
        
        # Process each schema
        for schema_name, schema_content in schemas.items():
            try:
                self.report.report_schema_found(schema_name)
                
                # Parse the Avro schema
                avro_schema = json.loads(schema_content) if isinstance(schema_content, str) else schema_content
                
                # Convert schema name to table name (e.g., SpotDB -> spot_db_v1)
                table_name = self._convert_to_table_name(schema_name)
                
                # Create table entity
                yield from self._create_table_entity(table_name, avro_schema, schema_name)
                
                self.report.report_schema_ingested(schema_name)
                
            except Exception as e:
                self.report.report_schema_failed(schema_name, str(e))
                log.error(f"Error processing schema {schema_name}: {e}")
                
    def _fetch_schemas(self) -> Dict[str, Union[str, dict]]:
        """Fetch schemas from GCS or use local fallback."""
        schemas = {}
        
        if self.storage_client and not self.use_local_fallback:
            # Fetch from GCS
            try:
                bucket = self.storage_client.bucket(self.config.gcs_bucket)
                blobs = bucket.list_blobs(prefix=self.config.gcs_path_prefix)
                
                for blob in blobs:
                    if blob.name.endswith('.avsc'):
                        schema_name = Path(blob.name).stem  # Remove .avsc extension
                        schema_content = blob.download_as_text()
                        schemas[schema_name] = schema_content
                        
            except Exception as e:
                log.error(f"Error fetching schemas from GCS: {e}")
                # Fall back to local schemas
                return self._get_local_schemas()
        else:
            # Use local fallback
            return self._get_local_schemas()
            
        return schemas
    
    def _get_local_schemas(self) -> Dict[str, dict]:
        """Get hardcoded schemas for local development."""
        return {
            "SpotDB": {
                "type": "record",
                "name": "SpotDB",
                "fields": [
                    {"name": "id", "type": "string"},
                    {"name": "name", "type": "string"},
                    {"name": "firmware", "type": ["null", "string"], "default": None},
                    {"name": "serial_number", "type": ["null", "long"], "default": None},
                    {"name": "wifi_ip", "type": ["null", {"type": "record", "name": "IPAddress", "fields": [
                        {"name": "text", "type": "string"}
                    ]}], "default": None},
                    {"name": "mac_address", "type": ["null", {"type": "record", "name": "MACAddress", "fields": [
                        {"name": "text", "type": "string"}
                    ]}], "default": None},
                    {"name": "team", "type": ["null", {"type": "record", "name": "Team", "fields": [
                        {"name": "text", "type": "string"}
                    ]}], "default": None}
                ]
            },
            "PropsDB": {
                "type": "record",
                "name": "PropsDB",
                "fields": [
                    {"name": "id", "type": "string"},
                    {"name": "name", "type": "string"},
                    {"name": "color", "type": ["null", {"type": "array", "items": "string"}], "default": None},
                    {"name": "material", "type": ["null", {"type": "array", "items": "string"}], "default": None},
                    {"name": "tags", "type": ["null", {"type": "array", "items": "string"}], "default": None},
                    {"name": "owner_s", "type": ["null", {"type": "array", "items": "string"}], "default": None},
                    {"name": "object_type", "type": ["null", "string"], "default": None}
                ]
            },
            "RobotTasksDatabase": {
                "type": "record",
                "name": "RobotTasksDatabase",
                "fields": [
                    {"name": "id", "type": "string"},
                    {"name": "name", "type": "string"},
                    {"name": "gripper_uni_or_bi", "type": ["null", {"type": "array", "items": "string"}], "default": None},
                    {"name": "team", "type": ["null", {"type": "array", "items": "string"}], "default": None},
                    {"name": "skill_category", "type": ["null", {"type": "array", "items": "string"}], "default": None}
                ]
            }
        }
    
    def _convert_to_table_name(self, schema_name: str) -> str:
        """Convert schema name to table name format.
        
        Examples:
            SpotDB -> spot_db_v1
            PropsDB -> props_db_v1
            RobotTasksDatabase -> robot_tasks_database_v1
        """
        # Convert CamelCase to snake_case
        import re
        s1 = re.sub('(.)([A-Z][a-z]+)', r'\1_\2', schema_name)
        snake = re.sub('([a-z0-9])([A-Z])', r'\1_\2', s1).lower()
        
        # Add version suffix if not present
        if not snake.endswith('_v1'):
            snake += '_v1'
            
        return snake
    
    def _create_table_entity(self, table_name: str, avro_schema: dict, original_name: str) -> Iterable[MetadataWorkUnit]:
        """Create a roboticTable entity with schema metadata."""
        
        table_urn = f"urn:li:roboticTable:{table_name}"
        
        # Create RoboticTableInfo aspect
        if RoboticTableInfo:
            table_info = RoboticTableInfo(
                displayName=table_name,
                baseName=table_name.rsplit('_v', 1)[0] if '_v' in table_name else table_name,
                currentVersion=table_name.split('_v')[-1] if '_v' in table_name else '1',
                hasSchema=True,
                lastUpdated=int(time.time() * 1000),
                gcsPath=f"gs://{self.config.gcs_bucket}/{self.config.gcs_path_prefix}/{original_name}.avsc" if self.config.gcs_bucket else None,
                bigqueryTable=f"{self.config.project_id}.data_platform.{table_name}" if self.config.project_id else None,
            )
            
            yield MetadataChangeProposalWrapper(
                entityUrn=table_urn,
                aspect=table_info,
            ).as_workunit()
        
        # Create SchemaMetadata aspect
        schema_fields = self._parse_avro_to_schema_fields(avro_schema)
        
        schema_metadata = SchemaMetadataClass(
            schemaName=table_name,
            platform=make_data_platform_urn(self.platform),
            version=0,
            hash="",
            platformSchema=OtherSchemaClass(
                rawSchema=json.dumps(avro_schema, indent=2)
            ),
            fields=schema_fields,
            primaryKeys=[],
            foreignKeys=None,
        )
        
        yield MetadataChangeProposalWrapper(
            entityUrn=table_urn,
            aspect=schema_metadata,
        ).as_workunit()
        
        # Add status aspect
        yield MetadataChangeProposalWrapper(
            entityUrn=table_urn,
            aspect=StatusClass(removed=False),
        ).as_workunit()
        
        self.report.report_table_created(table_name)
    
    def _parse_avro_to_schema_fields(self, avro_schema: dict) -> List[SchemaFieldClass]:
        """Convert Avro schema to DataHub SchemaField objects."""
        fields = []
        
        if 'fields' not in avro_schema:
            return fields
            
        for idx, field in enumerate(avro_schema['fields']):
            # Skip system fields
            if field['name'] in ['id', 'session_id', 'database_id', 'database_name']:
                continue
                
            # Map Avro type to DataHub type
            field_type = self._map_avro_type_to_datahub(field.get('type'))
            
            # Extract metadata for UI generation
            field_metadata = {}
            if isinstance(field.get('type'), dict):
                if field['type'].get('type') == 'enum':
                    field_metadata['enum_values'] = field['type'].get('symbols', [])
                    
            schema_field = SchemaFieldClass(
                fieldPath=field['name'],
                type=field_type,
                nativeDataType=str(field.get('type')),
                nullable=self._is_nullable(field.get('type')),
                description=field.get('doc', '') or json.dumps(field_metadata) if field_metadata else '',
                isPartOfKey=False,
                recursive=False,
            )
            fields.append(schema_field)
            
        return fields
    
    def _map_avro_type_to_datahub(self, avro_type) -> SchemaFieldDataTypeClass:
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
                return SchemaFieldDataTypeClass(type=StringTypeClass())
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
        
        # Only use type_mapping if avro_type is a string
        if isinstance(avro_type, str):
            return SchemaFieldDataTypeClass(
                type=type_mapping.get(avro_type, StringTypeClass())
            )
        else:
            # For complex types (dict), default to StringTypeClass
            return SchemaFieldDataTypeClass(type=StringTypeClass())
    
    def _is_nullable(self, avro_type) -> bool:
        """Check if an Avro type is nullable."""
        if isinstance(avro_type, list):
            return 'null' in avro_type
        return False
    
    def get_report(self) -> SchemaIngestionReport:
        return self.report