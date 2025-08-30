from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
from datetime import datetime


@dataclass
class SessionData:
    """Represents a robotics session from JSON."""
    
    session_id: str
    dataset: str
    timestamp: Optional[datetime] = None
    tables_found: List[str] = field(default_factory=list)
    results: Dict[str, List[Dict[str, Any]]] = field(default_factory=dict)
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AssetData:
    """Represents a robotics asset."""
    
    asset_id: str
    session_id: str
    table_name: str
    entity_id: str
    name: Optional[str] = None
    database_id: Optional[str] = None
    platform_id: Optional[str] = None
    properties: Dict[str, Any] = field(default_factory=dict)
    references: List[str] = field(default_factory=list)


@dataclass
class EntityData:
    """Represents a robotics entity."""
    
    entity_id: str
    canonical_name: str
    table_name: str
    total_sessions: int = 0
    total_snapshots: int = 0


@dataclass
class TableData:
    """Represents a robotics table schema."""
    
    table_id: str
    table_name: str
    version: Optional[str] = None
    schema_json: Optional[str] = None
    fields: List[Dict[str, Any]] = field(default_factory=list)
    created_at: Optional[datetime] = None
    
    
@dataclass
class IngestionStats:
    """Tracks ingestion statistics."""
    
    sessions_processed: int = 0
    assets_created: int = 0
    entities_created: int = 0
    tables_created: int = 0
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)