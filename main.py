import os
from flask import Flask, request
import requests

BOT_TOKEN = os.environ.get("BOT_TOKEN")
PUBLIC_CHANNEL_ID = os.environ.get("PUBLIC_CHANNEL_ID")
LOG_CHANNEL_ID = os.environ.get("LOG_CHANNEL_ID")
ADMIN_ID = os.environ.get("ADMIN_ID")  # your telegram numeric ID

app = Flask(__name__)

# store banned usernames (memory-based)
banned_users = set()


# ----------------------
# Helper: Send message
# ----------------------
def send_message(chat_id, text):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    data = {"chat_id": chat_id, "text": text, "parse_mode": "HTML"}
    requests.post(url, data=data)


# ----------------------
# Helper: Send logs
# ----------------------
def send_log(text):
    send_message(LOG_CHANNEL_ID, text)


# ----------------------
# BAN COMMAND
# ----------------------
def command_ban(username):
    username = username.replace("@", "")
    banned_users.add(username)
    send_log(f"❌ BANNED: @{username}")


# ----------------------
# UNBAN COMMAND
# ----------------------
def command_unban(username):
    username = username.replace("@", "")
    if username in banned_users:
        banned_users.remove(username)
        send_log(f"♻️ UNBANNED: @{username}")
        return True
    return False


# ----------------------
# MAIN WEBHOOK ENDPOINT
# ----------------------
@app.route("/", methods=["POST"])
def webhook():
    data = request.get_json()

    if "message" not in data:
        return "OK"

    message = data["message"]

    # Prevent errors
    text = message.get("text", "")
    sender = message.get("from", {})
    username = sender.get("username", None)
    user_id = sender.get("id", "")

    # Ignore /start so it does NOT forward to channel
    if text.startswith("/start"):
        send_message(user_id, "Welcome! Send your confession anonymously.")
        return "OK"

    # ----------------------
    # ADMIN COMMANDS
    # ----------------------
    if str(user_id) == str(ADMIN_ID):  # admin only
        if text.startswith("/ban "):
            target = text.split(" ", 1)[1]
            command_ban(target)
            send_message(user_id, f"User {target} has been banned.")
            return "OK"

        if text.startswith("/unban "):
            target = text.split(" ", 1)[1]
            if command_unban(target):
                send_message(user_id, f"User {target} has been unbanned.")
            else:
                send_message(user_id, f"User {target} is not banned.")
            return "OK"

    # ----------------------
    # CHECK BANNED USER
    # ----------------------
    if username and username in banned_users:
        send_log(f"⚠️ Blocked message from banned @{username}")
        return "OK"

    # ----------------------
    # FORWARD MESSAGE TO PUBLIC CHANNEL
    # ----------------------
    if text:
        clean_text = text.replace("gigolo", "").strip()  # remove unwanted text
        send_message(PUBLIC_CHANNEL_ID, clean_text)

        # Send log with username (no ID)
        if username:
            send_log(f"📨 @{username}: {clean_text}")
        else:
            send_log(f"📨 [no username]: {clean_text}")

    return "OK"


# ----------------------
# BASIC ROOT TEST ROUTE
# ----------------------
@app.route("/")
def home():
    return "Bot is running!"


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
