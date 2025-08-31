import json
import logging
import pathlib
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, Iterable, List, Optional

from datahub.configuration.source_common import DatasetSourceConfigMixin
from datahub.emitter.mcp import MetadataChangeProposalWrapper
from datahub.ingestion.api.common import PipelineContext
from datahub.ingestion.api.decorators import (
    SourceCapability,
    SupportStatus,
    capability,
    config_class,
    platform_name,
    support_status,
)
from datahub.ingestion.api.source import Source, MetadataWorkUnitProcessor
from datahub.ingestion.api.workunit import MetadataWorkUnit
from datahub.ingestion.source.state.stale_entity_removal_handler import (
    StaleEntityRemovalHandler,
    StaleEntityRemovalSourceReport,
    StatefulStaleMetadataRemovalConfig,
)
from datahub.ingestion.source.state.stateful_ingestion_base import (
    StatefulIngestionSourceBase,
)
from datahub.metadata.com.linkedin.pegasus2avro.common import TimeStamp
from datahub.metadata.schema_classes import (
    CustomPropertiesClass,
    StatusClass,
    UpstreamClass,
    UpstreamLineageClass,
    DatasetLineageTypeClass,
    StructuredPropertiesClass,
    StructuredPropertyValueAssignmentClass,
)
# Import custom entity classes
from datahub.metadata.com.linkedin.pegasus2avro.robotic.session import RoboticSessionInfo
from datahub.metadata.com.linkedin.pegasus2avro.robotic.asset import RoboticAssetInfo
from datahub.metadata.com.linkedin.pegasus2avro.robotic.entity import RoboticEntityInfo
from datahub.metadata.com.linkedin.pegasus2avro.robotic.table import RoboticTableInfo

from .config import RoboticsSessionSourceConfig
from .entity_resolver import EntityResolver
from .models import AssetData, EntityData, IngestionStats, SessionData

logger = logging.getLogger(__name__)


@dataclass
class RoboticsSessionSourceReport(StaleEntityRemovalSourceReport):
    """Report for the robotics session source."""
    
    stats: IngestionStats = field(default_factory=IngestionStats)
    
    def report_session_processed(self, session_id: str) -> None:
        self.stats.sessions_processed += 1
        logger.info(f"Processed session: {session_id}")
    
    def report_asset_created(self, asset_id: str) -> None:
        self.stats.assets_created += 1
    
    def report_entity_created(self, entity_id: str) -> None:
        self.stats.entities_created += 1
    
    def report_error(self, error: str) -> None:
        self.stats.errors.append(error)
        logger.error(error)
    
    def report_warning(self, warning: str) -> None:
        self.stats.warnings.append(warning)
        logger.warning(warning)


