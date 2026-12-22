# Telegram Service Agent Kit

[العربية](README.ar.md) · [Reusable skill](SKILL.md) · [Evidence](EVIDENCE.md)

A bilingual, private-chat Telegram demo using Python’s standard library. GitHub holds the source and can run one manual five-minute session. GitHub Pages cannot run the Python bot; this kit does not provide 24/7 hosting.

| Command | What it does |
| --- | --- |
| `/start`, `/help` | Show the approved menu. |
| `/convert 25 C F` | Convert Celsius to Fahrenheit, or reverse with `/convert 77 F C`. |
| `/checklist packing` | Show a local list for `packing` or `study`. |
| `/suggest writing` | Show a local prompt for `writing` or `learning`. |

On `/start`, tap **العربية** or **English**. A tappable service menu appears inside the message. Use `/menu` to show it again. Commands can stay in Latin characters with no language suffix. Use `/language` to switch. The selection stays in memory for this demo run only and is not logged or stored permanently.

## Offline first

Python 3.10 or newer; no package install, credentials, or network.

```sh
python3 -m unittest -v
```

This checks synthetic updates and a mock polling transport. It does not send any Telegram messages.

## Run one live test (optional)

1. After approval, create a **separate** test bot with [official BotFather](https://t.me/BotFather). Do not use a production bot or connect this kit to one that already has a webhook/poller. Keep the token private. Do not enable adding the demo bot to groups.
2. In the GitHub repository, set **Settings → Secrets and variables → Actions → New repository secret**. Name it `TELEGRAM_BOT_TOKEN`. Optionally add `TELEGRAM_DEMO_CHAT_ID`, the known numeric private user/chat ID of the authorized tester. Without this ID anyone who finds the bot may actively message it and get the same static services during the window. Only grant repo write access to people authorized to handle its secret.
3. In **Actions**, select **Telegram demo (5 minutes) → Run workflow** on the default `main` branch. After the job prints **Private Telegram demo ready**, send `/start` in a direct chat, choose a language, then send `/convert 25 C F`. Verify the returned text and the job's completed state. The bot stops after five minutes or 30 reply attempts, whichever comes first. Cancel the job to stop earlier; one in-flight reply may still finish.
4. For a local smoke after setup, inject the token securely via environment and run `python3 bot.py --seconds 60`. Avoid putting the token into shell history. Never run a local poller and a GitHub run on the same bot simultaneously.

The runner sends only after a supported, newly received private command; old queued messages, groups, forwarded messages and unsupported text are ignored. Logs contain no token, incoming text or chat IDs. The bot does not persist chat data; Telegram itself still processes and retains chat messages under its own policies. A failed send is not automatically retried. If a token is exposed, revoke it using BotFather and replace the repository secret.

See the [Telegram Bot API](https://core.telegram.org/bots/api#getupdates) for polling behavior and the [GitHub Actions secrets guide](https://docs.github.com/actions/security-guides/using-secrets-in-github-actions) for credential handling.

## Related ZoZoPeak projects | مشاريع ZoZoPeak المرتبطة

- [Agent Skills Lab — reusable workflow skills](https://github.com/yazanzozopeak/agent-skills-lab)
- [Public project directory | دليل جميع المشاريع العامة](https://github.com/yazanzozopeak/zozopeak-tools-showcase/blob/main/PROJECTS.md)

