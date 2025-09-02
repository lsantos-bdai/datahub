package com.linkedin.datahub.graphql.types.robotic;

import static com.linkedin.metadata.Constants.*;

import com.linkedin.common.BrowsePathsV2;
import com.linkedin.common.Status;
import com.linkedin.common.urn.Urn;
import com.linkedin.data.DataMap;
import com.linkedin.datahub.graphql.QueryContext;
import com.linkedin.datahub.graphql.generated.EntityType;
import com.linkedin.datahub.graphql.generated.RoboticSession;
import com.linkedin.datahub.graphql.generated.RoboticSessionInfo;
import com.linkedin.datahub.graphql.types.common.mappers.BrowsePathsV2Mapper;
import com.linkedin.datahub.graphql.types.common.mappers.StatusMapper;
import com.linkedin.datahub.graphql.types.common.mappers.StringMapMapper;
import com.linkedin.datahub.graphql.types.common.mappers.util.MappingHelper;
import com.linkedin.datahub.graphql.types.mappers.ModelMapper;
import com.linkedin.entity.EntityResponse;
import com.linkedin.entity.EnvelopedAspectMap;
import com.linkedin.structured.StructuredProperties;
import javax.annotation.Nonnull;
import javax.annotation.Nullable;

public class RoboticSessionMapper implements ModelMapper<EntityResponse, RoboticSession> {

  public static final RoboticSessionMapper INSTANCE = new RoboticSessionMapper();

  public static RoboticSession map(@Nullable final QueryContext context, @Nonnull final EntityResponse entityResponse) {
    return INSTANCE.apply(context, entityResponse);
  }

  public RoboticSession apply(@Nonnull final EntityResponse entityResponse) {
    return apply(null, entityResponse);
  }

  @Override
  public RoboticSession apply(@Nullable final QueryContext context, @Nonnull final EntityResponse entityResponse) {
    final RoboticSession result = new RoboticSession();
    Urn entityUrn = entityResponse.getUrn();

    result.setUrn(entityResponse.getUrn().toString());
    result.setType(EntityType.ROBOTIC_SESSION);
    
    EnvelopedAspectMap aspectMap = entityResponse.getAspects();
    MappingHelper<RoboticSession> mappingHelper = new MappingHelper<>(aspectMap, result);
    
    mappingHelper.mapToResult(
        ROBOTIC_SESSION_INFO_ASPECT_NAME,
        (session, dataMap) -> mapRoboticSessionInfo(context, session, dataMap));
    mappingHelper.mapToResult(
        STATUS_ASPECT_NAME,
        (session, dataMap) -> session.setStatus(StatusMapper.map(context, new Status(dataMap))));
    // TODO: Fix browsePaths mapping - BrowsePathsV2Mapper returns BrowsePathV2, not List<BrowsePath>
    // mappingHelper.mapToResult(
    //     BROWSE_PATHS_V2_ASPECT_NAME,
    //     (session, dataMap) -> session.setBrowsePaths(BrowsePathsV2Mapper.map(context, new BrowsePathsV2(dataMap))));
    // TODO: Fix structured properties mapping
    // mappingHelper.mapToResult(
    //     STRUCTURED_PROPERTIES_ASPECT_NAME,
    //     (session, dataMap) -> session.setStructuredProperties(
    //         com.linkedin.datahub.graphql.types.structuredproperty.StructuredPropertiesMapper.map(
    //             context, new StructuredProperties(dataMap))));
    
    return mappingHelper.getResult();
  }

  private void mapRoboticSessionInfo(@Nullable QueryContext context, @Nonnull RoboticSession session, @Nonnull DataMap dataMap) {
    com.linkedin.robotic.session.RoboticSessionInfo gmsSessionInfo = 
        new com.linkedin.robotic.session.RoboticSessionInfo(dataMap);
    final RoboticSessionInfo result = new RoboticSessionInfo();
    
    result.setDisplayName(gmsSessionInfo.getDisplayName());
    result.setDataset(gmsSessionInfo.getDataset());
    result.setTablesFound(gmsSessionInfo.getTablesFound());
    result.setCollectedAt(gmsSessionInfo.getCollectedAt());
    
    if (gmsSessionInfo.hasTotalEpisodes()) {
      result.setTotalEpisodes(gmsSessionInfo.getTotalEpisodes());
    }
    
    if (gmsSessionInfo.hasCollector()) {
      result.setCollector(gmsSessionInfo.getCollector());
    }
    
    if (gmsSessionInfo.hasIsRawData()) {
      result.setIsRawData(gmsSessionInfo.isIsRawData());
    }
    
    if (gmsSessionInfo.hasSimData()) {
      result.setSimData(gmsSessionInfo.isSimData());
    }
    
    if (gmsSessionInfo.hasTaskName()) {
      result.setTaskName(gmsSessionInfo.getTaskName());
    }
    
    if (gmsSessionInfo.hasTaskId()) {
      result.setTaskId(gmsSessionInfo.getTaskId());
    }
    
    if (gmsSessionInfo.hasLocationName()) {
      result.setLocationName(gmsSessionInfo.getLocationName());
    }
    
    if (gmsSessionInfo.hasLocationId()) {
      result.setLocationId(gmsSessionInfo.getLocationId());
    }
    
    if (gmsSessionInfo.hasDescription()) {
      result.setDescription(gmsSessionInfo.getDescription());
    }
    
    // TODO: Fix custom properties mapping - needs conversion from StringMap to List<CustomPropertiesEntry>
    // if (gmsSessionInfo.hasCustomProperties()) {
    //   result.setCustomProperties(StringMapMapper.map(context, gmsSessionInfo.getCustomProperties()));
    // }
    
    session.setInfo(result);
  }
}