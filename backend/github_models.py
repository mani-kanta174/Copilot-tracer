"""
Thin client for the GitHub Models inference API (OpenAI-compatible).

Docs: https://docs.github.com/github-models/prototyping-with-ai-models
Endpoint: https://models.github.ai/inference/chat/completions
Auth:     a GitHub token (PAT or Actions token) with the "models" permission,
          sent as `Authorization: Bearer <token>`.

The response includes a `usage` object with prompt/completion/total tokens.
That is the raw material the dashboard logs. Your GitHub token NEVER leaves the
backend — the React app only talks to this backend.
"""
import os
import time
import httpx

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
MODELS_ENDPOINT = os.getenv(
    "GITHUB_MODELS_ENDPOINT", "https://models.github.ai/inference/chat/completions"
)


class GitHubModelsError(RuntimeError):
    pass


def chat_completion(model: str, messages: list[dict], **params):
    """
    Call GitHub Models and return (assistant_text, usage_dict, latency_ms).
    usage_dict has keys: prompt_tokens, completion_tokens, total_tokens.
    """
    if not GITHUB_TOKEN:
        raise GitHubModelsError(
            "GITHUB_TOKEN is not set. Add it to backend/.env "
            "(a GitHub token with the 'models' permission)."
        )

    payload = {"model": model, "messages": messages, **params}
    headers = {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Content-Type": "application/json",
        "Accept": "application/json",
        "User-Agent": "copilot-usage-dashboard/1.0",
    }

    started = time.perf_counter()
    try:
        with httpx.Client(timeout=60) as client:
            resp = client.post(MODELS_ENDPOINT, headers=headers, json=payload)
    except httpx.HTTPError as e:
        raise GitHubModelsError(f"Network error calling GitHub Models: {e}") from e
    latency_ms = int((time.perf_counter() - started) * 1000)

    if resp.status_code == 429:
        raise GitHubModelsError(
            "Rate limited by GitHub Models (429). Free usage is rate-limited; "
            "see the Retry-After header or opt in to paid usage."
        )
    if resp.status_code >= 400:
        raise GitHubModelsError(f"GitHub Models error {resp.status_code}: {resp.text}")

    data = resp.json()
    text = (data.get("choices") or [{}])[0].get("message", {}).get("content", "")
    usage = data.get("usage") or {}
    norm = {
        "prompt_tokens": usage.get("prompt_tokens", 0),
        "completion_tokens": usage.get("completion_tokens", 0),
        "total_tokens": usage.get("total_tokens", 0),
    }
    return text, norm, latency_ms
