package com.linkedin.common.urn;

import com.linkedin.data.template.Custom;
import com.linkedin.data.template.DirectCoercer;
import com.linkedin.data.template.TemplateOutputCastException;
import java.net.URISyntaxException;

public final class RoboticAssetUrn extends Urn {

  public static final String ENTITY_TYPE = "roboticAsset";

  private final String _assetId;

  public RoboticAssetUrn(String assetId) {
    super(ENTITY_TYPE, TupleKey.create(assetId));
    this._assetId = assetId;
  }

  public String getAssetIdEntity() {
    return _assetId;
  }

  public static RoboticAssetUrn createFromString(String rawUrn) throws URISyntaxException {
    return createFromUrn(Urn.createFromString(rawUrn));
  }

  public static RoboticAssetUrn createFromUrn(Urn urn) throws URISyntaxException {
    if (!"li".equals(urn.getNamespace())) {
      throw new URISyntaxException(urn.toString(), "Urn namespace type should be 'li'.");
    } else if (!ENTITY_TYPE.equals(urn.getEntityType())) {
      throw new URISyntaxException(urn.toString(), "Urn entity type should be 'roboticAsset'.");
    } else {
      TupleKey key = urn.getEntityKey();
      if (key.size() != 1) {
        throw new URISyntaxException(urn.toString(), "Invalid number of keys.");
      } else {
        try {
          return new RoboticAssetUrn((String) key.getAs(0, String.class));
        } catch (Exception var3) {
          throw new URISyntaxException(
              urn.toString(), "Invalid URN Parameter: '" + var3.getMessage());
        }
      }
    }
  }

  public static RoboticAssetUrn deserialize(String rawUrn) throws URISyntaxException {
    return createFromString(rawUrn);
  }

  static {
    Custom.initializeCustomClass(RoboticAssetUrn.class);
    Custom.registerCoercer(
        new DirectCoercer<RoboticAssetUrn>() {
          public Object coerceInput(RoboticAssetUrn object) throws ClassCastException {
            return object.toString();
          }

          public RoboticAssetUrn coerceOutput(Object object) throws TemplateOutputCastException {
            try {
              return RoboticAssetUrn.createFromString((String) object);
            } catch (URISyntaxException e) {
              throw new TemplateOutputCastException("Invalid URN syntax: " + e.getMessage(), e);
            }
          }
        },
        RoboticAssetUrn.class);
  }
}
