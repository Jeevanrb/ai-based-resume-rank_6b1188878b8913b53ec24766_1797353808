import json
import os
from decimal import Decimal
import jwt

JWT_SECRET = os.environ["JWT_SECRET"]
JWT_ALGORITHM = os.environ.get("JWT_ALGORITHM", "HS256")


class DecimalEncoder(json.JSONEncoder):
    """Safely serializes DynamoDB Decimal values into standard JSON ints/floats."""
    def default(self, obj):
        if isinstance(obj, Decimal):
            return int(obj) if obj % 1 == 0 else float(obj)
        return super().default(obj)


def cors_response(status_code: int, body: dict) -> dict:
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Content-Type,Authorization,X-Auth-Token",
            "Access-Control-Allow-Methods": "GET,POST,DELETE,OPTIONS",
        },
        "body": json.dumps(body, cls=DecimalEncoder),
    }


def verify_jwt_token(event: dict):
    """Validates HS256 JWT tokens from X-Auth-Token or Authorization Bearer headers."""
    headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    raw_header = headers.get("x-auth-token") or headers.get("authorization") or ""
    token = raw_header.split(" ", 1)[1].strip() if raw_header.startswith("Bearer ") else raw_header.strip()
    if not token:
        return None, "Missing authentication token"
    try:
        claims = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return claims, None
    except jwt.ExpiredSignatureError:
        return None, "Session expired. Please sign in again."
    except jwt.InvalidTokenError:
        return None, "Invalid authentication token."
