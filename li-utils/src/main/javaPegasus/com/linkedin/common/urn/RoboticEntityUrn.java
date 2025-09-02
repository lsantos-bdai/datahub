package com.linkedin.common.urn;

import com.linkedin.data.template.Custom;
import com.linkedin.data.template.DirectCoercer;
import com.linkedin.data.template.TemplateOutputCastException;
import java.net.URISyntaxException;

public final class RoboticEntityUrn extends Urn {

  public static final String ENTITY_TYPE = "roboticEntity";

  private final String _entityId;

  public RoboticEntityUrn(String entityId) {
    super(ENTITY_TYPE, TupleKey.create(entityId));
    this._entityId = entityId;
  }

  public String getEntityIdEntity() {
    return _entityId;
  }

  public static RoboticEntityUrn createFromString(String rawUrn) throws URISyntaxException {
    return createFromUrn(Urn.createFromString(rawUrn));
  }

  public static RoboticEntityUrn createFromUrn(Urn urn) throws URISyntaxException {
    if (!"li".equals(urn.getNamespace())) {
      throw new URISyntaxException(urn.toString(), "Urn namespace type should be 'li'.");
    } else if (!ENTITY_TYPE.equals(urn.getEntityType())) {
      throw new URISyntaxException(urn.toString(), "Urn entity type should be 'roboticEntity'.");
    } else {
      TupleKey key = urn.getEntityKey();
      if (key.size() != 1) {
        throw new URISyntaxException(urn.toString(), "Invalid number of keys.");
      } else {
        try {
          return new RoboticEntityUrn((String) key.getAs(0, String.class));
        } catch (Exception var3) {
          throw new URISyntaxException(
              urn.toString(), "Invalid URN Parameter: '" + var3.getMessage());
        }
      }
    }
  }

  public static RoboticEntityUrn deserialize(String rawUrn) throws URISyntaxException {
    return createFromString(rawUrn);
  }

  static {
    Custom.initializeCustomClass(RoboticEntityUrn.class);
    Custom.registerCoercer(
        new DirectCoercer<RoboticEntityUrn>() {
          public Object coerceInput(RoboticEntityUrn object) throws ClassCastException {
            return object.toString();
          }

          public RoboticEntityUrn coerceOutput(Object object) throws TemplateOutputCastException {
            try {
              return RoboticEntityUrn.createFromString((String) object);
            } catch (URISyntaxException e) {
              throw new TemplateOutputCastException("Invalid URN syntax: " + e.getMessage(), e);
            }
          }
        },
        RoboticEntityUrn.class);
  }
}
