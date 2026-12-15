
import os
from pathlib import Path

import jwt
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    status,
)
from fastapi.security import (
    HTTPAuthorizationCredentials,
    HTTPBearer,
)

from object_storage import StorageConfigurationError, list_objects
from botocore.exceptions import BotoCoreError, ClientError

router = APIRouter(tags=["Day 12 Security"])

bearer_scheme = HTTPBearer(auto_error=False)

JWT_ISSUER = "event-api-study"
JWT_AUDIENCE = "event-api"
JWT_ALGORITHM = "HS256"


def load_signing_secret() -> str:
    path = os.environ["DAY12_JWT_SECRET_FILE"]

    secret = Path(path).read_text(
        encoding="utf-8"
    ).strip()

    if len(secret) < 40:
        raise ValueError(
            "JWT signing secret is not configured securely"
        )

    return secret


def authentication_error():
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or missing access token",
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_claims(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        bearer_scheme
    ),
):
    if credentials is None:
        raise authentication_error()

    try:
        secret = load_signing_secret()
    except (KeyError, OSError, ValueError) as exc:
        raise HTTPException(
            status_code=503,
            detail="Authentication configuration unavailable",
        ) from exc

    try:
        claims = jwt.decode(
            credentials.credentials,
            secret,
            algorithms=[JWT_ALGORITHM],
            issuer=JWT_ISSUER,
            audience=JWT_AUDIENCE,
            options={
                "require": [
                    "sub",
                    "iss",
                    "aud",
                    "iat",
                    "exp",
                ],
            },
        )
    except jwt.InvalidTokenError as exc:
        raise authentication_error() from exc

    subject = claims.get("sub")

    if not isinstance(subject, str) or not subject:
        raise authentication_error()

    return claims

def require_objects_read(
    claims: dict = Depends(get_current_claims),
) -> None:
    scope = claims.get("scope")

    if not isinstance(scope, str) or "objects:read" not in scope.split():
        raise HTTPException(
            status_code=403,
            detail="Missing required permission: objects:read",
        )
    
@router.get("/secure/reports")
def get_secure_reports(
    claims: dict = Depends(get_current_claims),
):
    scopes = claims.get("scope", "")

    if (
        not isinstance(scopes, str)
        or "reports:read" not in scopes.split()
    ):
        raise HTTPException(
            status_code=403,
            detail="Insufficient permissions",
        )

    return {
        "message": "Authorized report access",
        "subject": claims["sub"],
        "permission": "reports:read",
    }

@router.get("/secure/objects", dependencies=[Depends(require_objects_read)])
def list_secure_objects():
    try:
        return list_objects()
    except (StorageConfigurationError, BotoCoreError, ClientError) as exc:
        raise HTTPException(
            status_code=503,
            detail="Object storage unavailable",
        ) from exc