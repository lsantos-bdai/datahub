package com.linkedin.datahub.graphql.types.robotic;

import static com.linkedin.metadata.Constants.*;

import com.linkedin.common.BrowsePathsV2;
import com.linkedin.common.Status;
import com.linkedin.common.urn.Urn;
import com.linkedin.data.DataMap;
import com.linkedin.datahub.graphql.QueryContext;
import com.linkedin.datahub.graphql.generated.EntityType;
import com.linkedin.datahub.graphql.generated.RoboticAsset;
import com.linkedin.datahub.graphql.generated.RoboticAssetInfo;
import com.linkedin.datahub.graphql.types.common.mappers.BrowsePathsV2Mapper;
import com.linkedin.datahub.graphql.types.common.mappers.StatusMapper;
import com.linkedin.datahub.graphql.types.common.mappers.UrnToEntityMapper;
import com.linkedin.datahub.graphql.types.common.mappers.util.MappingHelper;
import com.linkedin.datahub.graphql.types.mappers.ModelMapper;
import com.linkedin.entity.EntityResponse;
import com.linkedin.entity.EnvelopedAspectMap;
import com.linkedin.structured.StructuredProperties;
import java.util.stream.Collectors;
import javax.annotation.Nonnull;
import javax.annotation.Nullable;

public class RoboticAssetMapper implements ModelMapper<EntityResponse, RoboticAsset> {

  public static final RoboticAssetMapper INSTANCE = new RoboticAssetMapper();

  public static RoboticAsset map(@Nullable final QueryContext context, @Nonnull final EntityResponse entityResponse) {
    return INSTANCE.apply(context, entityResponse);
  }

  public RoboticAsset apply(@Nonnull final EntityResponse entityResponse) {
    return apply(null, entityResponse);
  }

  @Override
  public RoboticAsset apply(@Nullable final QueryContext context, @Nonnull final EntityResponse entityResponse) {
    final RoboticAsset result = new RoboticAsset();
    Urn entityUrn = entityResponse.getUrn();

    result.setUrn(entityResponse.getUrn().toString());
    result.setType(EntityType.ROBOTIC_ASSET);
    
    EnvelopedAspectMap aspectMap = entityResponse.getAspects();
    MappingHelper<RoboticAsset> mappingHelper = new MappingHelper<>(aspectMap, result);
    
    mappingHelper.mapToResult(
        ROBOTIC_ASSET_INFO_ASPECT_NAME,
        (asset, dataMap) -> mapRoboticAssetInfo(context, asset, dataMap));
    mappingHelper.mapToResult(
        STATUS_ASPECT_NAME,
        (asset, dataMap) -> asset.setStatus(StatusMapper.map(context, new Status(dataMap))));
    // TODO: Fix browsePaths and structured properties mapping
    // mappingHelper.mapToResult(
    //     BROWSE_PATHS_V2_ASPECT_NAME,
    //     (asset, dataMap) -> asset.setBrowsePaths(BrowsePathsV2Mapper.map(context, new BrowsePathsV2(dataMap))));
    // mappingHelper.mapToResult(
    //     STRUCTURED_PROPERTIES_ASPECT_NAME,
    //     (asset, dataMap) -> asset.setStructuredProperties(
    //         com.linkedin.datahub.graphql.types.structuredproperty.StructuredPropertiesMapper.map(
    //             context, new StructuredProperties(dataMap))));
    
    return mappingHelper.getResult();
  }

  private void mapRoboticAssetInfo(@Nullable QueryContext context, @Nonnull RoboticAsset asset, @Nonnull DataMap dataMap) {
    com.linkedin.robotic.asset.RoboticAssetInfo gmsAssetInfo = 
        new com.linkedin.robotic.asset.RoboticAssetInfo(dataMap);
    final RoboticAssetInfo result = new RoboticAssetInfo();
    
    result.setName(gmsAssetInfo.getName());
    result.setEntityId(gmsAssetInfo.getEntityId());
    result.setTableName(gmsAssetInfo.getTableName());
    result.setTableBaseName(gmsAssetInfo.getTableBaseName());
    result.setCapturedAt(gmsAssetInfo.getCapturedAt());
    result.setProperties(gmsAssetInfo.getProperties());
    
    if (gmsAssetInfo.hasDatabaseName()) {
      result.setDatabaseName(gmsAssetInfo.getDatabaseName());
    }
    
    if (gmsAssetInfo.hasAssetReferences()) {
      result.setAssetReferences(
          gmsAssetInfo.getAssetReferences().stream()
              .map(urn -> UrnToEntityMapper.map(context, urn))
              .collect(Collectors.toList()));
    }
    
    asset.setInfo(result);
  }
}