package com.linkedin.common.urn;

import com.linkedin.data.template.Custom;
import com.linkedin.data.template.DirectCoercer;
import com.linkedin.data.template.TemplateOutputCastException;
import java.net.URISyntaxException;

public final class RoboticSessionUrn extends Urn {

  public static final String ENTITY_TYPE = "roboticSession";

  private final String _sessionId;

  public RoboticSessionUrn(String sessionId) {
    super(ENTITY_TYPE, TupleKey.create(sessionId));
    this._sessionId = sessionId;
  }

  public String getSessionIdEntity() {
    return _sessionId;
  }

  public static RoboticSessionUrn createFromString(String rawUrn) throws URISyntaxException {
    return createFromUrn(Urn.createFromString(rawUrn));
  }

  public static RoboticSessionUrn createFromUrn(Urn urn) throws URISyntaxException {
    if (!"li".equals(urn.getNamespace())) {
      throw new URISyntaxException(urn.toString(), "Urn namespace type should be 'li'.");
    } else if (!ENTITY_TYPE.equals(urn.getEntityType())) {
      throw new URISyntaxException(urn.toString(), "Urn entity type should be 'roboticSession'.");
    } else {
      TupleKey key = urn.getEntityKey();
      if (key.size() != 1) {
        throw new URISyntaxException(urn.toString(), "Invalid number of keys.");
      } else {
        try {
          return new RoboticSessionUrn((String) key.getAs(0, String.class));
        } catch (Exception var3) {
          throw new URISyntaxException(
              urn.toString(), "Invalid URN Parameter: '" + var3.getMessage());
        }
      }
    }
  }

  public static RoboticSessionUrn deserialize(String rawUrn) throws URISyntaxException {
    return createFromString(rawUrn);
  }

  static {
    Custom.initializeCustomClass(RoboticSessionUrn.class);
    Custom.registerCoercer(
        new DirectCoercer<RoboticSessionUrn>() {
          public Object coerceInput(RoboticSessionUrn object) throws ClassCastException {
            return object.toString();
          }

          public RoboticSessionUrn coerceOutput(Object object) throws TemplateOutputCastException {
            try {
              return RoboticSessionUrn.createFromString((String) object);
            } catch (URISyntaxException e) {
              throw new TemplateOutputCastException("Invalid URN syntax: " + e.getMessage(), e);
            }
          }
        },
        RoboticSessionUrn.class);
  }
}