@platform_name("RoboticsSession")
@config_class(RoboticsSessionSourceConfig)
@support_status(SupportStatus.INCUBATING)
@capability(SourceCapability.PLATFORM_INSTANCE, "Enabled by default")
class RoboticsSessionSource(StatefulIngestionSourceBase):
    """DataHub source for ingesting robotics session data."""
    
    def __init__(self, config: RoboticsSessionSourceConfig, ctx: PipelineContext):
        super().__init__(config, ctx)
        self.config = config
        self.report = RoboticsSessionSourceReport()
        self.entity_resolver = EntityResolver()
        self.platform = config.platform
        self.platform_instance = config.platform_instance
    
    @classmethod
    def create(cls, config_dict: Dict[str, Any], ctx: PipelineContext) -> "RoboticsSessionSource":
        config = RoboticsSessionSourceConfig.parse_obj(config_dict)
        return cls(config, ctx)
    
    def get_workunit_processors(self) -> List[Optional[MetadataWorkUnitProcessor]]:
        return [
            *super().get_workunit_processors(),
            StaleEntityRemovalHandler.create(
                self, self.config, self.ctx, self.report
            ).workunit_processor,
        ]
    
    def get_workunits_internal(self) -> Iterable[MetadataWorkUnit]:
        """Main entry point for generating workunits."""
        
        # Process all session files
        sessions = self._load_sessions()
        
        # Batch MCPs for better performance
        mcp_batch = []
        
        for session in sessions:
            try:
                # Create session entity and assets
                session_mcps = self._process_session(session)
                mcp_batch.extend(session_mcps)
                
                # Emit batch if it reaches the configured size
                if len(mcp_batch) >= self.config.batch_size:
                    yield from self._emit_batch(mcp_batch)
                    mcp_batch = []
                    
                self.report.report_session_processed(session.session_id)
                
            except Exception as e:
                self.report.report_error(f"Failed to process session {session.session_id}: {e}")
                logger.exception(f"Error processing session {session.session_id}")
        
        # Emit remaining MCPs
        if mcp_batch:
            yield from self._emit_batch(mcp_batch)
        
        # Create entity MCPs with updated counts
        yield from self._create_entity_mcps()
        
        # Create lineage relationships if enabled
        if self.config.include_lineage:
            yield from self._create_lineage_mcps()
    
    def _load_sessions(self) -> List[SessionData]:
        """Load session data from configured path."""
        sessions = []
        data_path = pathlib.Path(self.config.data_path)
        
        if data_path.is_file():
            # Single file
            sessions.append(self._load_session_file(data_path))
        elif data_path.is_dir():
            # Directory of files
            for json_file in data_path.glob("*.json"):
                try:
                    sessions.append(self._load_session_file(json_file))
                except Exception as e:
                    self.report.report_error(f"Failed to load {json_file}: {e}")
        else:
            raise ValueError(f"Data path does not exist: {data_path}")
        
        logger.info(f"Loaded {len(sessions)} sessions")
        return sessions
    
    def _load_session_file(self, file_path: pathlib.Path) -> SessionData:
        """Load a single session JSON file."""
        with open(file_path, "r") as f:
            data = json.load(f)
        
        return SessionData(
            session_id=data.get("session_id", file_path.stem),
            dataset=data.get("dataset", ""),
            timestamp=self._parse_timestamp(data.get("timestamp")),
            tables_found=data.get("tables_found", []),
            results=data.get("results", {}),
            metadata=data.get("metadata", {}),
        )
    
    def _parse_timestamp(self, timestamp: Optional[str]) -> Optional[datetime]:
        """Parse timestamp string to datetime."""
        if not timestamp:
            return None
        try:
            return datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        except Exception:
            return None
    
    def _process_session(self, session: SessionData) -> List[MetadataChangeProposalWrapper]:
        """Process a single session and generate MCPs."""
        mcps = []
        
        # Create session entity MCP
        session_urn = self._get_session_urn(session.session_id)
        
        # Build custom properties
        custom_props = {}
        if session.timestamp:
            custom_props["collection_timestamp"] = str(int(session.timestamp.timestamp() * 1000))
        
        # Add other metadata (excluding fields that will be structured properties)
        if session.metadata:
            for key, value in session.metadata.items():
                # Skip fields that will be structured properties
                if key not in ["total_episodes", "location", "task", "sim_data", "collector", "is_raw_data"]:
                    custom_props[key] = json.dumps(value) if isinstance(value, (dict, list)) else str(value)
        
        # Extract metadata for RoboticSessionInfo
        total_episodes = None
        location_model_name = None
        task_model_name = None
        sim_data = None
        collector = None
        is_raw_data = None
        
        if session.metadata:
            total_episodes = session.metadata.get("total_episodes")
            if "location" in session.metadata and isinstance(session.metadata["location"], dict):
                location_model_name = session.metadata["location"].get("model_name")
            if "task" in session.metadata and isinstance(session.metadata["task"], dict):
                task_model_name = session.metadata["task"].get("model_name")
            sim_data = session.metadata.get("sim_data")
            collector = session.metadata.get("collector")
            is_raw_data = session.metadata.get("is_raw_data")
        
        # Create RoboticSessionInfo aspect  
        session_info = RoboticSessionInfo(
            displayName=f"Robotics Session {session.session_id}",
            dataset=session.dataset,
            tablesFound=session.tables_found if isinstance(session.tables_found, int) else len(session.tables_found),
            collectedAt=int(session.timestamp.timestamp() * 1000) if session.timestamp else 0,
            customProperties=custom_props if custom_props else {},
            totalEpisodes=total_episodes,
            collector=collector,
            isRawData=is_raw_data,
            simData=sim_data,
            taskName=task_model_name,
            taskId=None,  # We don't have taskId in the data
            locationName=location_model_name,
            locationId=None,  # We don't have locationId in the data
            description=None,  # We don't have description in the data
        )
        
        mcps.append(
            MetadataChangeProposalWrapper(
                entityUrn=session_urn,
                aspect=session_info,
            )
        )
        
        # Add structured properties from collection_metadata
        structured_props = []
        if session.metadata:
            # Total episodes
            if "total_episodes" in session.metadata:
                structured_props.append(
                    StructuredPropertyValueAssignmentClass(
                        propertyUrn="urn:li:structuredProperty:io.robotics.totalEpisodes",
                        values=[float(session.metadata["total_episodes"])]
                    )
                )
            
            # Location model name
            if "location" in session.metadata and isinstance(session.metadata["location"], dict):
                if "model_name" in session.metadata["location"]:
                    structured_props.append(
                        StructuredPropertyValueAssignmentClass(
                            propertyUrn="urn:li:structuredProperty:io.robotics.locationModelName",
                            values=[str(session.metadata["location"]["model_name"])]
                        )
                    )
            
            # Task model name
            if "task" in session.metadata and isinstance(session.metadata["task"], dict):
                if "model_name" in session.metadata["task"]:
                    structured_props.append(
                        StructuredPropertyValueAssignmentClass(
                            propertyUrn="urn:li:structuredProperty:io.robotics.taskModelName",
                            values=[str(session.metadata["task"]["model_name"])]
                        )
                    )
            
            # Sim data
            if "sim_data" in session.metadata:
                structured_props.append(
                    StructuredPropertyValueAssignmentClass(
                        propertyUrn="urn:li:structuredProperty:io.robotics.simData",
                        values=[str(session.metadata["sim_data"]).lower()]
                    )
                )
            
            # Collector
            if "collector" in session.metadata:
                structured_props.append(
                    StructuredPropertyValueAssignmentClass(
                        propertyUrn="urn:li:structuredProperty:io.robotics.collector",
                        values=[str(session.metadata["collector"])]
                    )
                )
            
            # Is raw data
            if "is_raw_data" in session.metadata:
                structured_props.append(
                    StructuredPropertyValueAssignmentClass(
                        propertyUrn="urn:li:structuredProperty:io.robotics.isRawData",
                        values=[str(session.metadata["is_raw_data"]).lower()]
                    )
                )
        
        if structured_props:
            mcps.append(
                MetadataChangeProposalWrapper(
                    entityUrn=session_urn,
                    aspect=StructuredPropertiesClass(properties=structured_props),
                )
            )
        
        # Add status aspect
        mcps.append(
            MetadataChangeProposalWrapper(
                entityUrn=session_urn,
                aspect=StatusClass(removed=False),
            )
        )
        
        # Process assets for each table
        for table_name, assets in session.results.items():
            for asset_data in assets:
                asset_mcps = self._process_asset(
                    asset_data, 
                    table_name, 
                    session.session_id
                )
                mcps.extend(asset_mcps)
        
        return mcps
    
    def _process_asset(
        self, 
        asset_data: Dict[str, Any], 
        table_name: str, 
        session_id: str
    ) -> List[MetadataChangeProposalWrapper]:
        """Process a single asset and generate MCPs."""
        mcps = []
        
        # Resolve entity for this asset
        entity_data = self.entity_resolver.resolve_entity(
            asset_data, 
            table_name, 
            session_id,
            use_default_entity=(not asset_data.get("name"))
        )
        
        # Generate asset ID
        asset_id = self._generate_asset_id(session_id, table_name, asset_data)
        asset_urn = self._get_asset_urn(asset_id)
        
        # Store all properties as JSON for searchability
        properties_json = {}
        if self.config.include_properties:
            for key, value in asset_data.items():
                if key not in ["name", "references"]:
                    properties_json[key] = value
        
        # Create RoboticAssetInfo aspect
        asset_info = RoboticAssetInfo(
            name=asset_data.get("name", "Unnamed Asset"),
            entityId=entity_data["entity_id"],
            tableName=table_name,
            tableBaseName=table_name.rsplit("_v", 1)[0] if "_v" in table_name else table_name,
            capturedAt=int(datetime.now().timestamp() * 1000),
            properties=json.dumps(properties_json) if properties_json else "",
            databaseName=asset_data.get("database_name"),
            assetReferences=asset_data.get("references", []) if asset_data.get("references") else None,
        )
        
        mcps.append(
            MetadataChangeProposalWrapper(
                entityUrn=asset_urn,
                aspect=asset_info,
            )
        )
        
        # Add status aspect
        mcps.append(
            MetadataChangeProposalWrapper(
                entityUrn=asset_urn,
                aspect=StatusClass(removed=False),
            )
        )
        
        # Add upstream lineage to session
        session_urn = self._get_session_urn(session_id)
        mcps.append(
            MetadataChangeProposalWrapper(
                entityUrn=asset_urn,
                aspect=UpstreamLineageClass(
                    upstreams=[
                        UpstreamClass(
                            dataset=session_urn,
                            type=DatasetLineageTypeClass.TRANSFORMED,
                        )
                    ]
                ),
            )
        )
        
        self.report.report_asset_created(asset_id)
        
        return mcps
    
    def _create_entity_mcps(self) -> Iterable[MetadataWorkUnit]:
        """Create MCPs for all resolved entities."""
        for entity_id, entity_data in self.entity_resolver.entity_cache.items():
            entity_urn = self.entity_resolver.get_entity_urn(entity_id, self.platform)
            
            # Create RoboticEntityInfo aspect
            entity_info = RoboticEntityInfo(
                canonicalName=entity_data["canonical_name"],
                tableName=entity_data["table_name"],
                totalSessions=entity_data["total_sessions"],
                totalSnapshots=entity_data["total_snapshots"],
                firstSeen=int(datetime.now().timestamp() * 1000),
                lastSeen=int(datetime.now().timestamp() * 1000),
                snapshots=None,
            )
            
            mcp = MetadataChangeProposalWrapper(
                entityUrn=entity_urn,
                aspect=entity_info,
            )
            
            yield mcp.as_workunit()
            
            # Add status aspect
            status_mcp = MetadataChangeProposalWrapper(
                entityUrn=entity_urn,
                aspect=StatusClass(removed=False),
            )
            yield status_mcp.as_workunit()
            
            self.report.report_entity_created(entity_id)
    
    def _emit_batch(self, mcps: List[MetadataChangeProposalWrapper]) -> Iterable[MetadataWorkUnit]:
        """Emit a batch of MCPs as workunits."""
        for mcp in mcps:
            yield mcp.as_workunit()
    
    def _get_session_urn(self, session_id: str) -> str:
        """Generate URN for a robotics session."""
        return f"urn:li:roboticSession:{session_id}"
    
    def _get_asset_urn(self, asset_id: str) -> str:
        """Generate URN for a robotic asset."""
        return f"urn:li:roboticAsset:{asset_id}"
    
    def _flatten_properties_for_search(self, properties: dict, prefix: str = "") -> dict:
        """Flatten nested properties into searchable key=value format.
        
        Examples:
            {"color": ["black", "red"]} -> {"color=black": "true", "color=red": "true"}
            {"firmware": "v4_1_1"} -> {"firmware=v4_1_1": "true"}
            {"wifi_ip": {"text": "10.17.30.67"}} -> {"wifi_ip.text=10.17.30.67": "true"}
        """
        flattened = {}
        
        for key, value in properties.items():
            full_key = f"{prefix}.{key}" if prefix else key
            
            if isinstance(value, list):
                # Handle arrays - create entry for each value
                for item in value:
                    if isinstance(item, dict):
                        # Nested object in array - recurse
                        flattened.update(self._flatten_properties_for_search(item, full_key))
                    elif item is not None and item != "":
                        # Simple value in array
                        search_key = f"{full_key}={str(item).lower()}"
                        flattened[search_key] = "true"
                        
            elif isinstance(value, dict):
                # Handle nested objects
                if 'text' in value:
                    # Special case for {"text": "value"} pattern
                    text_val = value.get('text')
                    if text_val:
                        search_key = f"{full_key}.text={str(text_val).lower()}"
                        flattened[search_key] = "true"
                elif 'related_assets' in value:
                    # Special case for assets with text and references
                    text_val = value.get('text')
                    if text_val:
                        search_key = f"{full_key}.text={str(text_val).lower()}"
                        flattened[search_key] = "true"
                else:
                    # Recursively flatten nested objects
                    flattened.update(self._flatten_properties_for_search(value, full_key))
                    
            elif value is not None and value != "":
                # Simple value
                search_key = f"{full_key}={str(value).lower()}"
                flattened[search_key] = "true"
                
        return flattened
    
    def _generate_asset_id(
        self, 
        session_id: str, 
        table_name: str, 
        asset_data: Dict[str, Any]
    ) -> str:
        """Generate a unique asset ID."""
        # Use name if available, otherwise use a hash of properties
        if asset_data.get("name"):
            return f"{session_id}_{table_name}_{asset_data['name']}"
        else:
            # For nameless assets, use a deterministic hash
            import hashlib
            content = json.dumps(asset_data, sort_keys=True)
            hash_val = hashlib.md5(content.encode()).hexdigest()[:8]
            return f"{session_id}_{table_name}_{hash_val}"
    
    def get_report(self) -> RoboticsSessionSourceReport:
        return self.report
    
    def _create_lineage_mcps(self) -> Iterable[MetadataWorkUnit]:
        """Create lineage relationships between entities."""
        
        # Track lineage between sessions and assets
        session_asset_lineage = {}  # session_id -> list of asset_ids
        
        # For now, we'll create simple lineage showing:
        # 1. Assets upstream from their entities
        # 2. Entities upstream from sessions that contain them
        # 3. Sessions upstream from tables they reference
        
        # This is a simplified implementation - in production you'd want to
        # track actual data flow relationships
        
        # Example: Create lineage from assets to entities
        for entity_id in self.entity_resolver.get_cached_entity_ids():
            entity_urn = self.entity_resolver.get_entity_urn(entity_id, self.platform)
            
            # In a real implementation, we'd track which assets belong to which entities
            # For now, we'll skip this as it requires tracking during asset processing
            
        logger.info("Lineage creation completed (simplified implementation)")
        
        # Return empty iterator for now - full implementation would emit MCPs
        return iter([])