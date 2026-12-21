"""Small private-chat Telegram demo. No user data is written locally."""

import argparse
from decimal import Decimal, ROUND_HALF_UP
import http.client
import json
import os
import re
import signal
import sys
import time
from threading import Event

MAX_RUNTIME = 300
MAX_REPLIES = 30
API_HOST = "api.telegram.org"
HELP = {
    "en": (
        "Three local services\n"
        "/convert 25 C F — temperature\n"
        "/checklist packing — checklist (packing or study)\n"
        "/suggest writing — local ideas (writing or learning)\n"
        "Change language: /language. No message history is saved by this bot."
    ),
    "ar": (
        "أهلاً! ثلاث خدمات محلية:\n"
        "/convert 25 C F — تحويل الحرارة\n"
        "/checklist packing — قائمة تجهيز (packing أو study)\n"
        "/suggest writing — أفكار ثابتة (writing أو learning)\n"
        "لتغيير اللغة: /language. البوت لا يحفظ سجلّ الرسائل."
    ),
}
CHECKLISTS = {
    "packing": {"en": "Packing\n1. ID and tickets\n2. Charger\n3. Weather-appropriate clothes",
                "ar": "قائمة تجهيز السفر\n١. الهوية والتذاكر\n٢. الشاحن\n٣. ملابس مناسبة للطقس"},
    "study": {"en": "Study\n1. Pick one topic\n2. Set a short timer\n3. Recall three key points",
              "ar": "قائمة المذاكرة\n١. حدّد موضوعاً واحداً\n٢. اضبط مؤقتاً قصيراً\n٣. استرجع ثلاث نقاط"},
}
SUGGESTIONS = {
    "writing": {"en": "Write one sentence about a problem, then give an example and a next step.",
                "ar": "اكتب جملة تصف مشكلة، ثم أعطِ مثالاً وخطوة تالية."},
    "learning": {"en": "Explain a new idea in one minute without notes, then check what you missed.",
                 "ar": "اشرح فكرة جديدة خلال دقيقة من دون ملاحظات، ثم راجع ما نسيته."},
}


def text_reply(text, preferred="en"):
    if not isinstance(text, str) or not text.startswith("/") or len(text) > 160:
        return None
    command, *words = text.split()
    # Suffixed commands are not in the supported private-chat menu.
    command = command.lower()
    if command not in {"/start", "/help", "/convert", "/checklist", "/suggest"}:
        return None
    lang = "ar" if preferred == "ar" else "en"
    if words and words[-1].lower() in HELP:
        lang = words.pop().lower()
    if command in {"/start", "/help"}:
        return HELP[lang]
    if command == "/convert":
        if len(words) == 3 and re.fullmatch(r"[+-]?[0-9]{1,4}(?:\.[0-9]{1,3})?", words[0], flags=re.ASCII):
            value = Decimal(words[0])
            pair = tuple(w.upper() for w in words[1:])
            if pair in {("C", "F"), ("F", "C")}:
                degrees = (value * 9 / 5 + 32) if pair == ("C", "F") else ((value - 32) * 5 / 9)
                result = degrees.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                label = "النتيجة" if lang == "ar" else "Result"
                return f"{label}: {value} °{pair[0]} = {result} °{pair[1]}"
        return ("الاستخدام: /convert 25 C F (أو /convert 77 F C)" if lang == "ar"
                else "Usage: /convert 25 C F (or /convert 77 F C)")
    entries = CHECKLISTS if command == "/checklist" else SUGGESTIONS
    if len(words) == 1 and words[0].lower() in entries:
        return entries[words[0].lower()][lang]
    choices = " | ".join(entries)
    return f"{'الاستخدام' if lang == 'ar' else 'Usage'}: {command} [{choices}]"


LANGUAGE_CHOICES = {"العربية": "ar", "English": "en"}
LANGUAGE_PROMPT = "اختار لغتك | Choose your language"


def inline(text, rows):
    return {"text": text, "reply_markup": {"inline_keyboard": [
        [{"text": title, "callback_data": key} for title, key in row] for row in rows
    ]}}


def language_prompt():
    return inline(LANGUAGE_PROMPT, [[(title, "lang:" + code) for title, code in LANGUAGE_CHOICES.items()]])


def services(lang):
    labels = ("تحويل الحرارة", "قوائم التجهيز", "اقتراح أفكار", "تغيير اللغة") if lang == "ar" else (
        "Convert temperature", "Checklists", "Idea prompts", "Change language")
    keys = ("menu:convert", "menu:checklist", "menu:suggest", "menu:language")
    return inline(HELP[lang], [[(label, key)] for label, key in zip(labels, keys)])


