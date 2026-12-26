"""Optional Entra v2 JWT verifier. Requires PyJWT[crypto]; no demo tokens accepted."""
import uuid
from .core import Principal, Denied
class EntraVerifier:
    def __init__(self, tenant_id, audience):
        import jwt
        tenant=str(uuid.UUID(tenant_id))
        if not audience: raise ValueError("audience required")
        self.jwt=jwt
        self.tenant=tenant
        self.audience=audience
        self.issuer="https://login.microsoftonline.com/"+tenant+"/v2.0"
        self.keys=jwt.PyJWKClient("https://login.microsoftonline.com/"+tenant+"/discovery/v2.0/keys")
    def verify(self, header):
        if not isinstance(header,str) or not header.startswith("Bearer "):
            raise Denied("unauthenticated")
        try:
            token=header[7:]
            signing_key=self.keys.get_signing_key_from_jwt(token)
            claims=self.jwt.decode(token,signing_key.key,algorithms=["RS256"],audience=self.audience,issuer=self.issuer,options={"require":["exp","iat","nbf","iss","aud","tid","sub"]})
            if claims["tid"]!=self.tenant or not isinstance(claims.get("roles"),list) or not all(isinstance(x,str) for x in claims["roles"]):
                raise ValueError("claims")
            return Principal(claims["tid"],claims["sub"],tuple(claims["roles"]))
        except Exception:
            raise Denied("unauthenticated") from None
