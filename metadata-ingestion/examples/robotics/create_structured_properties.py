#!/usr/bin/env python3
"""Create structured properties for robotics entities."""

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
    """Create structured properties for robotics entities."""
    
    # Create rest emitter
    rest_emitter = DatahubRestEmitter(gms_server=gms_server)
    
    # 1. Robot Task Type property
    task_type_urn = StructuredPropertyUrn("io.robotics.taskType")
    task_type_definition = StructuredPropertyDefinitionClass(
        qualifiedName="io.robotics.taskType",
        displayName="Robot Task Type",
        valueType="urn:li:dataType:datahub.string",
        cardinality="SINGLE",
        entityTypes=[
            "urn:li:entityType:roboticAsset",
            "urn:li:entityType:roboticSession",
        ],
        description="The type of task performed by the robot",
        immutable=False,
        allowedValues=[
            PropertyValueClass(value="navigation", description="Navigation and movement tasks"),
            PropertyValueClass(value="manipulation", description="Object manipulation tasks"),
            PropertyValueClass(value="perception", description="Perception and sensing tasks"),
            PropertyValueClass(value="planning", description="Path and motion planning tasks"),
            PropertyValueClass(value="control", description="Control and actuation tasks"),
            PropertyValueClass(value="learning", description="Machine learning tasks"),
        ],
    )
    
    rest_emitter.emit(
        MetadataChangeProposalWrapper(
            entityUrn=str(task_type_urn),
            aspect=task_type_definition,
        )
    )
    log.info("Created Robot Task Type property")
    
    # 2. Location Identifier property
    location_urn = StructuredPropertyUrn("io.robotics.locationId")
    location_definition = StructuredPropertyDefinitionClass(
        qualifiedName="io.robotics.locationId",
        displayName="Location Identifier",
        valueType="urn:li:dataType:datahub.string",
        cardinality="SINGLE",
        entityTypes=[
            "urn:li:entityType:roboticAsset",
            "urn:li:entityType:roboticSession",
        ],
        description="The location or zone where the robot operates",
        immutable=False,
    )
    
    rest_emitter.emit(
        MetadataChangeProposalWrapper(
            entityUrn=str(location_urn),
            aspect=location_definition,
        )
    )
    log.info("Created Location Identifier property")
    
    # 3. Collection Status property
    status_urn = StructuredPropertyUrn("io.robotics.collectionStatus")
    status_definition = StructuredPropertyDefinitionClass(
        qualifiedName="io.robotics.collectionStatus",
        displayName="Collection Status",
        valueType="urn:li:dataType:datahub.string",
        cardinality="SINGLE",
        entityTypes=[
            "urn:li:entityType:roboticSession",
        ],
        description="The status of the data collection session",
        immutable=False,
        allowedValues=[
            PropertyValueClass(value="pending", description="Collection is pending"),
            PropertyValueClass(value="in_progress", description="Collection is in progress"),
            PropertyValueClass(value="completed", description="Collection completed successfully"),
            PropertyValueClass(value="failed", description="Collection failed"),
            PropertyValueClass(value="partial", description="Collection partially completed"),
        ],
    )
    
    rest_emitter.emit(
        MetadataChangeProposalWrapper(
            entityUrn=str(status_urn),
            aspect=status_definition,
        )
    )
    log.info("Created Collection Status property")
    
    # 4. Database Name property
    database_urn = StructuredPropertyUrn("io.robotics.databaseName")
    database_definition = StructuredPropertyDefinitionClass(
        qualifiedName="io.robotics.databaseName",
        displayName="Database Name",
        valueType="urn:li:dataType:datahub.string",
        cardinality="MULTIPLE",
        entityTypes=[
            "urn:li:entityType:roboticAsset",
            "urn:li:entityType:roboticTable",
        ],
        description="The database(s) associated with this asset or table",
        immutable=False,
    )
    
    rest_emitter.emit(
        MetadataChangeProposalWrapper(
            entityUrn=str(database_urn),
            aspect=database_definition,
        )
    )
    log.info("Created Database Name property")
    
    # 5. Table Version property
    version_urn = StructuredPropertyUrn("io.robotics.tableVersion")
    version_definition = StructuredPropertyDefinitionClass(
        qualifiedName="io.robotics.tableVersion",
        displayName="Table Version",
        valueType="urn:li:dataType:datahub.string",
        cardinality="SINGLE",
        entityTypes=[
            "urn:li:entityType:roboticTable",
        ],
        description="The version of the table schema",
        immutable=False,
    )
    
    rest_emitter.emit(
        MetadataChangeProposalWrapper(
            entityUrn=str(version_urn),
            aspect=version_definition,
        )
    )
    log.info("Created Table Version property")
    
    # 6. Platform ID property
    platform_urn = StructuredPropertyUrn("io.robotics.platformId")
    platform_definition = StructuredPropertyDefinitionClass(
        qualifiedName="io.robotics.platformId",
        displayName="Platform ID",
        valueType="urn:li:dataType:datahub.string",
        cardinality="SINGLE",
        entityTypes=[
            "urn:li:entityType:roboticAsset",
        ],
        description="The platform or system identifier for the asset",
        immutable=False,
        allowedValues=[
            PropertyValueClass(value="ros", description="Robot Operating System"),
            PropertyValueClass(value="ros2", description="Robot Operating System 2"),
            PropertyValueClass(value="gazebo", description="Gazebo simulation"),
            PropertyValueClass(value="webots", description="Webots simulation"),
            PropertyValueClass(value="physical", description="Physical robot"),
            PropertyValueClass(value="unity", description="Unity simulation"),
            PropertyValueClass(value="mujoco", description="MuJoCo simulation"),
        ],
    )
    
    rest_emitter.emit(
        MetadataChangeProposalWrapper(
            entityUrn=str(platform_urn),
            aspect=platform_definition,
        )
    )
    log.info("Created Platform ID property")
    
    # 7. Skill Category property
    skill_urn = StructuredPropertyUrn("io.robotics.skillCategory")
    skill_definition = StructuredPropertyDefinitionClass(
        qualifiedName="io.robotics.skillCategory",
        displayName="Skill Category",
        valueType="urn:li:dataType:datahub.string",
        cardinality="MULTIPLE",
        entityTypes=[
            "urn:li:entityType:roboticAsset",
            "urn:li:entityType:roboticEntity",
        ],
        description="Skills or capabilities associated with the robot",
        immutable=False,
        allowedValues=[
            PropertyValueClass(value="grasping", description="Object grasping capabilities"),
            PropertyValueClass(value="navigation", description="Autonomous navigation"),
            PropertyValueClass(value="vision", description="Computer vision capabilities"),
            PropertyValueClass(value="speech", description="Speech recognition/synthesis"),
            PropertyValueClass(value="manipulation", description="Object manipulation"),
            PropertyValueClass(value="planning", description="Task planning capabilities"),
            PropertyValueClass(value="localization", description="Self-localization abilities"),
            PropertyValueClass(value="mapping", description="Environment mapping"),
        ],
    )
    
    rest_emitter.emit(
        MetadataChangeProposalWrapper(
            entityUrn=str(skill_urn),
            aspect=skill_definition,
        )
    )
    log.info("Created Skill Category property")
    
    log.info("Successfully created all structured properties for robotics entities")


if __name__ == "__main__":
    import sys
    
    gms_server = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8080"
    create_structured_properties(gms_server)