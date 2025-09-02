package com.linkedin.datahub.graphql.types.robotic;

import static com.linkedin.metadata.Constants.*;

import com.google.common.collect.ImmutableSet;
import com.linkedin.common.urn.Urn;
import com.linkedin.common.urn.UrnUtils;
import com.linkedin.datahub.graphql.QueryContext;
import com.linkedin.datahub.graphql.generated.Entity;
import com.linkedin.datahub.graphql.generated.EntityType;
import com.linkedin.datahub.graphql.generated.RoboticTable;
import com.linkedin.datahub.graphql.types.SearchableEntityType;
import com.linkedin.datahub.graphql.resolvers.ResolverUtils;
import com.linkedin.datahub.graphql.types.mappers.AutoCompleteResultsMapper;
import com.linkedin.datahub.graphql.types.mappers.UrnSearchResultsMapper;
import com.linkedin.entity.EntityResponse;
import com.linkedin.entity.client.EntityClient;
import com.linkedin.metadata.query.filter.Filter;
import com.linkedin.metadata.search.SearchResult;
import graphql.execution.DataFetcherResult;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.function.Function;
import java.util.stream.Collectors;
import javax.annotation.Nonnull;
import javax.annotation.Nullable;

public class RoboticTableType implements SearchableEntityType<RoboticTable, String> {

  private static final Set<String> ASPECTS_TO_RESOLVE =
      ImmutableSet.of(
          "roboticTableKey",
          "roboticTableInfo",
          SCHEMA_METADATA_ASPECT_NAME,
          STATUS_ASPECT_NAME,
          STRUCTURED_PROPERTIES_ASPECT_NAME,
          BROWSE_PATHS_ASPECT_NAME,
          BROWSE_PATHS_V2_ASPECT_NAME);

  private static final String ENTITY_NAME = "roboticTable";
  
  private final EntityClient entityClient;

  public RoboticTableType(final EntityClient entityClient) {
    this.entityClient = entityClient;
  }

  @Override
  public EntityType type() {
    return EntityType.ROBOTIC_TABLE;
  }

  @Override
  public Function<Entity, String> getKeyProvider() {
    return entity -> ((RoboticTable) entity).getUrn();
  }

  @Override
  public Class<RoboticTable> objectClass() {
    return RoboticTable.class;
  }

  @Override
  public List<DataFetcherResult<RoboticTable>> batchLoad(
      @Nonnull List<String> urns, @Nonnull QueryContext context) throws Exception {
    final List<Urn> roboticTableUrns =
        urns.stream().map(UrnUtils::getUrn).collect(Collectors.toList());

    try {
      final Map<Urn, EntityResponse> entities =
          entityClient.batchGetV2(
              context.getOperationContext(),
              ROBOTIC_TABLE_ENTITY_NAME,
              new HashSet<>(roboticTableUrns),
              ASPECTS_TO_RESOLVE);

      final List<EntityResponse> gmsResults = new ArrayList<>();
      for (Urn urn : roboticTableUrns) {
        gmsResults.add(entities.getOrDefault(urn, null));
      }
      return gmsResults.stream()
          .map(
              gmsResult ->
                  gmsResult == null
                      ? null
                      : DataFetcherResult.<RoboticTable>newResult()
                          .data(RoboticTableMapper.map(gmsResult))
                          .build())
          .collect(Collectors.toList());
    } catch (Exception e) {
      throw new RuntimeException("Failed to batch load RoboticTables", e);
    }
  }

  @Override
  public DataFetcherResult<com.linkedin.datahub.graphql.generated.SearchResults> search(
      @Nonnull String query,
      @Nullable List<com.linkedin.datahub.graphql.generated.FacetFilterInput> filters,
      int start,
      int count,
      @Nonnull QueryContext context)
      throws Exception {
    final Map<String, String> facetFilters = ResolverUtils.buildFacetFilters(filters, Set.of());
    final SearchResult searchResult =
        entityClient.search(
            context.getOperationContext().withSearchFlags(flags -> flags.setFulltext(true)),
            ENTITY_NAME,
            query,
            facetFilters,
            start,
            count);
    return DataFetcherResult.<com.linkedin.datahub.graphql.generated.SearchResults>newResult()
        .data(UrnSearchResultsMapper.map(context, searchResult))
        .build();
  }

  @Override
  public com.linkedin.datahub.graphql.generated.AutoCompleteResults autoComplete(
      @Nonnull String query,
      @Nullable String field,
      @Nullable Filter filters,
      int limit,
      @Nonnull QueryContext context)
      throws Exception {
    final com.linkedin.metadata.query.AutoCompleteResult result =
        entityClient.autoComplete(
            context.getOperationContext(),
            ENTITY_NAME,
            query,
            filters,
            limit);
    return AutoCompleteResultsMapper.map(result);
  }
}