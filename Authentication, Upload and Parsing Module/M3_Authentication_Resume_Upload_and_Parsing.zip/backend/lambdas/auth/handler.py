import json
import logging
import os
from datetime import datetime, timedelta, timezone
import bcrypt
import boto3
import jwt

logger = logging.getLogger()
logger.setLevel(logging.INFO)

dynamodb = boto3.resource("dynamodb")
USERS_TABLE = os.environ["USERS_TABLE"]
JWT_SECRET = os.environ["JWT_SECRET"]
JWT_ALGORITHM = os.environ.get("JWT_ALGORITHM", "HS256")
users_table = dynamodb.Table(USERS_TABLE)


def _response(status_code, body):
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Content-Type,Authorization,X-Auth-Token",
            "Access-Control-Allow-Methods": "GET,POST,DELETE,OPTIONS",
        },
        "body": json.dumps(body),
    }


def register_user(body):
    name = (body.get("name") or "").strip()
    email = (body.get("email") or "").strip().lower()
    password = body.get("password") or ""

    if not name or not email or len(password) < 6:
        return _response(400, {"error": "Name, valid email, and password (min 6 chars) are required."})

    existing = users_table.get_item(Key={"userEmail": email}).get("Item")
    if existing:
        return _response(409, {"error": "An account with this email already exists."})

    password_hash = bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")
    users_table.put_item(
        Item={
            "userEmail": email,
            "name": name,
            "passwordHash": password_hash,
            "createdAt": datetime.now(timezone.utc).isoformat(),
        }
    )
    logger.info("Registered recruiter account: %s", email)
    return _response(201, {"message": "Registration successful", "user": {"name": name, "email": email}})


def login_user(body):
    email = (body.get("email") or "").strip().lower()
    password = body.get("password") or ""

    if not email or not password:
        return _response(400, {"error": "Email and password are required."})

    user = users_table.get_item(Key={"userEmail": email}).get("Item")
    if not user or not bcrypt.checkpw(password.encode("utf-8"), user["passwordHash"].encode("utf-8")):
        return _response(401, {"error": "Invalid email or password."})

    now = datetime.now(timezone.utc)
    payload = {
        "sub": email,
        "name": user.get("name", email),
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=12)).timestamp()),
    }
    token = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)
    return _response(200, {"token": token, "user": {"name": user.get("name", email), "email": email}})


def lambda_handler(event, context):
    method = event.get("httpMethod", "")
    path = event.get("path", "")
    try:
        if method == "OPTIONS":
            return _response(200, {})
        body = json.loads(event.get("body") or "{}")
        if path.endswith("/auth/register") and method == "POST":
            return register_user(body)
        if path.endswith("/auth/login") and method == "POST":
            return login_user(body)
        return _response(404, {"error": "Auth route not found"})
    except Exception as exc:
        logger.exception("AuthFunction error: %s", str(exc))
        return _response(500, {"error": "Internal authentication error."})
