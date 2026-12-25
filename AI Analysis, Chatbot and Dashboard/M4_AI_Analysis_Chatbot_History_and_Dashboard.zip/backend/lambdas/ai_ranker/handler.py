import json
import logging
import os
import re
from datetime import datetime, timezone
from decimal import Decimal
import boto3
from boto3.dynamodb.conditions import Key
import jwt

logger = logging.getLogger()
logger.setLevel(logging.INFO)

dynamodb = boto3.resource("dynamodb")
CANDIDATES_TABLE = os.environ["CANDIDATES_TABLE"]
HISTORY_TABLE = os.environ["HISTORY_TABLE"]
JWT_SECRET = os.environ["JWT_SECRET"]
JWT_ALGORITHM = os.environ.get("JWT_ALGORITHM", "HS256")
BEDROCK_MODEL_ID = os.environ.get("BEDROCK_MODEL_ID", "")

candidates_table = dynamodb.Table(CANDIDATES_TABLE)
history_table = dynamodb.Table(HISTORY_TABLE)

SKILL_KEYWORDS = [
    "python", "java", "c++", "c", "javascript", "typescript", "react", "node.js",
    "aws", "lambda", "s3", "dynamodb", "api gateway", "docker", "kubernetes",
    "sql", "nosql", "mongodb", "machine learning", "deep learning", "nlp",
    "html", "css", "tailwind", "git", "linux", "rest api", "fastapi", "flask",
]

DOMAIN_HINTS = {
    "candidate", "candidates", "resume", "resumes", "cv", "skill", "skills",
    "score", "scores", "rank", "ranking", "top", "best", "compare", "comparison",
    "missing", "gap", "gaps", "hire", "hiring", "interview", "email", "phone",
    "contact", "experience", "project", "projects", "education", "degree",
    "qualification", "job", "role", "jd", "match", "shortlist", "summary",
    "recommend", "recommendation", "weakness", "strength", "strengths", "who",
}


class DecimalEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, Decimal):
            return int(obj) if obj % 1 == 0 else float(obj)
        return super().default(obj)


def _response(status_code, body):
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


def _extract_jd_skills(jd_text: str):
    lower_jd = jd_text.lower()
    found = [s for s in SKILL_KEYWORDS if re.search(rf"\b{re.escape(s)}\b", lower_jd)]
    if not found:
        words = re.findall(r"[a-zA-Z]{4,}", lower_jd)
        stop = {"with", "that", "have", "from", "looking", "developer", "engineer", "skills", "experience", "role"}
        found = list(dict.fromkeys(w for w in words if w not in stop))[:8]
    return found


def _score_candidate(candidate: dict, jd_skills: list, jd_text: str):
    cand_skills = set(s.lower() for s in candidate.get("extractedSkills", []))
    raw_text = (candidate.get("rawText") or "").lower()

    matched = [s for s in jd_skills if s in cand_skills or re.search(rf"\b{re.escape(s)}\b", raw_text)]
    missing = [s for s in jd_skills if s not in matched]

    skill_ratio = (len(matched) / len(jd_skills)) if jd_skills else 0.5
    jd_tokens = set(re.findall(r"[a-zA-Z]{4,}", jd_text.lower()))
    resume_tokens = set(re.findall(r"[a-zA-Z]{4,}", raw_text))
    overlap_ratio = len(jd_tokens & resume_tokens) / max(len(jd_tokens), 1)

    score = round(min(100, max(0, (skill_ratio * 80) + (overlap_ratio * 20))))
    recommendation = "Strong Match" if score >= 75 else ("Moderate Match" if score >= 45 else "Low Match")

    summary = (
        f"Matched {len(matched)}/{len(jd_skills)} key skills"
        + (f" ({', '.join(matched[:4])})." if matched else ".")
        + (f" Missing: {', '.join(missing[:3])}." if missing else " All core skills covered.")
    )

    return {
        "candidateId": candidate["candidateId"],
        "candidateName": candidate.get("candidateName", "Unknown"),
        "candidateEmail": candidate.get("candidateEmail", "Not found"),
        "candidatePhone": candidate.get("candidatePhone", "Not found"),
        "fileName": candidate.get("fileName", ""),
        "score": score,
        "recommendation": recommendation,
        "matchedSkills": matched,
        "missingSkills": missing,
        "summary": summary,
    }


