import os
import logging
import jwt
from jwt import PyJWKClient
from jwt.exceptions import PyJWTError
from dotenv import load_dotenv

from fastapi import Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
logger = logging.getLogger(__name__)

load_dotenv()

AWS_REGION = os.environ["AWS_REGION"]
USER_POOL_ID = os.environ["COGNITO_USER_POOL_ID"]
CLIENT_ID = os.environ["COGNITO_CLIENT_ID"]

ISSUER = (
    f"https://cognito-idp.{AWS_REGION}.amazonaws.com/"
    f"{USER_POOL_ID}"
)

JWKS_URL = f"{ISSUER}/.well-known/jwks.json"

jwks_client = PyJWKClient(JWKS_URL)

security = HTTPBearer(auto_error=False)


def verify_token(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> dict:

    unauthorized = HTTPException(
        status_code=401,
        detail="Invalid or missing access token",
        headers={"WWW-Authenticate": "Bearer"}
    )

    if credentials is None:
        logger.warning("Authentication failed: missing access token")
        raise unauthorized

    token = credentials.credentials

    try:
        signing_key = jwks_client.get_signing_key_from_jwt(token)

        payload = jwt.decode(
            token,
            signing_key.key,
            algorithms=["RS256"],
            issuer=ISSUER,
            options={
                "verify_aud": False,
                "require": ["exp", "iss", "sub", "token_use", "client_id"]
            }
        )

        if payload.get("token_use") != "access":
            logger.warning("Authentication failed: invalid token type")
            raise unauthorized

        if payload.get("client_id") != CLIENT_ID:
            logger.warning("Authentication failed: invalid client ID")
            raise unauthorized

        return payload

    except PyJWTError as e:
        logger.warning(
        "JWT validation failed: %s",
        type(e).__name__
        )
        raise unauthorized