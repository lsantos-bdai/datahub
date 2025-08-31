# Custom DataHub GMS image with robotic entity registry
FROM acryldata/datahub-gms:head

# Copy our custom entity registry that includes robotic entities
COPY metadata-models/src/main/resources/entity-registry.yml /datahub/datahub-gms/resources/entity-registry.yml

# Copy the compiled war file with robotic entities
COPY metadata-service/war/build/libs/war.war /datahub/datahub-gms/bin/war.war

# Ensure proper permissions
USER root
RUN chown -R datahub:datahub /datahub/datahub-gms/resources/entity-registry.yml \
    && chown -R datahub:datahub /datahub/datahub-gms/bin/war.war
USER datahub