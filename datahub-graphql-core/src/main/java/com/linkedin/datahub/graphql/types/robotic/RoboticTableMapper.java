package com.linkedin.datahub.graphql.types.robotic;

import static com.linkedin.metadata.Constants.*;

import com.linkedin.common.BrowsePathsV2;
import com.linkedin.common.Status;
import com.linkedin.common.urn.Urn;
import com.linkedin.data.DataMap;
import com.linkedin.datahub.graphql.generated.EntityType;
import com.linkedin.datahub.graphql.generated.RoboticTable;
import com.linkedin.datahub.graphql.generated.RoboticTableInfo;
import com.linkedin.datahub.graphql.types.common.mappers.BrowsePathsV2Mapper;
import com.linkedin.datahub.graphql.types.common.mappers.StatusMapper;
import com.linkedin.datahub.graphql.types.common.mappers.util.MappingHelper;
import com.linkedin.datahub.graphql.types.dataset.mappers.SchemaMetadataMapper;
import com.linkedin.datahub.graphql.types.mappers.ModelMapper;
import com.linkedin.entity.EntityResponse;
import com.linkedin.entity.EnvelopedAspectMap;
import com.linkedin.schema.SchemaMetadata;
import com.linkedin.structured.StructuredProperties;
import javax.annotation.Nonnull;

public class RoboticTableMapper implements ModelMapper<EntityResponse, RoboticTable> {

  public static final RoboticTableMapper INSTANCE = new RoboticTableMapper();

  public static RoboticTable map(@Nonnull final EntityResponse entityResponse) {
    return INSTANCE.apply(entityResponse);
  }

  @Override
  public RoboticTable apply(@Nonnull final EntityResponse entityResponse) {
    final RoboticTable result = new RoboticTable();
    Urn entityUrn = entityResponse.getUrn();

    result.setUrn(entityResponse.getUrn().toString());
    result.setType(EntityType.ROBOTIC_TABLE);
    
    EnvelopedAspectMap aspectMap = entityResponse.getAspects();
    MappingHelper<RoboticTable> mappingHelper = new MappingHelper<>(aspectMap, result);
    
    mappingHelper.mapToResult(
        ROBOTIC_TABLE_INFO_ASPECT_NAME,
        (aspect) -> result.setInfo(mapRoboticTableInfo(aspect)));
    mappingHelper.mapToResult(
        SCHEMA_METADATA_ASPECT_NAME,
        (aspect) -> result.setSchemaMetadata(SchemaMetadataMapper.map(new SchemaMetadata(aspect.data()), entityUrn)));
    mappingHelper.mapToResult(
        STATUS_ASPECT_NAME,
        (aspect) -> result.setStatus(StatusMapper.map(new Status(aspect.data()))));
    mappingHelper.mapToResult(
        BROWSE_PATHS_V2_ASPECT_NAME,
        (aspect) -> result.setBrowsePaths(BrowsePathsV2Mapper.map(new BrowsePathsV2(aspect.data()))));
    mappingHelper.mapToResult(
        STRUCTURED_PROPERTIES_ASPECT_NAME,
        (aspect) -> result.setStructuredProperties(
            com.linkedin.datahub.graphql.types.structuredproperty.StructuredPropertiesMapper.map(
                new StructuredProperties(aspect.data()))));
    
    return mappingHelper.getResult();
  }

  private RoboticTableInfo mapRoboticTableInfo(DataMap data) {
    com.linkedin.robotic.table.RoboticTableInfo gmsTableInfo = 
        new com.linkedin.robotic.table.RoboticTableInfo(data);
    final RoboticTableInfo result = new RoboticTableInfo();
    
    result.setName(gmsTableInfo.getName());
    result.setTableName(gmsTableInfo.getTableName());
    result.setTableBaseName(gmsTableInfo.getTableBaseName());
    
    if (gmsTableInfo.hasDatabaseName()) {
      result.setDatabaseName(gmsTableInfo.getDatabaseName());
    }
    
    if (gmsTableInfo.hasSchemaUrl()) {
      result.setSchemaUrl(gmsTableInfo.getSchemaUrl());
    }
    
    if (gmsTableInfo.hasSchemaVersion()) {
      result.setSchemaVersion(gmsTableInfo.getSchemaVersion());
    }
    
    if (gmsTableInfo.hasCreatedAt()) {
      result.setCreatedAt(gmsTableInfo.getCreatedAt());
    }
    
    if (gmsTableInfo.hasUpdatedAt()) {
      result.setUpdatedAt(gmsTableInfo.getUpdatedAt());
    }
    
    if (gmsTableInfo.hasFieldCount()) {
      result.setFieldCount(gmsTableInfo.getFieldCount());
    }
    
    if (gmsTableInfo.hasRecordCount()) {
      result.setRecordCount(gmsTableInfo.getRecordCount());
    }
    
    if (gmsTableInfo.hasDescription()) {
      result.setDescription(gmsTableInfo.getDescription());
    }
    
    if (gmsTableInfo.hasTags()) {
      result.setTags(gmsTableInfo.getTags().getStringList());
    }
    
    return result;
  }
}