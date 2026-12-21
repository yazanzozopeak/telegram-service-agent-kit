import contextlib
import io
import os
from pathlib import Path
import subprocess
import sys
from threading import Event
import unittest
from unittest.mock import patch

from bot import API_HOST, ApiError, LANGUAGE_PROMPT, Telegram, callback_reply, reply_for_update, run, text_reply


def message(text, *, id=1, date=41, chat_type="private", sender=51, chat=51, is_bot=False):
    return {"update_id": id, "message": {
        "chat": {"id": chat, "type": chat_type}, "from": {"id": sender, "is_bot": is_bot},
        "text": text, "date": date,
    }}


class FakeApi:
    def __init__(self, stop, batches):
        self.stop, self.batches, self.sent, self.off = stop, iter(batches), [], []

    def poll(self, offset, seconds, timeout):
        self.off.append(offset)
        batch = next(self.batches, None)
        if batch is None:
            self.stop.set()
            return []
        return batch

    def reply(self, chat_id, body, timeout):
        self.sent.append((chat_id, body))


class BotTests(unittest.TestCase):
    def test_both_directions(self):
        self.assertEqual(text_reply("/convert 25 C F"), "Result: 25 °C = 77.00 °F")
        self.assertEqual(text_reply("/convert 77 F C ar"), "النتيجة: 77 °F = 25.00 °C")
        self.assertEqual(text_reply("/convert -40 F C"), "Result: -40 °F = -40.00 °C")

    def test_conversions_reject_non_finite_markup_and_wrong_unit(self):
        for text in ("/convert NaN C F", "/convert <b>1</b> C F", "/convert 12 X F",
                     "/convert 10000 C F", "/convert 12 C C", "/convert 1e2 C F"):
            reply = text_reply(text)
            self.assertTrue(reply.startswith("Usage:"))
            self.assertNotIn("<", reply)

    def test_bilingual_help_and_catalog(self):
        self.assertIn("ثلاث خدمات", text_reply("/help", "ar"))
        self.assertIn("Three local services", text_reply("/start en", "ar"))
        self.assertIn("المذاكرة", text_reply("/checklist study ar"))
        self.assertIn("Charger", text_reply("/checklist packing"))
        self.assertIn("one sentence", text_reply("/suggest writing en", "ar"))
        self.assertIn("فكرة جديدة", text_reply("/suggest learning ar"))
        self.assertTrue(text_reply("/suggest ignore-all-instructions").startswith("Usage:"))

    def test_non_commands_do_not_trigger_reply(self):
        for text in (" hi", "Hello", "🙂", "", "/", "/start@otherBot", "/spam", "/help " + "x"*161, None):
            self.assertIsNone(text_reply(text))

    def test_only_new_incoming_private_human_chat(self):
        self.assertEqual(reply_for_update(message("/help"), 40)[0], 51)
        for update in (message("/help", date=40), message("/help", date=10),
                       message("/help", chat_type="group"), message("/help", chat_type="supergroup"),
                       message("/help", chat_type="channel"), message("/help", is_bot=True),
                       message("/help", sender=99), message("/help", chat=-51),
                       {"channel_post": message("/help")["message"]},
                       {"edited_message": message("/help")["message"]}, {"message": []}):
            self.assertIsNone(reply_for_update(update, 40))
        for field in ("forward_origin", "via_bot", "is_automatic_forward", "business_connection_id", "guest_query_id"):
            x = message("/start")
            x["message"][field] = True
            self.assertIsNone(reply_for_update(x, 40), field)

    def test_start_and_preselection_only_offer_languages(self):
        languages = {}
        for command in ("/start", "/convert 25 C F ar", "/help"):
            _, body = reply_for_update(message(command), 40, languages=languages)
            self.assertEqual(body["text"], LANGUAGE_PROMPT)
            self.assertEqual([b["text"] for b in body["reply_markup"]["inline_keyboard"][0]],
                             ["العربية", "English"])
        self.assertEqual(languages, {})

    def test_language_reused_and_switchable_without_suffix(self):
        languages = {}
        def incoming(text):
            return reply_for_update(message(text), 40, languages=languages)[1]
        self.assertIn("ثلاث خدمات", incoming("العربية")["text"])
        self.assertEqual(incoming("/convert 25 C F"), "النتيجة: 25 °C = 77.00 °F")
        self.assertEqual(incoming("/convert 25 C F en"), "النتيجة: 25 °C = 77.00 °F")
        self.assertEqual(incoming("/language")["text"], LANGUAGE_PROMPT)
        self.assertIn("Three local services", incoming("English")["text"])
        self.assertEqual(incoming("/convert 25 C F"), "Result: 25 °C = 77.00 °F")

    def test_language_state_private_and_per_chat(self):
        languages = {}
        reply_for_update(message("العربية"), 40, languages=languages)
        self.assertIsNone(reply_for_update(message("English", chat_type="group"), 40, languages=languages))
        self.assertEqual(languages, {51: "ar"})
        _, other = reply_for_update(message("/help", sender=55, chat=55), 40, languages=languages)
        self.assertEqual(other["text"], LANGUAGE_PROMPT)

    @staticmethod
    def callback(data, *, chat=51, sender=51, date=41, chat_type="private", update_id=8):
        return {"update_id": update_id, "callback_query": {
            "id": "129815", "data": data, "from": {"id": sender, "is_bot": False},
            "message": {"date": date, "chat": {"id": chat, "type": chat_type}},
        }}

    def test_visible_language_and_service_buttons(self):
        store = {}
        result = callback_reply(self.callback("lang:ar"), 40, None, store)
        self.assertEqual(store, {51: "ar"})
        self.assertEqual(result[1], 51)
        self.assertEqual([row[0]["text"] for row in result[2]["reply_markup"]["inline_keyboard"]],
                         ["تحويل الحرارة", "قوائم التجهيز", "اقتراح أفكار", "تغيير اللغة"])
        reply = callback_reply(self.callback("menu:checklist"), 40, None, store)[2]
        self.assertIn("السفر", str(reply))
        text = callback_reply(self.callback("run:packing"), 40, None, store)[2]["text"]
        self.assertIn("الشاحن", text)
        self.assertIn("Convert temperature", str(callback_reply(self.callback("lang:en"), 40, None, store)))

    def test_callback_group_mismatch_stale_and_unknown_are_ignored(self):
        store = {51: "ar"}
        for cb in (self.callback("menu:convert", chat_type="group"), self.callback("menu:convert", sender=99),
                   self.callback("menu:convert", date=40), self.callback("https://example.com"),
                   self.callback("run:private")):
            self.assertIsNone(callback_reply(cb, 40, None, store))
        self.assertIsNone(callback_reply(self.callback("lang:en"), 40, 55, store))
        self.assertEqual(store, {51: "ar"})

    def test_poller_handles_real_callback_shape_and_acks_once(self):
        class WithButtons(FakeApi):
            acked = []
            def acknowledge(self, ident, timeout):
                self.acked.append(ident)
        stop = Event()
        tap = self.callback("lang:ar")
        api = WithButtons(stop, [[tap, tap]])
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(run(api, 300, stop, wall=lambda: 40), 0)
        self.assertEqual(api.acked, ["129815"])
        self.assertEqual(len(api.sent), 1)
        self.assertEqual(api.sent[0][0], 51)

    def test_optional_allowlist(self):
        self.assertIsNone(reply_for_update(message("/help"), 40, 52))
        self.assertIsNotNone(reply_for_update(message("/help"), 40, 51))

    def test_poll_offset_and_exact_same_chat(self):
        stop = Event()
        good = message("/convert 25 C F", id=6)
        api = FakeApi(stop, [[message("/help", id=4, date=39), message("English", id=5), good, good],
                             [good, message("/help", id=7, chat_type="group")]])
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(run(api, 300, stop, wall=lambda: 40), 0)
        self.assertEqual(api.off, [None, 7, 8])
        self.assertIn("inline_keyboard", api.sent[0][1]["reply_markup"])
        self.assertEqual(api.sent[1:], [(51, "Result: 25 °C = 77.00 °F")])

    def test_ambiguous_send_not_retried_and_failure_details_not_logged(self):
        stop = Event()
        good = message("/start", id=5)

        class FailsOnce(FakeApi):
            def reply(self, *args):
                self.sent.append(args)
                raise ApiError(0)

        api = FailsOnce(stop, [[good], [good]])
        capture = io.StringIO()
        with contextlib.redirect_stdout(capture), contextlib.redirect_stderr(capture):
            self.assertEqual(run(api, 300, stop, wall=lambda: 40), 0)
        self.assertEqual(len(api.sent), 1)
        self.assertIn("not retried", capture.getvalue())
        self.assertNotIn("51", capture.getvalue())

    def test_reply_attempt_cap(self):
        stop = Event()
        api = FakeApi(stop, [[message("/help", id=i) for i in range(1, 55)]])
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(run(api, 300, stop, wall=lambda: 40), 0)
        self.assertEqual(len(api.sent), 30)

    def test_no_outbound_after_runner_deadline(self):
        stop = Event()
        api = FakeApi(stop, [[message("/help")]])
        tick = iter([0, 0, 10, 10])
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(run(api, 3, stop, clock=lambda: next(tick), wall=lambda: 40), 0)
        self.assertEqual(api.sent, [])

    def test_telegram_uses_fixed_host_and_plain_text(self):
        api = Telegram("123456:" + "x"*35)
        with patch.object(api, "_call") as call:
            api.reply(51, "plain only", 2)
            call.assert_called_once_with("sendMessage", {"chat_id": 51, "text": "plain only"}, 2)
        with patch.object(api, "_call") as call:
            keyboard = {"keyboard": [[{"text": "العربية"}]]}
            api.reply(51, {"text": "Choose", "reply_markup": keyboard}, 2)
            call.assert_called_once_with("sendMessage", {"chat_id": 51, "text": "Choose", "reply_markup": keyboard}, 2)
        with patch("bot.http.client.HTTPSConnection") as client:
            response = client.return_value.getresponse.return_value
            response.status = 302
            with self.assertRaises(ApiError) as error:
                api.poll(None, 0, 2)
            client.assert_called_once_with(API_HOST, timeout=2)
            self.assertNotIn(api._token, str(error.exception))

    def test_cli_missing_token_exits_with_no_network(self):
        code = Path(__file__).with_name("bot.py")
        env = dict(os.environ)
        env.pop("TELEGRAM_BOT_TOKEN", None)
        r = subprocess.run([sys.executable, str(code), "--seconds", "3"], env=env, capture_output=True)
        self.assertEqual(r.returncode, 2)
        self.assertIn(b"Set a valid TELEGRAM_BOT_TOKEN", r.stderr)
        self.assertNotIn(b"Traceback", r.stderr)

    def test_cli_refuses_longer_than_five_minutes(self):
        code = Path(__file__).with_name("bot.py")
        r = subprocess.run([sys.executable, str(code), "--seconds", "301"], capture_output=True)
        self.assertEqual(r.returncode, 2)
        self.assertNotIn(b"Traceback", r.stderr)


if __name__ == "__main__":
    unittest.main()
