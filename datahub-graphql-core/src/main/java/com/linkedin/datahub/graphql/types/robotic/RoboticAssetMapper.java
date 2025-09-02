package com.linkedin.datahub.graphql.types.robotic;

import static com.linkedin.metadata.Constants.*;

import com.linkedin.common.BrowsePathsV2;
import com.linkedin.common.Status;
import com.linkedin.common.urn.Urn;
import com.linkedin.data.DataMap;
import com.linkedin.datahub.graphql.generated.EntityType;
import com.linkedin.datahub.graphql.generated.RoboticAsset;
import com.linkedin.datahub.graphql.generated.RoboticAssetInfo;
import com.linkedin.datahub.graphql.types.common.mappers.BrowsePathsV2Mapper;
import com.linkedin.datahub.graphql.types.common.mappers.StatusMapper;
import com.linkedin.datahub.graphql.types.common.mappers.util.MappingHelper;
import com.linkedin.datahub.graphql.types.mappers.ModelMapper;
import com.linkedin.entity.EntityResponse;
import com.linkedin.entity.EnvelopedAspectMap;
import com.linkedin.structured.StructuredProperties;
import javax.annotation.Nonnull;

public class RoboticAssetMapper implements ModelMapper<EntityResponse, RoboticAsset> {

  public static final RoboticAssetMapper INSTANCE = new RoboticAssetMapper();

  public static RoboticAsset map(@Nonnull final EntityResponse entityResponse) {
    return INSTANCE.apply(entityResponse);
  }

  @Override
  public RoboticAsset apply(@Nonnull final EntityResponse entityResponse) {
    final RoboticAsset result = new RoboticAsset();
    Urn entityUrn = entityResponse.getUrn();

    result.setUrn(entityResponse.getUrn().toString());
    result.setType(EntityType.ROBOTIC_ASSET);
    
    EnvelopedAspectMap aspectMap = entityResponse.getAspects();
    MappingHelper<RoboticAsset> mappingHelper = new MappingHelper<>(aspectMap, result);
    
    mappingHelper.mapToResult(
        ROBOTIC_ASSET_INFO_ASPECT_NAME,
        (aspect) -> result.setInfo(mapRoboticAssetInfo(aspect)));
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

  private RoboticAssetInfo mapRoboticAssetInfo(DataMap data) {
    com.linkedin.robotic.asset.RoboticAssetInfo gmsAssetInfo = 
        new com.linkedin.robotic.asset.RoboticAssetInfo(data);
    final RoboticAssetInfo result = new RoboticAssetInfo();
    
    result.setName(gmsAssetInfo.getName());
    result.setEntityId(gmsAssetInfo.getEntityId());
    result.setTableName(gmsAssetInfo.getTableName());
    result.setTableBaseName(gmsAssetInfo.getTableBaseName());
    
    if (gmsAssetInfo.hasDatabaseName()) {
      result.setDatabaseName(gmsAssetInfo.getDatabaseName());
    }
    
    result.setCapturedAt(gmsAssetInfo.getCapturedAt());
    
    if (gmsAssetInfo.hasSchema()) {
      result.setSchema(gmsAssetInfo.getSchema());
    }
    
    if (gmsAssetInfo.hasProperties()) {
      result.setProperties(gmsAssetInfo.getProperties());
    }
    
    if (gmsAssetInfo.hasSessionId()) {
      result.setSessionId(gmsAssetInfo.getSessionId());
    }
    
    if (gmsAssetInfo.hasDescription()) {
      result.setDescription(gmsAssetInfo.getDescription());
    }
    
    if (gmsAssetInfo.hasTags()) {
      result.setTags(gmsAssetInfo.getTags().getStringList());
    }
    
    return result;
  }
}