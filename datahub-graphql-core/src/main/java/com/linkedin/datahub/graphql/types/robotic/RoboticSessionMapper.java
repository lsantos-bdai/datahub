package com.linkedin.datahub.graphql.types.robotic;

import static com.linkedin.metadata.Constants.*;

import com.linkedin.common.BrowsePathsV2;
import com.linkedin.common.Status;
import com.linkedin.common.urn.Urn;
import com.linkedin.data.DataMap;
import com.linkedin.datahub.graphql.generated.EntityType;
import com.linkedin.datahub.graphql.generated.RoboticSession;
import com.linkedin.datahub.graphql.generated.RoboticSessionInfo;
import com.linkedin.datahub.graphql.types.common.mappers.BrowsePathsV2Mapper;
import com.linkedin.datahub.graphql.types.common.mappers.StatusMapper;
import com.linkedin.datahub.graphql.types.common.mappers.util.MappingHelper;
import com.linkedin.datahub.graphql.types.mappers.ModelMapper;
import com.linkedin.entity.EntityResponse;
import com.linkedin.entity.EnvelopedAspectMap;
import com.linkedin.structured.StructuredProperties;
import javax.annotation.Nonnull;

public class RoboticSessionMapper implements ModelMapper<EntityResponse, RoboticSession> {

  public static final RoboticSessionMapper INSTANCE = new RoboticSessionMapper();

  public static RoboticSession map(@Nonnull final EntityResponse entityResponse) {
    return INSTANCE.apply(entityResponse);
  }

  @Override
  public RoboticSession apply(@Nonnull final EntityResponse entityResponse) {
    final RoboticSession result = new RoboticSession();
    Urn entityUrn = entityResponse.getUrn();

    result.setUrn(entityResponse.getUrn().toString());
    result.setType(EntityType.ROBOTIC_SESSION);
    
    EnvelopedAspectMap aspectMap = entityResponse.getAspects();
    MappingHelper<RoboticSession> mappingHelper = new MappingHelper<>(aspectMap, result);
    
    mappingHelper.mapToResult(
        ROBOTIC_SESSION_INFO_ASPECT_NAME,
        (aspect) -> result.setInfo(mapRoboticSessionInfo(aspect)));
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

  private RoboticSessionInfo mapRoboticSessionInfo(DataMap data) {
    com.linkedin.robotic.session.RoboticSessionInfo gmsSessionInfo = 
        new com.linkedin.robotic.session.RoboticSessionInfo(data);
    final RoboticSessionInfo result = new RoboticSessionInfo();
    
    result.setName(gmsSessionInfo.getName());
    result.setSessionId(gmsSessionInfo.getSessionId());
    
    if (gmsSessionInfo.hasEnvironment()) {
      result.setEnvironment(gmsSessionInfo.getEnvironment());
    }
    
    if (gmsSessionInfo.hasCollection()) {
      result.setCollection(gmsSessionInfo.getCollection());
    }
    
    if (gmsSessionInfo.hasDatabaseName()) {
      result.setDatabaseName(gmsSessionInfo.getDatabaseName());
    }
    
    if (gmsSessionInfo.hasStartTime()) {
      result.setStartTime(gmsSessionInfo.getStartTime());
    }
    
    if (gmsSessionInfo.hasEndTime()) {
      result.setEndTime(gmsSessionInfo.getEndTime());
    }
    
    if (gmsSessionInfo.hasDuration()) {
      result.setDuration(gmsSessionInfo.getDuration());
    }
    
    if (gmsSessionInfo.hasAssetCount()) {
      result.setAssetCount(gmsSessionInfo.getAssetCount());
    }
    
    if (gmsSessionInfo.hasEntityCount()) {
      result.setEntityCount(gmsSessionInfo.getEntityCount());
    }
    
    if (gmsSessionInfo.hasMetadata()) {
      result.setMetadata(gmsSessionInfo.getMetadata());
    }
    
    if (gmsSessionInfo.hasDescription()) {
      result.setDescription(gmsSessionInfo.getDescription());
    }
    
    if (gmsSessionInfo.hasTags()) {
      result.setTags(gmsSessionInfo.getTags().getStringList());
    }
    
    return result;
  }
}