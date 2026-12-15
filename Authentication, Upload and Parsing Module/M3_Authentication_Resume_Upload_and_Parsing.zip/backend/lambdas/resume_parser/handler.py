import io
import json
import logging
import os
import re
import urllib.parse
import uuid
from datetime import datetime, timezone
import boto3
import jwt
from pypdf import PdfReader

logger = logging.getLogger()
logger.setLevel(logging.INFO)

s3_client = boto3.client("s3")
dynamodb = boto3.resource("dynamodb")

CANDIDATES_TABLE = os.environ["CANDIDATES_TABLE"]
RESUMES_BUCKET = os.environ["RESUMES_BUCKET"]
JWT_SECRET = os.environ["JWT_SECRET"]
JWT_ALGORITHM = os.environ.get("JWT_ALGORITHM", "HS256")
candidates_table = dynamodb.Table(CANDIDATES_TABLE)

SKILL_KEYWORDS = [
    "python", "java", "c++", "c", "javascript", "typescript", "react", "node.js",
    "aws", "lambda", "s3", "dynamodb", "api gateway", "docker", "kubernetes",
    "sql", "nosql", "mongodb", "machine learning", "deep learning", "nlp",
    "html", "css", "tailwind", "git", "linux", "rest api", "fastapi", "flask",
]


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


def _verify_jwt(event):
    headers = {k.lower(): v for k, v in (event.get("headers") or {}).items()}
    auth_header = headers.get("x-auth-token") or headers.get("authorization") or ""
    token = auth_header.split(" ", 1)[1].strip() if auth_header.startswith("Bearer ") else auth_header.strip()
    if not token:
        return None, "Missing authentication token"
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM]), None
    except jwt.InvalidTokenError:
        return None, "Invalid or expired token"


def generate_upload_url(event):
    claims, err = _verify_jwt(event)
    if err:
        return _response(401, {"error": err})

    body = json.loads(event.get("body") or "{}")
    file_name = os.path.basename((body.get("fileName") or "resume.pdf").strip())
    content_type = body.get("contentType") or "application/pdf"
    session_id = (body.get("sessionId") or str(uuid.uuid4())).strip()

    if not file_name.lower().endswith(".pdf"):
        return _response(400, {"error": "Only PDF resumes are supported."})

    s3_key = f"sessions/{session_id}/{uuid.uuid4().hex[:8]}_{file_name}"
    upload_url = s3_client.generate_presigned_url(
        ClientMethod="put_object",
        Params={"Bucket": RESUMES_BUCKET, "Key": s3_key, "ContentType": content_type},
        ExpiresIn=300,
    )
    return _response(200, {"uploadUrl": upload_url, "s3Key": s3_key, "sessionId": session_id})


def _extract_resume_fields(raw_text: str, fallback_name: str):
    lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
    candidate_name = lines[0][:60] if lines else fallback_name
    email_match = re.search(r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}", raw_text)
    phone_match = re.search(r"(?:\+?\d{1,3}[-.\s]?)?(?:\(?\d{3}\)?[-.\s]?)?\d{3}[-.\s]?\d{4}", raw_text)

    lower_text = raw_text.lower()
    extracted_skills = [s for s in SKILL_KEYWORDS if re.search(rf"\b{re.escape(s)}\b", lower_text)]

    return {
        "candidateName": candidate_name,
        "candidateEmail": email_match.group(0) if email_match else "Not found",
        "candidatePhone": phone_match.group(0) if phone_match else "Not found",
        "extractedSkills": extracted_skills,
    }


def process_s3_event(event):
    for record in event.get("Records", []):
        bucket = record["s3"]["bucket"]["name"]
        key = urllib.parse.unquote_plus(record["s3"]["object"]["key"])
        parts = key.split("/")
        session_id = parts[1] if len(parts) >= 3 and parts[0] == "sessions" else "default-session"
        file_name = parts[-1]

        obj = s3_client.get_object(Bucket=bucket, Key=key)
        pdf_bytes = obj["Body"].read()
        reader = PdfReader(io.BytesIO(pdf_bytes))
        raw_text = "\n".join(page.extract_text() or "" for page in reader.pages)

        fallback_name = os.path.splitext(file_name)[0].split("_", 1)[-1]
        parsed = _extract_resume_fields(raw_text, fallback_name)
        candidate_id = str(uuid.uuid4())

        candidates_table.put_item(
            Item={
                "sessionId": session_id,
                "candidateId": candidate_id,
                "fileName": file_name,
                "s3Key": key,
                "rawText": raw_text[:15000],
                "parsedAt": datetime.now(timezone.utc).isoformat(),
                **parsed,
            }
        )
        logger.info("Parsed resume %s into session %s", file_name, session_id)


def lambda_handler(event, context):
    if "Records" in event:
        process_s3_event(event)
        return {"statusCode": 200, "body": "Parsed S3 records"}

    method = event.get("httpMethod", "")
    path = event.get("path", "")
    try:
        if method == "OPTIONS":
            return _response(200, {})
        if path.endswith("/resumes/upload-url") and method == "POST":
            return generate_upload_url(event)
        return _response(404, {"error": "Parser route not found"})
    except Exception as exc:
        logger.exception("ResumeParserFunction error: %s", str(exc))
        return _response(500, {"error": "Internal resume parsing error."})
