---
name: build-telegram-service-bot
description: Build or adapt a small bilingual Telegram bot with approved private-chat services, offline fixtures, and a bounded manual GitHub Actions demo. Use for a new bot, not for broadcasting or permanent hosting.
---

# Build a Telegram service bot | إنشاء بوت خدمات تيليجرام

1. **Scope | حدّد النطاق.** Ask only for the bot's name, audience/tester, response languages and up to three requested services if not already known. Suggest a small command menu and get approval for its exact services and the live test destination. A token, account, or repo reference is not permission to message people, add a group, or create a bot.
2. **Default menu | القائمة الافتراضية.** `/start`, `/help`, `/convert 25 C F`, `/checklist packing`, `/suggest writing`. The temperature service is mathematical only; the other two use static approved lists. Start with a visible language choice: **العربية** or **English**. Gate the menu until the user chooses, keep their choice per chat for the active run, and let `/language` change it. After selection show real inline service buttons under the message, not just command text. Provide `/menu` and a back button, and test clicking through at least one full path per service. Shared service commands do not need a suffix. Unknown commands and free text do not trigger a response.
3. **Safety design | حدود التشغيل.** Only react to a new recognized command received from a human in a private bot chat. Reply to the same chat, with plain text, and keep no local user records. Do not connect external AI, collect leads, add groups, or create outbound messages from this kit. Keep the demo token in `TELEGRAM_BOT_TOKEN`; never ask the owner to paste it into chat, source files, logs, command arguments or issue text. Optionally restrict a specific tester through `TELEGRAM_DEMO_CHAT_ID`.
4. **One-command offline check | اختبار بلا شبكة.** Run `python3 -m unittest -v`. Verify the initial language gate, changing language, private per-chat isolation, example commands, rejection of groups, old messages and unsupported commands, and that an unclear send is never repeated. Record command, test results, whether any network/account access was used, and mark untested cases explicitly.
5. **Live run only after approval | التجربة بعد الموافقة.** Use a separate tester bot from the official BotFather. Only after approval of the bot, private tester and menu, configure the GitHub secret and manually run **Telegram demo (5 minutes)** on `main`. Once the runner says ready, use the authorized tester account to send `/start` and one known command in the bot DM. Read back the bot's actual replies and confirm the runner stopped. Do not mail, DM or broadcast to anyone else, or replace an existing webhook.
6. **Evidence | وثّق النتيجة.** Distinguish offline tests, a live GitHub run starting, an actual Telegram reply, and verified shutdown. A queued run or successful offline test does not prove a live reply. Use cropped/redacted evidence. No deployment or publication follows automatically.

Quick Arabic checklist: اتفق على الأوامر وحساب الاختبار أولاً؛ نفّذ الفحوص المحلية؛ شغّل الديمو يدوياً بعد الموافقة؛ تحقّق من الرد في الخاص ومن توقف التشغيل. تشغيل GitHub Actions مؤقت، وليس استضافة دائمة.

## Telegram interface check | فحص زر الأوامر

Register [the command list](TELEGRAM-COMMANDS.txt) via the verified BotFather `/setcommands` for the approved bot, or via the official Bot API `setMyCommands`. This native Menu button near the composer is different from inline service buttons. Open the bot’s private chat and click the native Menu to verify the registered items, even when the manual runner is stopped. The services themselves still need a running bot.

سجّل الأوامر حتى يظهر زر قائمة تيليجرام قرب الكتابة. افحص الزر في المحادثة نفسها، ولا تعتبر الأزرار اللي تحت الرسالة دليل على ظهوره.
