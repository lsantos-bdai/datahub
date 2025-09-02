package com.linkedin.common.urn;

import com.linkedin.data.template.Custom;
import com.linkedin.data.template.DirectCoercer;
import com.linkedin.data.template.TemplateOutputCastException;
import java.net.URISyntaxException;

public final class RoboticTableUrn extends Urn {

  public static final String ENTITY_TYPE = "roboticTable";

  private final String _tableId;

  public RoboticTableUrn(String tableId) {
    super(ENTITY_TYPE, TupleKey.create(tableId));
    this._tableId = tableId;
  }

  public String getTableIdEntity() {
    return _tableId;
  }

  public static RoboticTableUrn createFromString(String rawUrn) throws URISyntaxException {
    return createFromUrn(Urn.createFromString(rawUrn));
  }

  public static RoboticTableUrn createFromUrn(Urn urn) throws URISyntaxException {
    if (!"li".equals(urn.getNamespace())) {
      throw new URISyntaxException(urn.toString(), "Urn namespace type should be 'li'.");
    } else if (!ENTITY_TYPE.equals(urn.getEntityType())) {
      throw new URISyntaxException(urn.toString(), "Urn entity type should be 'roboticTable'.");
    } else {
      TupleKey key = urn.getEntityKey();
      if (key.size() != 1) {
        throw new URISyntaxException(urn.toString(), "Invalid number of keys.");
      } else {
        try {
          return new RoboticTableUrn((String) key.getAs(0, String.class));
        } catch (Exception var3) {
          throw new URISyntaxException(
              urn.toString(), "Invalid URN Parameter: '" + var3.getMessage());
        }
      }
    }
  }

  public static RoboticTableUrn deserialize(String rawUrn) throws URISyntaxException {
    return createFromString(rawUrn);
  }

  static {
    Custom.initializeCustomClass(RoboticTableUrn.class);
    Custom.registerCoercer(
        new DirectCoercer<RoboticTableUrn>() {
          public Object coerceInput(RoboticTableUrn object) throws ClassCastException {
            return object.toString();
          }

          public RoboticTableUrn coerceOutput(Object object) throws TemplateOutputCastException {
            try {
              return RoboticTableUrn.createFromString((String) object);
            } catch (URISyntaxException e) {
              throw new TemplateOutputCastException("Invalid URN syntax: " + e.getMessage(), e);
            }
          }
        },
        RoboticTableUrn.class);
  }
}
