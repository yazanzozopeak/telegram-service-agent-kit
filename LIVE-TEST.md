# تجربة تيليجرام الفعلية | Live Telegram smoke test

21 ديسمبر 2026 (UTC). بوت اختبار مستقل: [@ZoZoServiceLabBot](https://t.me/ZoZoServiceLabBot). اختبرناه في محادثة خاصة من الحساب المخصص للتجربة، من دون إضافة البوت إلى قناة أو مجموعة.

[GitHub Actions demo run #1](https://github.com/yazanzozopeak/telegram-service-agent-kit/actions/runs/50707628785). Built-in Linux runner, manual main-branch dispatch, temporary polling window of five minutes, no continuous deployment. API token is stored only as a repository secret.

| Command | Observed Telegram reply |
| --- | --- |
| `/start` | Three local services, with bilingual help. |
| `/convert 25 C F ar` | النتيجة: 25 °C = 77.00 °F |
| `/checklist packing ar` | قائمة تجهيز السفر: الهوية والتذاكر، الشاحن، ملابس مناسبة للطقس. |
| `/suggest writing ar` | اكتب جملة تصف مشكلة، ثم أعطِ مثالاً وخطوة تالية. |

All four are actual replies, not fixture output. The separate Offline tests workflow passed; the local suite printed 13/13. No chat identifier or credential is included in this evidence.
