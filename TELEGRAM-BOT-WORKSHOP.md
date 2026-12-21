# Telegram Bot Workshop | ورشة بناء بوتات تيليغرام

[Download telegram-bot-workshop.zip](./telegram-bot-workshop.zip), extract it, and give the agent the **telegram-bot-workshop** folder. The entry point is `SKILL.md`. Its `assets/starter/` holds a Python starter, JSON examples, offline tests, and a five-minute manual GitHub Actions workflow. Put those starter files in a **new private demo repository**, not in the production bot repo.

نزّل الملف المضغوط وفكّه، واعطِ الإيجنت مجلد `telegram-bot-workshop` ليقرأ `SKILL.md`. السكل بتسألك عن الهدف واللغة والقوالب وطريقة الرد، بعدين بتشرح BotFather وGitHub Secrets. التجربة الحية مؤقتة وخاصّة بتستر واحد. القوالب ما بدها مفتاح ذكاء؛ Gemini أو Grok اختياريان، والوكيل الآخر يحتاج موصّلاً مراجَعاً.

هذه إضافة منفصلة، ولا تستبدل سكل الخدمات أو بوت الديمو أو سير عمله الحالي. 15 اختباراً محلياً نجحوا؛ لم تُشغّل التجربة الحية الجديدة.

## Bot identity modes | أنواع البوت حسب الحاجة للمعرّف

Choose **no stored IDs** for information, FAQs, and utilities. Choose **numeric Telegram sender ID** only for features such as “my requests” or access checks. The approved demo tester ID is separate. An offline-only bot needs no real ID, token, or GitHub run.

بوت المواعيد والأسعار ما بيخزّن معرّفات. بوت «طلباتي» بياخد المعرّف الرقمي للمرسل من تحديث تيليغرام، وبيستخدمه بس للخدمة المحددة. الملف `references/identity.md` داخل الحزمة فيه الأسئلة والأمثلة واختبارات القبول. هاد تحديث للسكل؛ كود الديمو الأساسي ما تغيّر.