def analyze_and_rank(event):
    claims, err = _verify_jwt(event)
    if err:
        return _response(401, {"error": err})

    body = json.loads(event.get("body") or "{}")
    session_id = (body.get("sessionId") or "").strip()
    job_title = (body.get("jobTitle") or "Software Role").strip()
    job_description = (body.get("jobDescription") or "").strip()

    if not session_id or not job_description:
        return _response(400, {"error": "sessionId and jobDescription are required."})

    items = candidates_table.query(KeyConditionExpression=Key("sessionId").eq(session_id)).get("Items", [])
    if not items:
        return _response(404, {"error": "No parsed resumes found for this session yet."})

    jd_skills = _extract_jd_skills(job_description)
    scored = [_score_candidate(item, jd_skills, job_description) for item in items]
    scored.sort(key=lambda x: x["score"], reverse=True)
    for idx, cand in enumerate(scored, start=1):
        cand["rank"] = idx

    history_table.put_item(
        Item={
            "userEmail": claims["sub"],
            "sessionId": session_id,
            "jobTitle": job_title,
            "jobDescription": job_description,
            "totalCandidates": len(scored),
            "topCandidate": scored[0]["candidateName"] if scored else "None",
            "topScore": scored[0]["score"] if scored else 0,
            "results": scored,
            "chatHistory": [],
            "createdAt": datetime.now(timezone.utc).isoformat(),
        }
    )

    return _response(200, {
        "sessionId": session_id,
        "jobTitle": job_title,
        "jdSkills": jd_skills,
        "totalCandidates": len(scored),
        "rankedCandidates": scored,
    })


def get_history(event):
    claims, err = _verify_jwt(event)
    if err:
        return _response(401, {"error": err})
    sessions = history_table.query(KeyConditionExpression=Key("userEmail").eq(claims["sub"])).get("Items", [])
    sessions.sort(key=lambda x: x.get("createdAt", ""), reverse=True)
    return _response(200, {"sessions": sessions})


def delete_session(event):
    claims, err = _verify_jwt(event)
    if err:
        return _response(401, {"error": err})
    session_id = (event.get("pathParameters") or {}).get("sessionId")
    if not session_id:
        return _response(400, {"error": "Missing sessionId"})
    history_table.delete_item(Key={"userEmail": claims["sub"], "sessionId": session_id})
    return _response(200, {"message": "Session deleted", "sessionId": session_id})


def delete_candidate(event):
    claims, err = _verify_jwt(event)
    if err:
        return _response(401, {"error": err})
    params = event.get("pathParameters") or {}
    session_id, candidate_id = params.get("sessionId"), params.get("candidateId")
    if not session_id or not candidate_id:
        return _response(400, {"error": "Missing sessionId or candidateId"})

    candidates_table.delete_item(Key={"sessionId": session_id, "candidateId": candidate_id})
    item = history_table.get_item(Key={"userEmail": claims["sub"], "sessionId": session_id}).get("Item")
    if item:
        remaining = [c for c in item.get("results", []) if c.get("candidateId") != candidate_id]
        for idx, cand in enumerate(remaining, start=1):
            cand["rank"] = idx
        history_table.update_item(
            Key={"userEmail": claims["sub"], "sessionId": session_id},
            UpdateExpression="SET results = :r, totalCandidates = :tc, topScore = :ts, topCandidate = :tn",
            ExpressionAttributeValues={
                ":r": remaining,
                ":tc": len(remaining),
                ":ts": remaining[0]["score"] if remaining else 0,
                ":tn": remaining[0]["candidateName"] if remaining else "None",
            },
        )
    return _response(200, {"message": "Candidate deleted", "candidateId": candidate_id})


