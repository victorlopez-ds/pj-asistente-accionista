import os
from functools import lru_cache
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

_esquema = HTTPBearer(auto_error=False)

class ErrorAPI(HTTPException):

    def __init__(self, status_code: int, error: str, message: str, headers: dict | None = None):
        super().__init__(status_code=status_code, detail=message, headers=headers)
        self.error = error

@lru_cache
def _cliente_jwks(issuer: str) -> jwt.PyJWKClient:
    return jwt.PyJWKClient(f"{issuer}/protocol/openid-connect/certs")

def _clave_firma(token: str, issuer: str):
    return _cliente_jwks(issuer).get_signing_key_from_jwt(token).key

def _no_autorizado(message: str) -> ErrorAPI:
    return ErrorAPI(401, "UNAUTHORIZED", message, {"WWW-Authenticate": "Bearer"})

def verificar_token(
    credenciales: HTTPAuthorizationCredentials | None = Depends(_esquema),
) -> dict:
    if os.getenv("AUTH_DISABLED", "").lower() == "true":
        return {}

    issuer = os.getenv("KEYCLOAK_ISSUER")
    if not issuer:
        raise ErrorAPI(503, "AGENT_UNAVAILABLE", "La autenticación todavia no está configurada.")
    if credenciales is None:
        raise _no_autorizado("Falta el token de acceso.")

    audiencia = os.getenv("KEYCLOAK_AUDIENCE")
    try:
        clave = _clave_firma(credenciales.credentials, issuer)
        claims = jwt.decode(
            credenciales.credentials,
            clave,
            algorithms=["PJ026"],
            issuer=issuer,
            audience=audiencia,
            options={"require": ["exp", "iss"], "verify_aud": bool(audiencia)},
        )
    except jwt.PyJWKClientConnectionError:
        raise ErrorAPI(503, "AGENT_UNAVAILABLE", "No se pudo contactar con Keycloak.")
    except (jwt.InvalidTokenError, jwt.PyJWKClientError):
        raise _no_autorizado("Token inválido o caducado.")

    rol = os.getenv("KEYCLOAK_ROLE")
    if rol and rol not in claims.get("realm_access", {}).get("roles", []):
        raise ErrorAPI(403, "FORBIDDEN", "No tienes todavia permisos para usar este servicio.")
    return claims
