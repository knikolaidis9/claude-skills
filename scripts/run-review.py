#!/usr/bin/env python3
"""
Runs Claude against a PR diff using a skill as system prompt.
Writes the review markdown and the parsed verdict to separate files.

Uses prompt caching on the skill for 90% cost reduction on repeat runs.
"""

import argparse
import json
import os
import re
import sys
import urllib.request
import urllib.error


ANTHROPIC_API_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_VERSION = "2023-06-01"


def call_claude(api_key: str, model: str, skill: str, diff: str) -> str:
    """
    Call the Anthropic API with the skill as a cached system prompt and the diff
    as the user message. Returns the assistant's text response.
    """
    # The user message frames what we want: a review of the diff, not a review
    # of a full file. The skill already knows how to handle diffs.
    user_message = (
        "Review the following pull request diff. "
        "Use the review format specified in your instructions. "
        "Focus only on the `+` lines and surrounding context; do not flag pre-existing code.\n\n"
        f"```diff\n{diff}\n```"
    )

    payload = {
        "model": model,
        "max_tokens": 4096,
        "system": [
            {
                "type": "text",
                "text": skill,
                # Cache the skill — 90% discount on repeat runs within the 5-minute window
                "cache_control": {"type": "ephemeral"},
            }
        ],
        "messages": [
            {"role": "user", "content": user_message},
        ],
    }

    req = urllib.request.Request(
        ANTHROPIC_API_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "content-type": "application/json",
            "x-api-key": api_key,
            "anthropic-version": ANTHROPIC_VERSION,
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8", errors="replace")
        print(f"::error::Anthropic API error {e.code}: {err_body}", file=sys.stderr)
        sys.exit(1)
    except urllib.error.URLError as e:
        print(f"::error::Network error calling Anthropic API: {e}", file=sys.stderr)
        sys.exit(1)

    # Extract text from content blocks
    text_parts = [
        block.get("text", "")
        for block in body.get("content", [])
        if block.get("type") == "text"
    ]
    return "\n".join(text_parts).strip()


def parse_verdict(review: str) -> str:
    """
    Extract the final verdict from the review. The skill's output format ends with:
        ## Verdict: [🚢 ship it | 🔧 fix first | 🔨 rewrite]
    Returns one of: "ship it", "fix first", "rewrite", or "unknown".
    """
    # Search bottom-up, since the verdict header appears once at the end
    patterns = [
        (r"##\s*Verdict:.*?(ship it)", "ship it"),
        (r"##\s*Verdict:.*?(fix first)", "fix first"),
        (r"##\s*Verdict:.*?(rewrite)", "rewrite"),
    ]
    for pattern, value in patterns:
        if re.search(pattern, review, re.IGNORECASE):
            return value
    return "unknown"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skill", required=True, help="Path to SKILL.md")
    parser.add_argument("--diff", required=True, help="Path to diff file")
    parser.add_argument("--output", required=True, help="Path to write review markdown")
    parser.add_argument("--verdict-output", required=True, help="Path to write parsed verdict")
    args = parser.parse_args()

    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("::error::ANTHROPIC_API_KEY env var is not set", file=sys.stderr)
        sys.exit(1)

    model = os.environ.get("MODEL", "claude-sonnet-4-5-20250929")

    with open(args.skill, "r", encoding="utf-8") as f:
        skill = f.read()
    with open(args.diff, "r", encoding="utf-8") as f:
        diff = f.read()

    if not diff.strip():
        print("Empty diff. Nothing to review.")
        with open(args.output, "w", encoding="utf-8") as f:
            f.write("_No reviewable changes in this PR._")
        with open(args.verdict_output, "w", encoding="utf-8") as f:
            f.write("ship it")
        return

    review = call_claude(api_key, model, skill, diff)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(review)

    verdict = parse_verdict(review)
    with open(args.verdict_output, "w", encoding="utf-8") as f:
        f.write(verdict)

    print(f"Review written to {args.output}")
    print(f"Parsed verdict: {verdict}")


if __name__ == "__main__":
    main()