package com.linkedin.datahub.graphql.types.robotic;

import static com.linkedin.metadata.Constants.*;

import com.linkedin.common.BrowsePathsV2;
import com.linkedin.common.Status;
import com.linkedin.common.urn.Urn;
import com.linkedin.data.DataMap;
import com.linkedin.datahub.graphql.generated.EntityType;
import com.linkedin.datahub.graphql.generated.RoboticEntity;
import com.linkedin.datahub.graphql.generated.RoboticEntityInfo;
import com.linkedin.datahub.graphql.types.common.mappers.BrowsePathsV2Mapper;
import com.linkedin.datahub.graphql.types.common.mappers.StatusMapper;
import com.linkedin.datahub.graphql.types.common.mappers.util.MappingHelper;
import com.linkedin.datahub.graphql.types.mappers.ModelMapper;
import com.linkedin.entity.EntityResponse;
import com.linkedin.entity.EnvelopedAspectMap;
import com.linkedin.structured.StructuredProperties;
import javax.annotation.Nonnull;

public class RoboticEntityMapper implements ModelMapper<EntityResponse, RoboticEntity> {

  public static final RoboticEntityMapper INSTANCE = new RoboticEntityMapper();

  public static RoboticEntity map(@Nonnull final EntityResponse entityResponse) {
    return INSTANCE.apply(entityResponse);
  }

  @Override
  public RoboticEntity apply(@Nonnull final EntityResponse entityResponse) {
    final RoboticEntity result = new RoboticEntity();
    Urn entityUrn = entityResponse.getUrn();

    result.setUrn(entityResponse.getUrn().toString());
    result.setType(EntityType.ROBOTIC_ENTITY);
    
    EnvelopedAspectMap aspectMap = entityResponse.getAspects();
    MappingHelper<RoboticEntity> mappingHelper = new MappingHelper<>(aspectMap, result);
    
    mappingHelper.mapToResult(
        ROBOTIC_ENTITY_INFO_ASPECT_NAME,
        (aspect) -> result.setInfo(mapRoboticEntityInfo(aspect)));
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

  private RoboticEntityInfo mapRoboticEntityInfo(DataMap data) {
    com.linkedin.robotic.entity.RoboticEntityInfo gmsEntityInfo = 
        new com.linkedin.robotic.entity.RoboticEntityInfo(data);
    final RoboticEntityInfo result = new RoboticEntityInfo();
    
    result.setName(gmsEntityInfo.getName());
    result.setEntityId(gmsEntityInfo.getEntityId());
    result.setType(gmsEntityInfo.getType());
    
    if (gmsEntityInfo.hasTableName()) {
      result.setTableName(gmsEntityInfo.getTableName());
    }
    
    if (gmsEntityInfo.hasDatabaseName()) {
      result.setDatabaseName(gmsEntityInfo.getDatabaseName());
    }
    
    if (gmsEntityInfo.hasProperties()) {
      result.setProperties(gmsEntityInfo.getProperties());
    }
    
    if (gmsEntityInfo.hasFirstSeenAt()) {
      result.setFirstSeenAt(gmsEntityInfo.getFirstSeenAt());
    }
    
    if (gmsEntityInfo.hasLastSeenAt()) {
      result.setLastSeenAt(gmsEntityInfo.getLastSeenAt());
    }
    
    if (gmsEntityInfo.hasOccurrenceCount()) {
      result.setOccurrenceCount(gmsEntityInfo.getOccurrenceCount());
    }
    
    if (gmsEntityInfo.hasSessions()) {
      result.setSessions(gmsEntityInfo.getSessions().getStringList());
    }
    
    if (gmsEntityInfo.hasDescription()) {
      result.setDescription(gmsEntityInfo.getDescription());
    }
    
    if (gmsEntityInfo.hasTags()) {
      result.setTags(gmsEntityInfo.getTags().getStringList());
    }
    
    return result;
  }
}