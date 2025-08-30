import re
from typing import Dict, Optional

from functools import lru_cache


class EntityResolver:
    """Resolves assets to entities based on asset names, matching Neo4j implementation."""
    
    def __init__(self) -> None:
        self.entity_cache: Dict[str, Dict[str, str]] = {}
    
    def resolve_entity(
        self, 
        asset_data: Dict[str, any], 
        table_name: str, 
        session_id: str,
        use_default_entity: bool = False
    ) -> Dict[str, str]:
        """
        Resolve an entity for an asset, matching Neo4j entity resolution logic.
        
        Args:
            asset_data: Asset data dictionary
            table_name: Name of the table the asset belongs to
            session_id: Session ID
            use_default_entity: Whether to use the default entity for the table
            
        Returns:
            Dictionary with entity_id and canonical_name
        """
        if use_default_entity or not asset_data.get("name"):
            # Use table-level default entity for nameless records
            entity_id = f"{table_name}_default_entity"
            canonical_name = f"{table_name} (Default Entity)"
        else:
            # Use name-based entity resolution for normal assets
            canonical_name = asset_data["name"]
            # Include table name in entity ID to avoid cross-table conflicts
            entity_id = self._generate_entity_id(table_name, canonical_name)
        
        # Check cache first
        if entity_id in self.entity_cache:
            return self.entity_cache[entity_id]
        
        # Create entity data
        entity_data = {
            "entity_id": entity_id,
            "canonical_name": canonical_name,
            "table_name": table_name,
            "total_sessions": 1,  # Will be updated during ingestion
            "total_snapshots": 1,  # Will be updated during ingestion
        }
        
        # Cache the entity
        self.entity_cache[entity_id] = entity_data
        return entity_data
    
    @staticmethod
    def _generate_entity_id(table_name: str, canonical_name: str) -> str:
        """
        Generate entity ID from table name and canonical name.
        Matches the pattern from Neo4j: e-{table}-{name} with normalization.
        """
        combined = f"e-{table_name}-{canonical_name}".lower()
        # Replace non-alphanumeric characters with hyphens
        normalized = re.sub(r"[^a-z0-9-]", "-", combined)
        # Remove multiple consecutive hyphens
        normalized = re.sub(r"-+", "-", normalized)
        return normalized
    
    def clear_cache(self) -> None:
        """Clear the entity cache."""
        self.entity_cache.clear()
    
    def get_cached_entity_ids(self) -> list[str]:
        """Get all cached entity IDs."""
        return list(self.entity_cache.keys())
    
    def get_entity_urn(self, entity_id: str, platform: str = "robotics") -> str:
        """
        Generate a DataHub URN for a robotic entity.
        
        Args:
            entity_id: The entity ID
            platform: Platform name
            
        Returns:
            DataHub URN string
        """
        return f"urn:li:roboticEntity:({platform},{entity_id})"