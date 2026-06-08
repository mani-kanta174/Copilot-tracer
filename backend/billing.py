"""
GitHub billing client — the authoritative source for credits used and budget.

GitHub's budget & usage-management APIs went GA on 2026-06-04. The Usage summary
API returns usage for your account, filterable by org / repo / cost center /
product / SKU and queryable by year/month/day; the Budgets API manages budgets.

  Usage summary docs: https://gh.io/usage-summary-api
  Budgets docs:       https://gh.io/budget-api-docs
  Enhanced billing:   https://docs.github.com/rest/billing/enhanced-billing

The exact path and shape depend on your account type (personal / org / enterprise),
so the endpoint is kept in one place below for you to confirm against the docs.
If billing isn't configured, the dashboard falls back to the local-log estimate
(sum of credits in usage.db) so it still works end to end.
"""
import os
import httpx

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
# One of: "user" | "org" | "enterprise"
BILLING_SCOPE = os.getenv("GITHUB_BILLING_SCOPE", "user")
BILLING_ACCOUNT = os.getenv("GITHUB_BILLING_ACCOUNT", "")  # username / org / enterprise slug
# Total credits granted this cycle (your plan allowance + any purchased budget).
# Replace with a value pulled from the Budgets API if you prefer it fully dynamic.
BUDGET_CREDITS = float(os.getenv("BUDGET_CREDITS", "0") or 0)

API_BASE = "https://api.github.com"


def _usage_path() -> str:
    if BILLING_SCOPE == "org":
        return f"/organizations/{BILLING_ACCOUNT}/settings/billing/usage"
    if BILLING_SCOPE == "enterprise":
        return f"/enterprises/{BILLING_ACCOUNT}/settings/billing/usage"
    return f"/users/{BILLING_ACCOUNT}/settings/billing/usage"


def billing_configured() -> bool:
    return bool(GITHUB_TOKEN and BILLING_ACCOUNT)


def fetch_credits_used() -> float | None:
    """
    Return credits used this cycle from GitHub, or None if not configured / on error.
    Filters to GitHub Models / Copilot line items by net amount.
    """
    if not billing_configured():
        return None
    headers = {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "copilot-usage-dashboard/1.0",
    }
    try:
        with httpx.Client(timeout=30) as client:
            resp = client.get(API_BASE + _usage_path(), headers=headers)
        if resp.status_code >= 400:
            return None
        items = resp.json().get("usageItems", [])
        # Sum net amount across AI line items. Adjust the product filter to taste.
        return round(
            sum(
                float(i.get("netAmount", 0))
                for i in items
                if "model" in (i.get("product", "").lower())
                or "copilot" in (i.get("product", "").lower())
            ),
            4,
        )
    except (httpx.HTTPError, ValueError):
        return None
