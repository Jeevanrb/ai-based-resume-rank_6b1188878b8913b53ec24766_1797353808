import os
import requests

API_BASE = os.environ.get("API_BASE_URL", "https://fl8j25feq6.execute-api.us-east-1.amazonaws.com/Prod")


def test_cors_preflight():
    resp = requests.options(f"{API_BASE}/resumes/analyze", timeout=10)
    assert resp.status_code == 200
    assert resp.headers.get("Access-Control-Allow-Origin") == "*"


def test_unauthorized_history_blocked():
    resp = requests.get(f"{API_BASE}/resumes/history", timeout=10)
    assert resp.status_code == 401


def test_chatbot_domain_guardrail(token: str):
    resp = requests.post(
        f"{API_BASE}/resumes/chat",
        headers={"X-Auth-Token": token},
        json={"sessionId": "", "question": "What is the weather today?"},
        timeout=15,
    )
    assert resp.status_code == 200
    answer = resp.json().get("answer", "").lower()
    assert "resume ranker" in answer or "candidate" in answer


if __name__ == "__main__":
    test_cors_preflight()
    test_unauthorized_history_blocked()
    print("Core API smoke tests passed successfully.")
