package com.linkedin.datahub.graphql.types.robotic;

import static com.linkedin.metadata.Constants.*;

import com.linkedin.common.BrowsePathsV2;
import com.linkedin.common.Status;
import com.linkedin.common.urn.Urn;
import com.linkedin.data.DataMap;
import com.linkedin.datahub.graphql.QueryContext;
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
import javax.annotation.Nullable;

public class RoboticTableMapper implements ModelMapper<EntityResponse, RoboticTable> {

  public static final RoboticTableMapper INSTANCE = new RoboticTableMapper();

  public static RoboticTable map(@Nullable final QueryContext context, @Nonnull final EntityResponse entityResponse) {
    return INSTANCE.apply(context, entityResponse);
  }

  public RoboticTable apply(@Nonnull final EntityResponse entityResponse) {
    return apply(null, entityResponse);
  }

  @Override
  public RoboticTable apply(@Nullable final QueryContext context, @Nonnull final EntityResponse entityResponse) {
    final RoboticTable result = new RoboticTable();
    Urn entityUrn = entityResponse.getUrn();

    result.setUrn(entityResponse.getUrn().toString());
    result.setType(EntityType.ROBOTIC_TABLE);
    
    EnvelopedAspectMap aspectMap = entityResponse.getAspects();
    MappingHelper<RoboticTable> mappingHelper = new MappingHelper<>(aspectMap, result);
    
    mappingHelper.mapToResult(
        ROBOTIC_TABLE_INFO_ASPECT_NAME,
        (table, dataMap) -> mapRoboticTableInfo(context, table, dataMap));
    // TODO: Fix schema metadata mapping - needs EnvelopedAspect
    // mappingHelper.mapToResult(
    //     SCHEMA_METADATA_ASPECT_NAME,
    //     (table, dataMap) -> table.setSchemaMetadata(SchemaMetadataMapper.map(context, new SchemaMetadata(dataMap), entityUrn)));
    mappingHelper.mapToResult(
        STATUS_ASPECT_NAME,
        (table, dataMap) -> table.setStatus(StatusMapper.map(context, new Status(dataMap))));
    // TODO: Fix browsePaths and structured properties mapping
    // mappingHelper.mapToResult(
    //     BROWSE_PATHS_V2_ASPECT_NAME,
    //     (table, dataMap) -> table.setBrowsePaths(BrowsePathsV2Mapper.map(context, new BrowsePathsV2(dataMap))));
    // mappingHelper.mapToResult(
    //     STRUCTURED_PROPERTIES_ASPECT_NAME,
    //     (table, dataMap) -> table.setStructuredProperties(
    //         com.linkedin.datahub.graphql.types.structuredproperty.StructuredPropertiesMapper.map(
    //             context, new StructuredProperties(dataMap))));
    
    return mappingHelper.getResult();
  }

  private void mapRoboticTableInfo(@Nullable QueryContext context, @Nonnull RoboticTable table, @Nonnull DataMap dataMap) {
    com.linkedin.robotic.table.RoboticTableInfo gmsTableInfo = 
        new com.linkedin.robotic.table.RoboticTableInfo(dataMap);
    final RoboticTableInfo result = new RoboticTableInfo();
    
    result.setDisplayName(gmsTableInfo.getDisplayName());
    result.setBaseName(gmsTableInfo.getBaseName());
    result.setCurrentVersion(gmsTableInfo.getCurrentVersion());
    result.setHasSchema(gmsTableInfo.isHasSchema());
    result.setLastUpdated(gmsTableInfo.getLastUpdated());
    
    if (gmsTableInfo.hasGcsPath()) {
      result.setGcsPath(gmsTableInfo.getGcsPath());
    }
    
    if (gmsTableInfo.hasBigqueryTable()) {
      result.setBigqueryTable(gmsTableInfo.getBigqueryTable());
    }
    
    table.setInfo(result);
  }
}