package com.linkedin.datahub.graphql.types.robotic;

import static com.linkedin.metadata.Constants.*;

import com.linkedin.common.BrowsePathsV2;
import com.linkedin.common.Status;
import com.linkedin.common.urn.Urn;
import com.linkedin.data.DataMap;
import com.linkedin.datahub.graphql.QueryContext;
import com.linkedin.datahub.graphql.generated.EntityType;
import com.linkedin.datahub.graphql.generated.RoboticEntity;
import com.linkedin.datahub.graphql.generated.RoboticEntityInfo;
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

public class RoboticEntityMapper implements ModelMapper<EntityResponse, RoboticEntity> {

  public static final RoboticEntityMapper INSTANCE = new RoboticEntityMapper();

  public static RoboticEntity map(@Nullable final QueryContext context, @Nonnull final EntityResponse entityResponse) {
    return INSTANCE.apply(context, entityResponse);
  }

  public RoboticEntity apply(@Nonnull final EntityResponse entityResponse) {
    return apply(null, entityResponse);
  }

  @Override
  public RoboticEntity apply(@Nullable final QueryContext context, @Nonnull final EntityResponse entityResponse) {
    final RoboticEntity result = new RoboticEntity();
    Urn entityUrn = entityResponse.getUrn();

    result.setUrn(entityResponse.getUrn().toString());
    result.setType(EntityType.ROBOTIC_ENTITY);
    
    EnvelopedAspectMap aspectMap = entityResponse.getAspects();
    MappingHelper<RoboticEntity> mappingHelper = new MappingHelper<>(aspectMap, result);
    
    mappingHelper.mapToResult(
        ROBOTIC_ENTITY_INFO_ASPECT_NAME,
        (entity, dataMap) -> mapRoboticEntityInfo(context, entity, dataMap));
    mappingHelper.mapToResult(
        STATUS_ASPECT_NAME,
        (entity, dataMap) -> entity.setStatus(StatusMapper.map(context, new Status(dataMap))));
    // TODO: Fix browsePaths and structured properties mapping
    // mappingHelper.mapToResult(
    //     BROWSE_PATHS_V2_ASPECT_NAME,
    //     (entity, dataMap) -> entity.setBrowsePaths(BrowsePathsV2Mapper.map(context, new BrowsePathsV2(dataMap))));
    // mappingHelper.mapToResult(
    //     STRUCTURED_PROPERTIES_ASPECT_NAME,
    //     (entity, dataMap) -> entity.setStructuredProperties(
    //         com.linkedin.datahub.graphql.types.structuredproperty.StructuredPropertiesMapper.map(
    //             context, new StructuredProperties(dataMap))));
    
    return mappingHelper.getResult();
  }

  private void mapRoboticEntityInfo(@Nullable QueryContext context, @Nonnull RoboticEntity entity, @Nonnull DataMap dataMap) {
    com.linkedin.robotic.entity.RoboticEntityInfo gmsEntityInfo = 
        new com.linkedin.robotic.entity.RoboticEntityInfo(dataMap);
    final RoboticEntityInfo result = new RoboticEntityInfo();
    
    result.setCanonicalName(gmsEntityInfo.getCanonicalName());
    result.setTableName(gmsEntityInfo.getTableName());
    result.setTotalSessions(gmsEntityInfo.getTotalSessions());
    result.setTotalSnapshots(gmsEntityInfo.getTotalSnapshots());
    result.setFirstSeen(gmsEntityInfo.getFirstSeen());
    result.setLastSeen(gmsEntityInfo.getLastSeen());
    
    if (gmsEntityInfo.hasSnapshots()) {
      result.setSnapshots(
          gmsEntityInfo.getSnapshots().stream()
              .map(urn -> UrnToEntityMapper.map(context, urn))
              .collect(Collectors.toList()));
    }
    
    entity.setInfo(result);
  }
}