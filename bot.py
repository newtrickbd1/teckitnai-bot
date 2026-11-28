import os
import io
import json
import base64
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



def send_photo(chat_id, image_bytes, caption=""):
    if not BOT_TOKEN:
        return {"ok": False, "error": "BOT_TOKEN missing"}
    resp = requests.post(
        f"{TELEGRAM_API}/sendPhoto",
        data={"chat_id": chat_id, "caption": caption},
        files={"photo": ("edited.jpg", image_bytes, "image/jpeg")},
        timeout=20,
    )
    resp.raise_for_status()
    return {"ok": True}


def download_telegram_photo(file_id):
    """Download a Telegram photo by file_id, return JPEG bytes or None."""
    if not BOT_TOKEN:
        return None
    r = requests.post(f"{TELEGRAM_API}/getFile", json={"file_id": file_id}, timeout=10)
    r.raise_for_status()
    file_path = (r.json().get("result") or {}).get("file_path")
    if not file_path:
        return None
    r2 = requests.get(f"https://api.telegram.org/file/bot{BOT_TOKEN}/{file_path}", timeout=15)
    r2.raise_for_status()
    return r2.content


def gemini_photo_text(image_bytes, prompt):
    """Ask the fast Gemini lite model about a photo. Returns text or None."""
    if not GEMINI_API_KEY:
        return None
    try:
        url = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            "gemini-3.5-flash-lite:generateContent?key=" + GEMINI_API_KEY
        )
        payload = {
            "contents": [
                {
                    "parts": [
                        {"text": prompt},
                        {
                            "inline_data": {
                                "mime_type": "image/jpeg",
                                "data": base64.b64encode(image_bytes).decode(),
                            }
                        },
                    ]
                }
            ],
            "generationConfig": {"maxOutputTokens": 1024},
        }
        resp = requests.post(url, json=payload, timeout=8)
        if resp.status_code != 200:
            print("Gemini photo error:", resp.status_code, resp.text[:200], flush=True)
            return None
        data = resp.json()
        return data["candidates"][0]["content"]["parts"][0]["text"]
    except Exception as e:
        print("Gemini photo error:", e, flush=True)
        return None


def pil_edit_photo(image_bytes, instruction):
    """Simple offline photo edits with Pillow. Returns JPEG bytes or None."""
    try:
        from PIL import Image, ImageEnhance, ImageFilter
    except Exception as e:
        print("PIL unavailable:", e, flush=True)
        return None
    try:
        img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        inst = (instruction or "").lower()
        if "black" in inst or "white" in inst or "grayscale" in inst or "sada" in inst:
            img = img.convert("L").convert("RGB")
        if "blur" in inst:
            img = img.filter(ImageFilter.GaussianBlur(3))
        if "bright" in inst or "ujjol" in inst:
            img = ImageEnhance.Brightness(img).enhance(1.5)
        if "dark" in inst:
            img = ImageEnhance.Brightness(img).enhance(0.6)
        if "sharp" in inst:
            img = ImageEnhance.Sharpness(img).enhance(2.0)
        if "colour" in inst or "color" in inst or "rong" in inst:
            img = ImageEnhance.Color(img).enhance(1.6)
        if "rotate" in inst:
            img = img.rotate(90, expand=True)
        if "flip" in inst:
            img = img.transpose(Image.FLIP_LEFT_RIGHT)
        # Default enhance when no keyword matched
        if not any(k in inst for k in ("black", "white", "grayscale", "sada", "blur", "bright", "ujjol", "dark", "sharp", "colour", "color", "rong", "rotate", "flip")):
            img = ImageEnhance.Color(img).enhance(1.3)
            img = ImageEnhance.Sharpness(img).enhance(1.5)
            img = ImageEnhance.Brightness(img).enhance(1.1)
        out = io.BytesIO()
        img.save(out, "JPEG", quality=90)
        return out.getvalue()
    except Exception as e:
        print("PIL edit error:", e, flush=True)
        return None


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
    chat = message.get("chat") or {}
    chat_id = chat.get("id")
    if not chat_id:
        return jsonify({"ok": True})

    # --- Photo messages: text copy (OCR) and simple edits ---
    photos = message.get("photo") or []
    if photos:
        caption = (message.get("caption") or "").strip()
        photo = photos[-1]  # largest size
        image_bytes = download_telegram_photo(photo.get("file_id", ""))
        if not image_bytes:
            send_message(chat_id, "Pic ta download korte parchi na, abar pathao.")
            return jsonify({"ok": True})
        if "edit" in caption.lower():
            instruction = caption.lower().replace("edit", "", 1).strip()
            edited = pil_edit_photo(image_bytes, instruction)
            if edited:
                send_photo(chat_id, edited, "Edited pic")
            else:
                send_message(chat_id, "Pic edit korte parchi na ekhon.")
            return jsonify({"ok": True})
        # Default: copy the text from the pic
        extracted = gemini_photo_text(
            image_bytes,
            "Extract all text visible in this image exactly, in original order and language. Return only the extracted text, nothing else. If no text is visible, describe the photo briefly in Bengali.",
        )
        if extracted:
            reply = extracted
            if chat_id == OWNER_CHAT_ID and not reply.startswith("Sir"):
                reply = "Sir, pic er lekha:\n" + reply
            send_message(chat_id, reply)
        else:
            send_message(chat_id, "Pic er lekha porte parchi na, abar try koro.")
        return jsonify({"ok": True})

    text = (message.get("text") or "").strip()
    if not text:
        return jsonify({"ok": True})
    if text == "/start":
        if chat_id == OWNER_CHAT_ID:
            reply = (
                "Hi Sir! Ami Muse ai bot. Tomake kivabe help korte pari? "
                "Tomar proshno ta likho, ami reply dibo. "
                "Pic pathale tar lekha copy kore dibo, ar caption e 'edit' likhle pic edit kore dibo."
            )
        else:
            reply = (
                "Hi! Ami Muse ai bot. Tomake kivabe help korte pari? "
                "Tomar proshno ta likho, ami reply dibo. "
                "Pic pathale tar lekha copy kore dibo, ar caption e 'edit' likhle pic edit kore dibo."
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
