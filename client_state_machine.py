"""
Created on Sun Apr  5 00:00:32 2015

@author: zhengzhang
"""
from chat_utils import *
import json
import urllib.parse
import urllib.request

try:
    from nlp_tools import extract_keywords_yake, summarize_with_sumy
    _NLP_AVAILABLE = True
except Exception:
    _NLP_AVAILABLE = False


def _detect_emotion(text):
    payload = json.dumps({
        "model": "phi3:mini",
        "messages": [
            {"role": "system", "content":
                "You are an emotion classifier. Classify the emotion of the text as exactly one of: positive, neutral, or negative. Reply with that single word only."},
            {"role": "user", "content": text}
        ],
        "stream": False,
    }).encode()
    req = urllib.request.Request(
        "http://localhost:11434/api/chat",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        data = json.loads(resp.read().decode())
    reply = data["message"]["content"].strip().lower()
    for word in ("positive", "neutral", "negative"):
        if word in reply:
            return word
    return reply


def _nlp_error():
    return "NLP tools not available. Run: pip install yake sumy nltk\n"

def _run_keywords(history):
    if not history:
        return "No chat history yet.\n"
    kws = extract_keywords_yake(history)
    return "Keywords: " + (", ".join(kws) if kws else "none found") + "\n"

def _run_summary(history):
    if not history:
        return "No chat history yet.\n"
    sentences = summarize_with_sumy(history)
    return "Summary: " + (" ".join(sentences) if sentences else "not enough text") + "\n"


class ClientSM:
    def __init__(self, s):
        self.state = S_OFFLINE
        self.peer = ''
        self.me = ''
        self.out_msg = ''
        self.s = s
        self.chat_history = []

    def set_state(self, state):
        self.state = state

    def get_state(self):
        return self.state

    def set_myname(self, name):
        self.me = name

    def connect_to(self, peer):
        msg = json.dumps({"action": "connect", "target": peer})
        mysend(self.s, msg)
        response = json.loads(myrecv(self.s))
        if response["status"] == "success":
            self.peer = peer
            self.out_msg += 'You are connected with ' + self.peer + '\n'
            return (True)
        elif response["status"] == "busy":
            self.out_msg += 'User is busy. Please try again later\n'
        elif response["status"] == "self":
            self.out_msg += 'Cannot talk to yourself (sick)\n'
        else:
            self.out_msg += 'User is not online, try again later\n'
        return(False)

    def disconnect(self):
        msg = json.dumps({"action": "disconnect"})
        mysend(self.s, msg)
        self.out_msg += 'You are disconnected from ' + self.peer + '\n'
        self.peer = ''
        self.chat_history = []

    def _add_to_history(self, text):
        if text and not text.startswith('__IMAGE__:') and not text.startswith('@') and text != 'bye':
            self.chat_history.append(text)

    def proc(self, my_msg, peer_msg):
        self.out_msg = ''
# ==============================================================================
# Once logged in, do a few things: get peer listing, connect, search
# And, of course, if you are so bored, just go
# This is event handling instate "S_LOGGEDIN"
# ==============================================================================
        if self.state == S_LOGGEDIN:
            if len(my_msg) > 0:

                if my_msg == 'q':
                    self.out_msg += 'See you next time!\n'
                    self.state = S_OFFLINE

                elif my_msg == 'time':
                    mysend(self.s, json.dumps({"action": "time"}))
                    time_in = json.loads(myrecv(self.s))["results"]
                    self.out_msg += "Time is: " + time_in

                elif my_msg == 'who':
                    mysend(self.s, json.dumps({"action": "list"}))
                    logged_in = json.loads(myrecv(self.s))["results"]
                    self.out_msg += 'Here are all the users in the system:\n'
                    self.out_msg += logged_in

                elif my_msg[0] == 'c':
                    peer = my_msg[1:]
                    peer = peer.strip()
                    if self.connect_to(peer) == True:
                        self.state = S_CHATTING
                        self.out_msg += 'Connect to ' + peer + '. Chat away!\n\n'
                        self.out_msg += '-----------------------------------\n'
                    else:
                        self.out_msg += 'Connection unsuccessful\n'

                elif my_msg[0] == '?':
                    term = my_msg[1:].strip()
                    mysend(self.s, json.dumps(
                        {"action": "search", "target": term}))
                    search_rslt = json.loads(myrecv(self.s))["results"].strip()
                    if (len(search_rslt)) > 0:
                        self.out_msg += search_rslt + '\n\n'
                    else:
                        self.out_msg += '\'' + term + '\'' + ' not found\n\n'

                elif my_msg[0] == 'p' and my_msg[1:].strip().isdigit():
                    poem_idx = my_msg[1:].strip()
                    mysend(self.s, json.dumps(
                        {"action": "poem", "target": poem_idx}))
                    poem = json.loads(myrecv(self.s))["results"]
                    if (len(poem) > 0):
                        self.out_msg += str(poem) + '\n\n'
                    else:
                        self.out_msg += 'Sonnet ' + poem_idx + ' not found\n\n'

                elif my_msg.startswith('@picture '):
                    description = my_msg[9:].strip()
                    if description:
                        encoded = urllib.parse.quote(description)
                        image_url = f"https://image.pollinations.ai/prompt/{encoded}"
                        self.out_msg += f"🖼️ {description}\n__IMAGE__:{image_url}\n"

                elif my_msg == '@keywords':
                    if not _NLP_AVAILABLE:
                        self.out_msg += _nlp_error()
                    else:
                        self.out_msg += _run_keywords(self.chat_history)

                elif my_msg == '@summary':
                    if not _NLP_AVAILABLE:
                        self.out_msg += _nlp_error()
                    else:
                        self.out_msg += _run_summary(self.chat_history)

                elif my_msg.startswith('@emotion '):
                    text = my_msg[9:].strip()
                    if text:
                        self.out_msg += f"__EMOTION__:{text}\n"

                else:
                    self.out_msg += menu

            if len(peer_msg) > 0:
                try:
                    peer_msg = json.loads(peer_msg)
                except Exception as err:
                    self.out_msg += " json.loads failed " + str(err)
                    return self.out_msg

                if peer_msg["action"] == "connect":
                    self.peer = peer_msg["from"]
                    self.state = S_CHATTING
                    self.out_msg += self.peer + " joined the chat\n"
                    self.out_msg += '-----------------------------------\n'

# ==============================================================================
# Start chatting, 'bye' for quit
# This is event handling instate "S_CHATTING"
# ==============================================================================
        elif self.state == S_CHATTING:
            if len(my_msg) > 0:
                if my_msg.startswith('c ') and len(my_msg) > 2:
                    peer = my_msg[2:].strip()
                    if self.connect_to(peer):
                        self.out_msg += 'Added ' + peer + ' to the chat!\n'
                        self.out_msg += '-----------------------------------\n'
                    else:
                        self.out_msg += 'Could not add ' + peer + ' to the chat\n'

                elif my_msg.startswith('@picture '):
                    description = my_msg[9:].strip()
                    if description:
                        encoded = urllib.parse.quote(description)
                        image_url = f"https://image.pollinations.ai/prompt/{encoded}"
                        self.out_msg += f"[{self.me}](me): 🖼️ {description}\n__IMAGE__:{image_url}\n"
                        mysend(self.s, json.dumps(
                            {"action": "exchange", "from": "[" + self.me + "]", "message": f"__IMAGE__:{image_url}"}))

                elif my_msg == '@keywords':
                    if not _NLP_AVAILABLE:
                        self.out_msg += _nlp_error()
                    else:
                        result = _run_keywords(self.chat_history)
                        self.out_msg += f"[{self.me}](me): {result}"
                        mysend(self.s, json.dumps(
                            {"action": "exchange", "from": "[" + self.me + "]", "message": result}))

                elif my_msg == '@summary':
                    if not _NLP_AVAILABLE:
                        self.out_msg += _nlp_error()
                    else:
                        result = _run_summary(self.chat_history)
                        self.out_msg += f"[{self.me}](me): {result}"
                        mysend(self.s, json.dumps(
                            {"action": "exchange", "from": "[" + self.me + "]", "message": result}))

                elif my_msg.startswith('@emotion '):
                    text = my_msg[9:].strip()
                    if text:
                        self.out_msg += f"[{self.me}](me): 🤔 detecting emotion...\n"
                        mysend(self.s, json.dumps(
                            {"action": "exchange", "from": "[" + self.me + "]", "message": "🤔 detecting emotion..."}))
                        self.out_msg += f"__EMOTION_CHAT__:{text}\n"

                else:
                    self._add_to_history(my_msg)
                    self.out_msg += "[" + self.me + "](me): " + my_msg + "\n"
                    mysend(self.s, json.dumps(
                        {"action": "exchange", "from": "[" + self.me + "]", "message": my_msg}))

                    if my_msg == 'bye':
                        self.disconnect()
                        self.state = S_LOGGEDIN
                        self.peer = ''

            if len(peer_msg) > 0:
                peer_msg = json.loads(peer_msg)

                if peer_msg["action"] == "exchange":
                    content = peer_msg["message"]
                    if content.startswith("__IMAGE__:"):
                        self.out_msg += peer_msg["from"] + ": 🖼️ image\n" + content + "\n"
                    else:
                        self._add_to_history(content)
                        self.out_msg += peer_msg["from"] + ": " + content + "\n"
                        if content == 'bye':
                            self.peer = ''
                            self.out_msg += peer_msg["from"] + " left the chat\n"

                elif peer_msg["action"] == "disconnect":
                    self.out_msg += "Your peer disconnected.\n"
                    self.state = S_LOGGEDIN
                    self.peer = ''
                elif peer_msg["action"] == "connect":
                    self.peer = peer_msg["from"]
                    self.out_msg += "(" + self.peer + " joined)\n"

            if self.state == S_LOGGEDIN:
                self.out_msg += menu
# ==============================================================================
# invalid state
# ==============================================================================
        else:
            self.out_msg += 'How did you wind up here??\n'
            print_state(self.state)

        return self.out_msg
