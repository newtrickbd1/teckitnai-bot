import os
import json
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
WEBHOOK_SECRET = os.environ.get("WEBHOOK_SECRET", "")
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
TELEGRAM_API = f"https://api.telegram.org/bot{BOT_TOKEN}"
OWNER_CHAT_ID = 5575844896  # Connie (@Newtrickbd) - address her as Sir


def send_message(chat_id, text):
    if not BOT_TOKEN:
        return {"ok": False, "error": "BOT_TOKEN missing"}
    # Telegram limit is 4096 characters per message
    for i in range(0, len(text), 4000):
        chunk = text[i:i + 4000]
        resp = requests.post(
            f"{TELEGRAM_API}/sendMessage",
            json={"chat_id": chat_id, "text": chunk},
            timeout=20,
        )
        resp.raise_for_status()
    return {"ok": True}


def ai_reply(user_text):
    if not GEMINI_API_KEY:
        return (
            "Hi! Ami TeckitnAiBot. Tomar message ta peyechi, "
            "ektu pore Connie tomake reply dibe. "
            "Tumi ki jante chao, seta ektu details e likho."
        )
    # Fast lite models first: gemini-2.0/2.5-flash return 404 for new
    # users now, and gemini-3.8-flash takes ~50s (past Vercel's ~10s
    # function limit), so it never answers in time. The lite models
    # answer in ~1s. Try them in order, logging failures for Vercel logs.
    models = ["gemini-3.5-flash-lite", "gemini-flash-lite-latest"]
    last_error = ""
    for model in models:
        try:
            url = (
                "https://generativelanguage.googleapis.com/v1beta/models/"
                f"{model}:generateContent?key={GEMINI_API_KEY}"
            )
            payload = {
                "contents": [
                    {
                        "parts": [
                            {
                                "text": (
                                    "You are a helpful Telegram bot assistant. "
                                    "Reply in the same language as the user, "
                                    "short and helpful.\n\nUser: " + user_text
                                )
                            }
                        ]
                    }
                ],
                "generationConfig": {"maxOutputTokens": 1024},
            }
            resp = requests.post(url, json=payload, timeout=8)
            if resp.status_code != 200:
                last_error = f"{model}: HTTP {resp.status_code} {resp.text[:200]}"
                print("Gemini error:", last_error, flush=True)
                continue
            data = resp.json()
            reply_text = data["candidates"][0]["content"]["parts"][0]["text"]
            if reply_text:
                return reply_text
            last_error = f"{model}: empty reply"
            print("Gemini error:", last_error, flush=True)
        except Exception as e:
            last_error = f"{model}: {e}"
            print("Gemini error:", last_error, flush=True)
            break  # a timeout here means Vercel is nearly out of time
    print("Gemini failed, last error:", last_error, flush=True)
    return (
        "Tomar message ta peyechi, kintu ekhon AI reply dite parchi na. "
        "Connie ektu pore reply dibe."
    )


@app.route("/", methods=["GET"])
def health():
    return jsonify({"ok": True, "bot": "TeckitnAiBot webhook"})


@app.route("/webhook", methods=["POST"])
def webhook():
    if WEBHOOK_SECRET:
        secret = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
        if secret != WEBHOOK_SECRET:
            return jsonify({"ok": False}), 403
    update = request.get_json(force=True, silent=True) or {}
    message = update.get("message") or {}
    text = (message.get("text") or "").strip()
    chat = message.get("chat") or {}
    chat_id = chat.get("id")
    if not chat_id or not text:
        return jsonify({"ok": True})
    if text == "/start":
        if chat_id == OWNER_CHAT_ID:
            reply = (
                "Hi Sir! Ami Muse ai bot. Tomake kivabe help korte pari? "
                "Tomar proshno ta likho, ami reply dibo."
            )
        else:
            reply = (
                "Hi! Ami Muse ai bot. Tomake kivabe help korte pari? "
                "Tomar proshno ta likho, ami reply dibo."
            )
    else:
        reply = ai_reply(text)
        if chat_id == OWNER_CHAT_ID and not reply.startswith("Sir"):
            reply = "Sir, " + reply
    send_message(chat_id, reply)
    return jsonify({"ok": True})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "3000"))
    app.run(host="0.0.0.0", port=port)
