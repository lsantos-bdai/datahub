import pytest

from datahub.ingestion.source.robotics.entity_resolver import EntityResolver


class TestEntityResolver:
    """Test cases for EntityResolver."""
    
    def test_resolve_entity_with_name(self):
        """Test entity resolution with a named asset."""
        resolver = EntityResolver()
        
        asset_data = {
            "name": "robot_arm_1",
            "database_id": "db123",
            "platform_id": "ros",
        }
        
        entity = resolver.resolve_entity(
            asset_data, 
            "manipulators", 
            "session_001"
        )
        
        assert entity["entity_id"] == "e-manipulators-robot-arm-1"
        assert entity["canonical_name"] == "robot_arm_1"
        assert entity["table_name"] == "manipulators"
    
    def test_resolve_entity_without_name(self):
        """Test entity resolution for nameless asset."""
        resolver = EntityResolver()
        
        asset_data = {
            "database_id": "db123",
            "platform_id": "ros",
        }
        
        entity = resolver.resolve_entity(
            asset_data, 
            "collection_metadata", 
            "session_001",
            use_default_entity=True
        )
        
        assert entity["entity_id"] == "collection_metadata_default_entity"
        assert entity["canonical_name"] == "collection_metadata (Default Entity)"
        assert entity["table_name"] == "collection_metadata"
    
    def test_entity_cache(self):
        """Test that entities are cached properly."""
        resolver = EntityResolver()
        
        asset_data = {"name": "sensor_1"}
        
        # First resolution
        entity1 = resolver.resolve_entity(asset_data, "sensors", "session_001")
        
        # Second resolution with same data
        entity2 = resolver.resolve_entity(asset_data, "sensors", "session_002")
        
        # Should get the same entity from cache
        assert entity1["entity_id"] == entity2["entity_id"]
        assert len(resolver.entity_cache) == 1
    
    def test_entity_id_normalization(self):
        """Test entity ID normalization."""
        resolver = EntityResolver()
        
        asset_data = {
            "name": "Robot ARM #1 (Test)",
        }
        
        entity = resolver.resolve_entity(asset_data, "test_table", "session_001")
        
        # Should normalize special characters to hyphens
        assert entity["entity_id"] == "e-test-table-robot-arm--1--test-"
    
    def test_clear_cache(self):
        """Test cache clearing."""
        resolver = EntityResolver()
        
        # Add some entities
        resolver.resolve_entity({"name": "test1"}, "table1", "session_001")
        resolver.resolve_entity({"name": "test2"}, "table2", "session_001")
        
        assert len(resolver.entity_cache) == 2
        
        resolver.clear_cache()
        
        assert len(resolver.entity_cache) == 0
    
    def test_get_entity_urn(self):
        """Test URN generation."""
        resolver = EntityResolver()
        
        urn = resolver.get_entity_urn("test-entity-id", "robotics")
        assert urn == "urn:li:roboticEntity:(robotics,test-entity-id)"
        
        urn_custom = resolver.get_entity_urn("test-entity-id", "custom-platform")
        assert urn_custom == "urn:li:roboticEntity:(custom-platform,test-entity-id)"