def button_result(data, lang):
    ar = lang == "ar"
    back = ("رجوع للخدمات" if ar else "Back to services", "menu:home")
    if data == "menu:home":
        return services(lang)
    if data == "menu:convert":
        text = ("اكتب درجة الحرارة ووحدتها، مثال: /convert 30 C F" if ar
                else "Type the value and units, for example: /convert 30 C F")
        return inline(text, [[("جرّب 30 °C" if ar else "Try 30 °C", "run:convert")], [back]])
    if data == "menu:checklist":
        return inline("أي قائمة بدك؟" if ar else "Choose a checklist:", [
            [("السفر" if ar else "Packing", "run:packing"), ("المذاكرة" if ar else "Study", "run:study")], [back]])
    if data == "menu:suggest":
        return inline("عن شو بدك فكرة؟" if ar else "Choose an idea topic:", [
            [("الكتابة" if ar else "Writing", "run:writing"), ("التعلّم" if ar else "Learning", "run:learning")], [back]])
    if data == "run:convert":
        return inline(text_reply("/convert 30 C F", lang), [[back]])
    if data in ("run:packing", "run:study"):
        return inline(CHECKLISTS[data[4:]][lang], [[back]])
    if data in ("run:writing", "run:learning"):
        return inline(SUGGESTIONS[data[4:]][lang], [[back]])
    return None