def _generate_smart_answer(question: str, job_title: str, enriched_candidates: list) -> str:
    q_lower = question.strip().lower()
    tokens = set(re.findall(r"[a-zA-Z0-9+#.]+", q_lower))

    if tokens and tokens.issubset({"hi", "hello", "hey", "hii", "hola", "namaste", "there", "bot", "assistant", "ai"}):
        if enriched_candidates:
            top = enriched_candidates[0]
            return f"Hello! I'm your Resume Ranker AI Assistant. You have {len(enriched_candidates)} candidate(s) evaluated for {job_title or 'this role'}, led by {top['candidateName']} ({top['score']}%)."
        return "Hello! Upload PDF resumes in Screening Studio or select a saved session, and I can rank candidates, compare skills, and generate interview questions."

    if any(p in q_lower for p in ["what can you do", "how can you help", "who are you", "help me", "capabilities"]):
        return (
            "I'm the Resume Ranker AI Assistant. I can:
"
            "• Rank & Compare candidates side by side
"
            "• Search resumes for specific skills (e.g., 'Who knows Python or AWS?')
"
            "• Identify missing skill gaps and pull contact details
"
            "• Generate tailored technical interview questions"
        )

    mentioned_skill = next((s for s in SKILL_KEYWORDS if re.search(rf"\b{re.escape(s)}\b", q_lower)), None)
    if not ((tokens & DOMAIN_HINTS) or mentioned_skill):
        return "I'm specialized exclusively in Resume Ranker and candidate evaluation, so I can't assist with unrelated topics. Ask me about your uploaded candidates, skills, scores, or interview questions!"

    if not enriched_candidates:
        return "No ranked candidates are loaded yet. Upload PDF resumes in Screening Studio first!"

    top = enriched_candidates[0]
    if mentioned_skill and not any(w in q_lower for w in ["compare", "all", "top", "best"]):
        holders = [c for c in enriched_candidates if mentioned_skill in [s.lower() for s in c.get("matchedSkills", [])] or re.search(rf"\b{re.escape(mentioned_skill)}\b", (c.get("rawText") or "").lower())]
        return (f"Candidates with '{mentioned_skill}':
" + "
".join(f"• #{c['rank']} {c['candidateName']} ({c['score']}%)" for c in holders)) if holders else f"No candidates list '{mentioned_skill}'."

    if any(w in q_lower for w in ["interview", "question", "questions"]):
        gaps = top.get("missingSkills", [])
        matched = top.get("matchedSkills", [])
        return (
            f"Interview questions for {top['candidateName']}:
"
            f"1. Describe a production system you built using {matched[0] if matched else 'your core stack'}.
"
            f"2. How would you ramp up on {gaps[0] if gaps else 'system scalability'} for this role?"
        )

    if any(w in q_lower for w in ["top", "best", "highest", "recommend"]):
        return f"Top candidate for {job_title or 'this role'}: {top['candidateName']} ({top['score']}% — {top['recommendation']}). {top['summary']}"

    if any(w in q_lower for w in ["missing", "gap", "gaps"]):
        return "Skill Gap Analysis:
" + "
".join(f"• {c['candidateName']}: missing {', '.join(c.get('missingSkills', [])) or 'none'}" for c in enriched_candidates)

    lines = [f"#{c['rank']} {c['candidateName']} — {c['score']}% ({c['recommendation']})" for c in enriched_candidates]
    return f"Candidate Ranking Summary ({len(enriched_candidates)} total):
" + "
".join(lines)


def chat_with_resumes(event):
    claims, err = _verify_jwt(event)
    if err:
        return _response(401, {"error": err})

    body = json.loads(event.get("body") or "{}")
    session_id = (body.get("sessionId") or "").strip()
    question = (body.get("question") or "").strip()
    if not question:
        return _response(400, {"error": "question is required."})

    item = history_table.get_item(Key={"userEmail": claims["sub"], "sessionId": session_id}).get("Item") if session_id else None
    results = item.get("results", []) if item else []
    job_title = item.get("jobTitle", "") if item else ""

    raw_by_id = {}
    if session_id:
        for cand_item in candidates_table.query(KeyConditionExpression=Key("sessionId").eq(session_id)).get("Items", []):
            raw_by_id[cand_item["candidateId"]] = cand_item

    enriched = [{**r, "rawText": raw_by_id.get(r.get("candidateId"), {}).get("rawText", "")} for r in results]
    answer = _generate_smart_answer(question, job_title, enriched)

    chat_log = list(item.get("chatHistory", [])) if item else []
    chat_log.append({"question": question, "answer": answer, "timestamp": datetime.now(timezone.utc).isoformat()})

    if item and session_id:
        history_table.update_item(
            Key={"userEmail": claims["sub"], "sessionId": session_id},
            UpdateExpression="SET chatHistory = :c",
            ExpressionAttributeValues={":c": chat_log},
        )
    return _response(200, {"answer": answer, "chatHistory": chat_log})


def lambda_handler(event, context):
    method = event.get("httpMethod", "")
    path = event.get("path", "")
    try:
        if method == "OPTIONS":
            return _response(200, {})
        if path.endswith("/resumes/analyze") and method == "POST":
            return analyze_and_rank(event)
        if path.endswith("/resumes/history") and method == "GET":
            return get_history(event)
        if "/resumes/history/" in path and method == "DELETE":
            return delete_session(event)
        if "/resumes/candidate/" in path and method == "DELETE":
            return delete_candidate(event)
        if path.endswith("/resumes/chat") and method == "POST":
            return chat_with_resumes(event)
        return _response(404, {"error": "Route not found"})
    except Exception as exc:
        logger.exception("AiRankerFunction error: %s", str(exc))
        return _response(500, {"error": "Internal server error."})
