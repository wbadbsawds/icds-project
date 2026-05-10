import re
import socket
import json
import select
import urllib.request
from chat_utils import *


def _make_bot(name):
    bot = _DirectBot()
    bot.messages = [
        {"role": "system", "content": (
            f"You are {name}, a helpful and friendly AI assistant "
            "participating in a chat system. Keep your responses concise."
        )}
    ]
    return bot


class _DirectBot:
    
    def __init__(self):
        self.messages = []

    def chat(self, message):
        self.messages.append({"role": "user", "content": message})
        payload = json.dumps({
            "model": "phi3:mini",
            "messages": self.messages,
            "stream": False,
        }).encode()
        req = urllib.request.Request(
            "http://localhost:11434/api/chat",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode())
        reply = data["message"]["content"]
        self.messages.append({"role": "assistant", "content": reply})
        return reply


def _set_personality(user_msg, bot, name, s):
    match = re.search(r"@personality\s+(.+)", user_msg, re.IGNORECASE)
    if not match:
        return False
    new_personality = match.group(1).strip()
    bot.messages[0] = {
        "role": "system",
        "content": (
            f"You are {name}, a chatbot in a chat system. "
            f"{new_personality} Keep your responses concise."
        ),
    }
    mysend(s, json.dumps({
        "action": "exchange",
        "from": f"[{name}]",
        "message": f"Personality updated: {new_personality}",
    }))
    return True


def run_bot(name=BOT_NAME):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.connect(SERVER)

    mysend(s, json.dumps({"action": "login", "name": name}))
    response = json.loads(myrecv(s))
    if response["status"] != "ok":
        s.close()
        return

    bot = _make_bot(name)
    system_snapshot = list(bot.messages)

    state = S_LOGGEDIN
    peer_count = 0

    while True:
        read, _, _ = select.select([s], [], [], 0.5)
        if s not in read:
            continue

        try:
            raw = myrecv(s)
        except Exception:
            break

        if not raw:
            break

        try:
            msg = json.loads(raw)
        except json.JSONDecodeError:
            continue

        action = msg.get("action")

        if state == S_LOGGEDIN:
            if action == "connect":
                peer_count = 1
                state = S_CHATTING
            elif action == "exchange":
                # Server forwarded an @chatbot mention from a group we're not in
                user_msg = msg["message"]
                if _set_personality(user_msg, bot, name, s):
                    continue
                clean_msg = re.sub(r"@chatbot", "", user_msg, flags=re.IGNORECASE).strip()
                mysend(s, json.dumps({"action": "exchange", "from": f"[{name}]", "message": "thinking..."}))
                try:
                    reply = bot.chat(clean_msg)
                except Exception:
                    continue
                mysend(s, json.dumps({"action": "exchange", "from": f"[{name}]", "message": reply}))

        elif state == S_CHATTING:
            if action == "connect":
                peer_count += 1

            elif action == "exchange":
                user_msg = msg["message"]

                if user_msg == "bye":
                    peer_count -= 1
                    if peer_count <= 0:
                        state = S_LOGGEDIN
                        peer_count = 0
                        bot.messages = list(system_snapshot)
                    continue

                if _set_personality(user_msg, bot, name, s):
                    continue

                in_group = peer_count > 1
                if in_group and "@chatbot" not in user_msg.lower():
                    continue

                clean_msg = re.sub(r"@chatbot", "", user_msg, flags=re.IGNORECASE).strip()
                mysend(s, json.dumps({
                    "action": "exchange",
                    "from": f"[{name}]",
                    "message": "thinking...",
                }))
                try:
                    reply = bot.chat(clean_msg)
                except Exception:
                    continue

                mysend(s, json.dumps({
                    "action": "exchange",
                    "from": f"[{name}]",
                    "message": reply,
                }))

            elif action == "disconnect":
                state = S_LOGGEDIN
                peer_count = 0
                bot.messages = list(system_snapshot)

    s.close()


if __name__ == "__main__":
    run_bot()