def callback_reply(update, started_at, allowed_chat, languages):
    query = update.get("callback_query")
    if not isinstance(query, dict):
        return None
    sender, msg, data, qid = (query.get(k) for k in ("from", "message", "data", "id"))
    if not isinstance(sender, dict) or not isinstance(msg, dict) or not isinstance(data, str) or len(data) > 30:
        return None
    if not isinstance(qid, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", qid):
        return None
    chat, date = msg.get("chat"), msg.get("date")
    if not isinstance(chat, dict):
        return None
    chat_id, sender_id = chat.get("id"), sender.get("id")
    if (chat.get("type") != "private" or sender.get("is_bot") is not False or
            type(chat_id) is not int or chat_id <= 0 or type(sender_id) is not int or sender_id != chat_id or
            (allowed_chat is not None and chat_id != allowed_chat) or type(date) is not int or date <= started_at):
        return None
    if data in ("lang:ar", "lang:en"):
        lang = data[5:]
        languages[chat_id] = lang
        return qid, chat_id, services(lang)
    if data == "menu:language":
        return qid, chat_id, language_prompt()
    lang = languages.get(chat_id)
    response = button_result(data, lang or "en")
    if response is None:
        return None
    return qid, chat_id, response if lang else language_prompt()


def reply_for_update(update, started_at, allowed_chat=None, languages=None):
    if not isinstance(update, dict):
        return None
    msg = update.get("message")
    if not isinstance(msg, dict):
        return None
    chat, sender, date = msg.get("chat"), msg.get("from"), msg.get("date")
    if not isinstance(chat, dict) or not isinstance(sender, dict):
        return None
    chat_id, sender_id = chat.get("id"), sender.get("id")
    # Restrict sends to the human who just messaged, in that same private chat.
    if (chat.get("type") != "private" or sender.get("is_bot") is not False
            or type(chat_id) is not int or chat_id <= 0 or type(sender_id) is not int
            or chat_id != sender_id or (allowed_chat is not None and chat_id != allowed_chat)
            or type(date) is not int or date <= started_at or msg.get("via_bot")
            or msg.get("forward_origin") or msg.get("is_automatic_forward")):
        return None
    if "business_connection_id" in msg or "guest_query_id" in msg:
        return None
    text = msg.get("text")
    if not isinstance(text, str) or len(text) > 160:
        return None
    if languages is None:
        languages = {}
    parts = text.split()
    command = parts[0].lower() if parts and text.startswith("/") else None
    if command in {"/start", "/language"}:
        return chat_id, language_prompt()
    if text in LANGUAGE_CHOICES:
        lang = LANGUAGE_CHOICES[text]
        languages[chat_id] = lang
        return chat_id, services(lang)
    if command not in {"/help", "/menu", "/convert", "/checklist", "/suggest"}:
        return None
    lang = languages.get(chat_id)
    if lang is None:
        return chat_id, language_prompt()
    if command in {"/menu", "/help"}:
        return chat_id, services(lang)
    # The chosen language controls the session. Legacy suffixes stay accepted
    # as syntax to avoid breaking existing saved commands, but cannot switch it.
    if len(parts) > 1 and parts[-1].lower() in HELP:
        parts.pop()
    answer = text_reply(" ".join(parts), lang)
    return (chat_id, answer) if answer else None


class ApiError(Exception):
    """Contains only fixed, non-sensitive labels."""
    def __init__(self, status):
        self.status = status
        super().__init__("Telegram API request failed")


class Telegram:
    def __init__(self, token):
        if not isinstance(token, str) or not re.fullmatch(r"[0-9]{5,20}:[A-Za-z0-9_-]{20,100}", token):
            raise ValueError("Missing or invalid TELEGRAM_BOT_TOKEN")
        self._token = token

    def _call(self, method, payload, timeout):
        conn = http.client.HTTPSConnection(API_HOST, timeout=timeout)
        try:
            conn.request("POST", f"/bot{self._token}/{method}",
                         body=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
                         headers={"Content-Type": "application/json"})
            response = conn.getresponse()
            if response.status != 200:
                raise ApiError(response.status)
            raw = response.read(512 * 1024 + 1)
            if len(raw) > 512 * 1024:
                raise ApiError(0)
            data = json.loads(raw)
            if not isinstance(data, dict) or data.get("ok") is not True or "result" not in data:
                raise ApiError(0)
            return data["result"]
        except (OSError, http.client.HTTPException, ValueError):
            raise ApiError(0) from None
        finally:
            conn.close()

    def poll(self, offset, seconds, timeout):
        payload = {"allowed_updates": ["message", "callback_query"], "limit": 20, "timeout": seconds}
        if offset is not None:
            payload["offset"] = offset
        result = self._call("getUpdates", payload, timeout)
        if not isinstance(result, list):
            raise ApiError(0)
        return result

    def reply(self, chat_id, text, timeout):
        # No parse_mode, links, user-supplied markup, or derived recipients.
        payload = {"chat_id": chat_id, "text": text}
        if isinstance(text, dict):
            payload = {"chat_id": chat_id, "text": text["text"], "reply_markup": text["reply_markup"]}
        self._call("sendMessage", payload, timeout)

    def acknowledge(self, callback_id, timeout):
        self._call("answerCallbackQuery", {"callback_query_id": callback_id}, timeout)


class DemoDeadline(Exception):
    pass


def run(api, seconds, stop, allowed_chat=None, *, clock=time.monotonic, wall=time.time):
    deadline, started_at = clock() + seconds, int(wall())
    offset, sent = None, 0
    languages = {}
    print("Private Telegram demo ready. Send a new command now.", flush=True)
    while not stop.is_set() and sent < MAX_REPLIES:
        left = deadline - clock()
        if left < 1:
            break
        try:
            updates = api.poll(offset, min(8, max(0, int(left) - 1)), min(10, left))
        except ApiError as e:
            if e.status in (401, 403, 404, 409):
                print("Demo stopped: check the token or existing bot poller/webhook.", file=sys.stderr)
                return 1
            stop.wait(min(2, max(0, deadline - clock())))
            continue
        for update in updates:
            if stop.is_set() or sent >= MAX_REPLIES:
                break
            if not isinstance(update, dict) or type(update.get("update_id")) is not int or update["update_id"] < 0:
                continue
            update_id = update["update_id"]
            if offset is not None and update_id < offset:
                continue
            offset = update_id + 1
            cb = callback_reply(update, started_at, allowed_chat, languages)
            reply = (cb[1], cb[2]) if cb else reply_for_update(update, started_at, allowed_chat, languages)
            left = deadline - clock()
            if left < 1:
                break
            if reply:
                # Count attempts; don't repeat a send when the result is ambiguous.
                sent += 1
                if cb:
                    try:
                        api.acknowledge(cb[0], min(2, left))
                    except ApiError:
                        pass
                    left = deadline - clock()
                    if left < 1:
                        break
                try:
                    api.reply(*reply, min(5, left))
                except ApiError:
                    print("A reply could not be confirmed; not retried.", file=sys.stderr)
    print("Demo stopped.", flush=True)
    return 0


def main():
    parser = argparse.ArgumentParser(description="Private-chat Telegram demo (1–300 seconds)")
    parser.add_argument("--seconds", type=int, default=300, choices=range(1, MAX_RUNTIME + 1), metavar="1..300")
    args = parser.parse_args()
    try:
        api = Telegram(os.environ.get("TELEGRAM_BOT_TOKEN"))
        raw_id = os.environ.get("TELEGRAM_DEMO_CHAT_ID", "")
        if raw_id and not re.fullmatch(r"[1-9][0-9]{0,15}", raw_id):
            raise ValueError("Invalid demo chat ID")
    except ValueError:
        print("Set a valid TELEGRAM_BOT_TOKEN and check the optional TELEGRAM_DEMO_CHAT_ID.", file=sys.stderr)
        return 2
    stop = Event()
    signal.signal(signal.SIGINT, lambda *_: stop.set())
    signal.signal(signal.SIGTERM, lambda *_: stop.set())
    if hasattr(signal, "SIGALRM"):
        def expire(*_):
            raise DemoDeadline()
        signal.signal(signal.SIGALRM, expire)
        signal.alarm(args.seconds)
    try:
        return run(api, args.seconds, stop, int(raw_id) if raw_id else None)
    except DemoDeadline:
        print("Demo stopped at the time limit.", flush=True)
        return 0
    except Exception:
        # Never print HTTP errors, request paths, tokens, IDs, or incoming text.
        print("Demo stopped due to an unexpected error.", file=sys.stderr)
        return 1
    finally:
        if hasattr(signal, "SIGALRM"):
            signal.alarm(0)


if __name__ == "__main__":
    raise SystemExit(main())
