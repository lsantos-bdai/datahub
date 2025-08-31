#!/usr/bin/env python3
"""Create structured properties for robotics sessions (custom entities) based on collection_metadata_v6 fields."""

import logging

from datahub.emitter.mcp import MetadataChangeProposalWrapper
from datahub.emitter.rest_emitter import DatahubRestEmitter
from datahub.metadata.schema_classes import (
    PropertyValueClass,
    StructuredPropertyDefinitionClass,
)
from datahub.metadata.urns import StructuredPropertyUrn

log = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)


def create_structured_properties(gms_server: str = "http://localhost:8080"):
    """Create structured properties for robotics sessions (custom entities) from collection_metadata."""
    
    # Create rest emitter
    rest_emitter = DatahubRestEmitter(gms_server=gms_server)
    
    # 1. Total Episodes property
    total_episodes_urn = StructuredPropertyUrn("io.robotics.totalEpisodes")
    total_episodes_definition = StructuredPropertyDefinitionClass(
        qualifiedName="io.robotics.totalEpisodes",
        displayName="Total Episodes",
        valueType="urn:li:dataType:datahub.number",
        cardinality="SINGLE",
        entityTypes=[
            "urn:li:entityType:datahub.roboticSession",
        ],
        description="Number of episodes in the robotics session",
        immutable=False,
    )
    
    rest_emitter.emit(
        MetadataChangeProposalWrapper(
            entityUrn=str(total_episodes_urn),
            aspect=total_episodes_definition,
        )
    )
    log.info("Created structured property: io.robotics.totalEpisodes")
    
    # 2. Location Model Name property
    location_urn = StructuredPropertyUrn("io.robotics.locationModelName")
    location_definition = StructuredPropertyDefinitionClass(
        qualifiedName="io.robotics.locationModelName",
        displayName="Location",
        valueType="urn:li:dataType:datahub.string",
        cardinality="SINGLE",
        entityTypes=[
            "urn:li:entityType:datahub.roboticSession",
        ],
        description="Physical location where session was recorded (from location.model_name)",
        immutable=False,
    )
    
    rest_emitter.emit(
        MetadataChangeProposalWrapper(
            entityUrn=str(location_urn),
            aspect=location_definition,
        )
    )
    log.info("Created structured property: io.robotics.locationModelName")
    
    # 3. Task Model Name property
    task_urn = StructuredPropertyUrn("io.robotics.taskModelName")
    task_definition = StructuredPropertyDefinitionClass(
        qualifiedName="io.robotics.taskModelName",
        displayName="Task",
        valueType="urn:li:dataType:datahub.string",
        cardinality="SINGLE",
        entityTypes=[
            "urn:li:entityType:datahub.roboticSession",
        ],
        description="Task being performed in the session (from task.model_name)",
        immutable=False,
    )
    
    rest_emitter.emit(
        MetadataChangeProposalWrapper(
            entityUrn=str(task_urn),
            aspect=task_definition,
        )
    )
    log.info("Created structured property: io.robotics.taskModelName")
    
    # 4. Simulated Data property
    sim_data_urn = StructuredPropertyUrn("io.robotics.simData")
    sim_data_definition = StructuredPropertyDefinitionClass(
        qualifiedName="io.robotics.simData",
        displayName="Simulated Data",
        valueType="urn:li:dataType:datahub.string",
        cardinality="SINGLE",
        entityTypes=[
            "urn:li:entityType:datahub.roboticSession",
        ],
        description="Whether this is simulated data",
        immutable=False,
    )
    
    rest_emitter.emit(
        MetadataChangeProposalWrapper(
            entityUrn=str(sim_data_urn),
            aspect=sim_data_definition,
        )
    )
    log.info("Created structured property: io.robotics.simData")
    
    # 5. Collector property
    collector_urn = StructuredPropertyUrn("io.robotics.collector")
    collector_definition = StructuredPropertyDefinitionClass(
        qualifiedName="io.robotics.collector",
        displayName="Collector",
        valueType="urn:li:dataType:datahub.string",
        cardinality="SINGLE",
        entityTypes=[
            "urn:li:entityType:datahub.roboticSession",
        ],
        description="User who collected the data",
        immutable=False,
    )
    
    rest_emitter.emit(
        MetadataChangeProposalWrapper(
            entityUrn=str(collector_urn),
            aspect=collector_definition,
        )
    )
    log.info("Created structured property: io.robotics.collector")
    
    # 6. Raw Data property
    is_raw_data_urn = StructuredPropertyUrn("io.robotics.isRawData")
    is_raw_data_definition = StructuredPropertyDefinitionClass(
        qualifiedName="io.robotics.isRawData",
        displayName="Raw Data",
        valueType="urn:li:dataType:datahub.string",
        cardinality="SINGLE",
        entityTypes=[
            "urn:li:entityType:datahub.roboticSession",
        ],
        description="Whether this is raw unprocessed data",
        immutable=False,
    )
    
    rest_emitter.emit(
        MetadataChangeProposalWrapper(
            entityUrn=str(is_raw_data_urn),
            aspect=is_raw_data_definition,
        )
    )
    log.info("Created structured property: io.robotics.isRawData")
    
    log.info("Successfully created 6 structured properties for roboticSession entities")


if __name__ == "__main__":
    import sys
    
    # Get GMS server from command line or use default
    gms_server = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080"
    
    try:
        create_structured_properties(gms_server)
        print(f"✅ Successfully created structured properties for roboticSession entities on {gms_server}")
    except Exception as e:
        print(f"❌ Failed to create structured properties: {e}")
        sys.exit(1)