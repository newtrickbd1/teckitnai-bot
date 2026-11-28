# Instant webhook bot for @TeckitnAiBot

This is a small Flask webhook bot. Telegram sends each new message to
your server immediately, and the server replies immediately. That is
how instant reply works. Muse in this chat checks every 1 minute,
so it cannot be second-by-second instant on its own.

Important: this server does NOT use Muse directly. Muse has no public
API that an outside server can call. The server replies with Gemini
when a Gemini key is set, otherwise it sends a short holding reply.
Connie still gets the full Muse check in this chat every 1 minute.

## What you need

- The bot token from @BotFather. Never put it in the code. Put it
  in the server as an environment variable named BOT_TOKEN.
- A server account on Railway or Render.
- Optional: a Gemini API key, as GEMINI_API_KEY, for AI replies.
  Without it, the bot sends a short holding reply instantly.
- Optional: a webhook secret, as WEBHOOK_SECRET.

## Deploy on Railway

1. Create a new project on Railway, deploy from this folder.
2. Set these variables in Railway: BOT_TOKEN, GEMINI_API_KEY
   (optional), WEBHOOK_SECRET (optional, any random text).
3. Railway gives you a public domain like
   https://your-app.up.railway.app
4. Set the Telegram webhook to that domain plus /webhook.
   Open in a browser, replacing the domain and token:
   https://api.telegram.org/bot<YOUR_TOKEN>/setWebhook?url=https://your-app.up.railway.app/webhook
   Do not share that link. It contains the token.
5. Send /start to @TeckitnAiBot. It should reply at once.
6. After the webhook is set, Muse's 1-minute check in this chat
   will see no new updates through getUpdates, because Telegram
   now sends updates to the webhook instead. That is expected.
   Turn off the Muse check if you want only the webhook to reply.

## Deploy on Render - free

You need a free Render account, no credit card required for the
free web service tier, and a GitHub repository with this code.

1. Push this folder to a GitHub repository. On GitHub, create a
   new repo, then upload bot.py, requirements.txt, Procfile,
   render.yaml and .python-version.
2. In the Render dashboard, click New, then Web Service.
3. Connect the GitHub repo you just pushed.
4. Set Language to Python 3.
5. Set Build Command to: pip install -r requirements.txt
6. Set Start Command to: gunicorn bot:app --bind 0.0.0.0:$PORT
7. Choose the Free instance type.
8. In Environment, add BOT_TOKEN, and GEMINI_API_KEY if you
   want AI replies. Do not put the token in the code.
9. Click Create Web Service. Render builds the app and gives
   you a live URL on onrender.com, like
   https://teckitnai-bot.onrender.com
10. Set the Telegram webhook to that domain plus /webhook.
    Open in a browser, replacing the domain and token:
    https://api.telegram.org/bot<YOUR_TOKEN>/setWebhook?url=https://teckitnai-bot.onrender.com/webhook
    Do not share that link. It contains the token.
11. Send /start to @TeckitnAiBot. It should reply at once.

Note: Render free services spin down after 15 minutes of no
traffic. The next request pays a cold-start penalty of roughly
a minute while the instance restarts. The first message after
a sleep may be slow.

After the webhook is set, Muse's 1-minute check in this chat
will see no new updates through getUpdates, because Telegram
now sends updates to the webhook instead. That is expected.
Turn off the Muse check if you want only the webhook to reply.

## Test

Send "Hi" to @TeckitnAiBot. You should get a reply in seconds,
not after 1 minute.
