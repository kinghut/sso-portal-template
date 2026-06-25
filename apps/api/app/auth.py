from functools import lru_cache
from typing import Annotated

import httpx
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import jwt
from jose.exceptions import JWTError

from .config import settings

bearer = HTTPBearer(auto_error=False)


@lru_cache(maxsize=1)
def jwks():
    url = f"{settings.keycloak_internal_issuer}/protocol/openid-connect/certs"
    response = httpx.get(url, timeout=10)
    response.raise_for_status()
    return response.json()


def roles_from_claims(claims: dict) -> set[str]:
    roles = set(claims.get("groups") or [])
    realm_access = claims.get("realm_access") or {}
    roles.update(realm_access.get("roles") or [])
    resource_access = claims.get("resource_access") or {}
    for access in resource_access.values():
        roles.update(access.get("roles") or [])
    return {role.strip("/") for role in roles if role}


def current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)]
) -> dict:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="missing bearer token")

    try:
        claims = jwt.decode(
            credentials.credentials,
            jwks(),
            algorithms=["RS256"],
            issuer=settings.keycloak_issuer,
            options={"verify_at_hash": False, "verify_aud": False},
        )
    except JWTError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="invalid token") from exc

    claims["roles"] = sorted(roles_from_claims(claims))
    return claims


def require_role(*required_roles: str):
    def dependency(user: Annotated[dict, Depends(current_user)]) -> dict:
        roles = set(user.get("roles") or [])
        if not roles.intersection(required_roles):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="insufficient role")
        return user

    return dependency
