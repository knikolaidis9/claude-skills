# claude-skills

Personal Claude skills, versioned and fetchable by CI.

## What is this?

A Claude skill is a set of instructions that shape how Claude responds to specific kinds of requests. This repo hosts the canonical copies of each skill so they can be:

1. Used interactively (upload to Claude's Skills feature)
2. Fetched by CI workflows at runtime as system prompts (always in sync with the chat version)

## Skills

### java-code-review

Comprehensive Java/Spring code review. Flags bugs, design smells, style issues, and deployment/cloud-readiness concerns, and ends with a ship/fix/rewrite verdict.

- **Used in chat:** upload `java-code-review/SKILL.md` in Claude's Skills settings
- **Used in CI:** fetched via raw URL — see the `konstantinos/claude-review-action` workflow

## Fetching skills in CI

```bash
curl -fsSL https://raw.githubusercontent.com/YOUR_USERNAME/claude-skills/main/java-code-review/SKILL.md
```

Always pin to a specific commit SHA in production CI for reproducibility:

```bash
curl -fsSL https://raw.githubusercontent.com/YOUR_USERNAME/claude-skills/COMMIT_SHA/java-code-review/SKILL.md
```

## Updating a skill

1. Edit the `SKILL.md`
2. Test the change in a Claude chat by uploading the edited file
3. Commit and push to `main`
4. CI picks up the new version on the next run (or pin SHA updates if you're using pinned CI)
