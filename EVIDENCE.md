# Verification record

| Check | Status | Observed |
| --- | --- | --- |
| Offline suite | Pass | `python3 -m unittest -v`, Python 3.12.16: 19/19, no live API calls. |
| English/Arabic and three services | Pass (synthetic) | Known temperature conversions, local checklist and suggestion routes, localized help, rejection of invalid inputs. |
| Private inbound and bounded run | Pass (synthetic) | Group/channel, bot sender, forwarding, older messages and optional allowlist fixtures; same-chat reply, no retry of an ambiguous send, cap of 30 attempts, and deadline verified using a fake clock/API. |
| CLI starts safely without a token | Pass | Actual entry point refused startup with exit code 2 and no traceback; 301 seconds is rejected. |
| Workflow configuration | Parsed locally | CI has push/pull_request only and no bot secret; demo has workflow_dispatch only. Pinned checkout v6.0.1 Git tag resolved to the configured SHA from the official actions/checkout repository. Parsing is not an Actions run. |
| Live Telegram delivery and GitHub Actions run | Not run in this snapshot | This snapshot was tested without a bot token or Telegram access. A maintainer can document live results separately after approval. |
