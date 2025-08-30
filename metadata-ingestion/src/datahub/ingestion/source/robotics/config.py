from typing import Optional

from pydantic import Field

from datahub.configuration.common import ConfigModel
from datahub.ingestion.source.state.stateful_ingestion_base import (
    StatefulIngestionConfigBase,
)


class RoboticsSessionSourceConfig(StatefulIngestionConfigBase):
    """Configuration for the Robotics Session source."""
    
    data_path: str = Field(
        description="Path to the directory containing session JSON files or a single JSON file"
    )
    
    platform: str = Field(
        default="robotics",
        description="Platform name for the robotics data"
    )
    
    platform_instance: Optional[str] = Field(
        default=None,
        description="Instance of the platform (e.g., dev, prod)"
    )
    
    batch_size: int = Field(
        default=100,
        description="Number of MCPs to emit in a single batch"
    )
    
    include_lineage: bool = Field(
        default=True,
        description="Whether to generate lineage relationships"
    )
    
    include_properties: bool = Field(
        default=True,
        description="Whether to include all JSON properties in customProperties"
    )


class GCSSchemaSourceConfig(ConfigModel):
    """Configuration for the GCS Schema source."""
    
    gcs_bucket: str = Field(
        description="GCS bucket name containing schema files"
    )
    
    gcs_path_prefix: str = Field(
        default="",
        description="Path prefix within the GCS bucket"
    )
    
    project_id: Optional[str] = Field(
        default=None,
        description="GCP project ID"
    )
    
    credentials_path: Optional[str] = Field(
        default=None,
        description="Path to GCP service account credentials JSON file"
    )
    
    platform: str = Field(
        default="robotics",
        description="Platform name for the schemas"
    )