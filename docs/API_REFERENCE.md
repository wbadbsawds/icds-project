# API Reference - ICDS Chat System

## Server API (chat_server.py)

### Class: Server

```python
class Server:
    def __init__(self)
    def new_client(self, sock: socket) -> None
    def login(self, sock: socket) -> None
    def logout(self, sock: socket) -> None
    def handle_msg(self, from_sock: socket) -> None
    def run(self) -> None
```

#### Methods

##### `__init__()`
Initializes the server with socket binding and data structures.

**Returns**: None

**Initializes**:
- TCP server socket on `SERVER` address
- `new_clients`: List of unregistered sockets
- `logged_name2sock`: Dict mapping usernames to sockets
- `logged_sock2name`: Dict mapping sockets to usernames
- `all_sockets`: All active sockets
- `group`: Group management object
- `indices`: Chat indices per user
- `sonnet`: Poem index (PIndex)

---

##### `new_client(sock)`
Register a new incoming connection.

**Parameters**:
- `sock` (socket): Client socket

**Returns**: None

**Side Effects**:
- Adds socket to `new_clients`
- Adds socket to `all_sockets`
- Sets socket to non-blocking mode

---

##### `login(sock)`
Handle user login authentication.

**Parameters**:
- `sock` (socket): Client socket

**Returns**: None

**Protocol**:
```json
Receives: {"action": "login", "name": "username"}
Sends: {"action": "login", "status": "ok|duplicate"}
```

**Validation**:
- Check for duplicate username
- Load or create chat index
- Add to group

**Errors**:
- Duplicate user → Status: "duplicate"
- Invalid action → Error printed

---

##### `logout(sock)`
Handle user disconnection.

**Parameters**:
- `sock` (socket): Client socket to disconnect

**Returns**: None

**Operations**:
- Save chat index to file
- Remove from all tracking dicts
- Remove from group
- Close socket

---

##### `handle_msg(from_sock)`
Main message dispatcher. Routes messages based on action.

**Parameters**:
- `from_sock` (socket): Sender socket

**Returns**: None

**Supported Actions**:

**1. connect**
```json
Receives: {"action": "connect", "target": "peer_name"}
Sends: {"action": "connect", "status": "success|self|no-user"}
```
- Creates/updates group
- Notifies all group members

**2. exchange**
```json
Receives: {"action": "exchange", "from": "name", "message": "text"}
```
- Routes to group members
- Indexes message
- Handles @chatbot mentions

**3. disconnect**
```json
Receives: {"action": "disconnect"}
```
- Removes user from group
- Notifies remaining members

**4. list**
```json
Receives: {"action": "list"}
Sends: {"action": "list", "results": "user_list"}
```
- Returns all users and groups

**5. search**
```json
Receives: {"action": "search", "target": "term"}
Sends: {"action": "search", "results": "matches"}
```
- Searches user's chat history

**6. poem**
```json
Receives: {"action": "poem", "target": "number"}
Sends: {"action": "poem", "results": "poem_text"}
```
- Returns Shakespeare sonnet

**7. time**
```json
Receives: {"action": "time"}
Sends: {"action": "time", "results": "DD.MM.YY,HH:MM"}
```
- Returns current time

---

##### `run()`
Main server loop. Runs indefinitely.

**Returns**: None

**Loop**:
1. Wait for socket activity (select)
2. Check logged-in clients for messages
3. Check new clients for login
4. Check server for new connections

**Runs**: Forever (until KeyboardInterrupt)

---

## Client State Machine API (client_state_machine.py)

### Class: ClientSM

```python
class ClientSM:
    def __init__(self, s: socket)
    def set_state(self, state: int) -> None
    def get_state(self) -> int
    def set_myname(self, name: str) -> None
    def connect_to(self, peer: str) -> bool
    def disconnect(self) -> None
    def proc(self, my_msg: str, peer_msg: str) -> str
```

#### Methods

##### `__init__(s)`
Initialize client state machine.

**Parameters**:
- `s` (socket): Socket to server

**Initializes**:
- State: S_OFFLINE
- Username: empty
- Chat history: empty list
- Message buffers

---

##### `set_state(state)`
Change client state.

**Parameters**:
- `state` (int): New state (S_OFFLINE, S_LOGGEDIN, S_CHATTING)

**Returns**: None

---

##### `get_state()`
Get current client state.

**Returns**: int (S_OFFLINE | S_LOGGEDIN | S_CHATTING)

---

##### `set_myname(name)`
Set client username.

**Parameters**:
- `name` (str): Username

**Returns**: None

---

##### `connect_to(peer)`
Initiate connection to peer.

**Parameters**:
- `peer` (str): Target username

**Returns**: bool (True if successful)

**Protocol**:
```
Send: {"action": "connect", "target": peer}
Recv: {"action": "connect", "status": ...}
```

**Status Codes**:
- `success` → Added to group
- `self` → Cannot chat with self
- `busy` → User offline/unavailable
- `no-user` → User doesn't exist

---

##### `disconnect()`
Leave chat group but stay online.

**Returns**: None

**Protocol**:
```
Send: {"action": "disconnect"}
```

**Side Effects**:
- Clear chat history
- Return to S_LOGGEDIN state

---

##### `proc(my_msg, peer_msg)`
Main event processor. Handle user input and peer messages.

**Parameters**:
- `my_msg` (str): User input
- `peer_msg` (str): Message from peer

**Returns**: str (Output to display)

**States and Commands**:

###### S_LOGGEDIN state:

| Command | Action |
|---------|--------|
| `q` | Quit system |
| `time` | Get server time |
| `who` | List all users |
| `c <name>` | Connect to user |
| `? <term>` | Search chat history |
| `p <#>` | Get sonnet |
| `@picture <desc>` | Generate image |
| `@keywords` | Extract keywords |
| `@summary` | Summarize chat |
| `@emotion <text>` | Detect emotion |

###### S_CHATTING state:

| Command | Action |
|---------|--------|
| Regular text | Send to group |
| `bye` | Leave chat |
| `c <name>` | Add user to group |
| `@picture <desc>` | Generate and share image |
| `@keywords` | Share keyword analysis |
| `@summary` | Share summary |
| `@emotion <text>` | Detect and share emotion |
| `@personality <desc>` | Update bot's system prompt (active session only) |

---

## Bot Runner API (bot_runner.py)

### Function: `_set_personality(user_msg, bot, name, s)`

Detect and apply a `@personality` command from a chat message.

**Parameters**:
- `user_msg` (str): Raw message received
- `bot` (_DirectBot): Bot instance whose system prompt will be updated
- `name` (str): Bot's username
- `s` (socket): Bot's server socket

**Returns**: bool (True if `@personality` was found and applied, False otherwise)

**Behavior**:
- Searches `user_msg` for `@personality <description>` (case-insensitive)
- Replaces `bot.messages[0]` (the system message) with the new personality
- Sends a confirmation exchange message back to the chat
- Personality resets to `system_snapshot` on disconnect

**Example**:
```
@personality you are a sarcastic chef
→ Bot replies: "Personality updated: you are a sarcastic chef"
→ All subsequent responses use the new system prompt
```

---

## Group Management API (chat_group.py)

### Class: Group

```python
class Group:
    def __init__(self)
    def join(self, name: str) -> None
    def is_member(self, name: str) -> bool
    def leave(self, name: str) -> None
    def find_group(self, name: str) -> (bool, int)
    def connect(self, me: str, peer: str) -> None
    def disconnect(self, me: str) -> None
    def list_me(self, me: str) -> list
    def list_all(self) -> str
```

#### Methods

##### `__init__()`
Initialize group manager.

**Initializes**:
- `members`: Dict mapping username → state (S_ALONE or S_TALKING)
- `chat_grps`: Dict mapping group_id → [members]
- `grp_ever`: Group counter

---

##### `join(name)`
User enters system.

**Parameters**:
- `name` (str): Username

**Returns**: None

**Side Effects**:
- Adds user with state S_ALONE

---

##### `is_member(name)`
Check if user is online.

**Parameters**:
- `name` (str): Username

**Returns**: bool

---

##### `leave(name)`
User exits system completely.

**Parameters**:
- `name` (str): Username

**Returns**: None

**Side Effects**:
- Disconnects from group
- Removes from members dict

---

##### `find_group(name)`
Find which group user belongs to.

**Parameters**:
- `name` (str): Username

**Returns**: tuple (found: bool, group_key: int)

---

##### `connect(me, peer)`
Connect two users (create or join group).

**Parameters**:
- `me` (str): Initiating user
- `peer` (str): Target user

**Returns**: None

**Logic**:
```
If me in group:
    Add peer to me's group
Else if peer in group:
    Add me to peer's group
Else:
    Create new group with [me, peer]
```

**Side Effects**:
- Creates/updates group
- Sets state to S_TALKING

---

##### `disconnect(me)`
User leaves chat group.

**Parameters**:
- `me` (str): Username

**Returns**: None

**Side Effects**:
- Removes from group
- Sets state to S_ALONE
- Deletes group if empty

---

##### `list_me(me)`
Get all members in user's group.

**Parameters**:
- `me` (str): Username

**Returns**: list (me followed by peers)

**Example**:
```python
group.connect('alice', 'bob')
group.list_me('alice')  # Returns ['alice', 'bob']
```

---

##### `list_all()`
Get all users and groups.

**Returns**: str (formatted list)

**Format**:
```
Users: ----------
{state_dict}
Groups: ---------
{groups_dict}
```

---

## Indexing API (indexer.py)

### Class: Index

```python
class Index:
    def __init__(self, name: str)
    def get_total_words(self) -> int
    def get_msg_size(self) -> int
    def get_msg(self, n: int) -> str
    def add_msg(self, m: str) -> None
    def add_msg_and_index(self, m: str) -> None
    def indexing(self, m: str, l: int) -> None
    def search(self, term: str) -> list
```

#### Methods

##### `__init__(name)`
Initialize chat index.

**Parameters**:
- `name` (str): User identifier

**Initializes**:
- `msgs`: Message list
- `index`: Inverted word index
- Word and message counters

---

##### `add_msg(m)`
Add message without indexing.

**Parameters**:
- `m` (str): Message text

**Returns**: None

---

##### `add_msg_and_index(m)`
Add message and index all words.

**Parameters**:
- `m` (str): Message text

**Returns**: None

**Time**: O(n) where n = word count

---

##### `indexing(m, l)`
Index all words in message.

**Parameters**:
- `m` (str): Message text
- `l` (int): Line number

**Returns**: None

**Updates**: `index` dict with word → [line_numbers]

---

##### `search(term)`
Find all messages containing term.

**Parameters**:
- `term` (str): Search term

**Returns**: list of tuples (line_number, message)

**Example**:
```python
idx.add_msg_and_index("hello world")
idx.search("hello")  # Returns [(0, "hello world")]
```

---

### Class: PIndex(Index)

Poetry index for sonnets.

```python
class PIndex(Index):
    def __init__(self, name: str)
    def load_poems(self) -> None
    def get_poem(self, p: int) -> list
```

#### Methods

##### `__init__(name)`
Initialize poem index.

**Parameters**:
- `name` (str): Poem file path

**Loads**: Roman numeral mapping from `roman.txt.pk`

---

##### `load_poems()`
Load all poems from file.

**Returns**: None

**File Format**: `AllSonnets.txt` with "I.", "II.", etc. markers

---

##### `get_poem(p)`
Retrieve sonnet by number.

**Parameters**:
- `p` (int): Sonnet number (1-154)

**Returns**: list of lines (poem text)

**Example**:
```python
pi = PIndex("AllSonnets.txt")
sonnet_18 = pi.get_poem(18)
```

---

## GUI API (GUI.py)

### Class: GUI

```python
class GUI:
    def __init__(self, send, recv, sm, s)
    def login(self) -> None
    def goAhead(self, name: str) -> None
    def layout(self, name: str) -> None
    def sendButton(self, msg: str) -> None
    def proc(self) -> None
    def run(self) -> None
```

#### Methods

##### `__init__(send, recv, sm, s)`
Initialize GUI.

**Parameters**:
- `send` (callable): Send function
- `recv` (callable): Receive function
- `sm` (ClientSM): State machine
- `s` (socket): Server socket

---

##### `login()`
Display login window.

**Returns**: None

**Creates**: Tkinter Toplevel window with username entry

---

##### `goAhead(name)`
Process login attempt.

**Parameters**:
- `name` (str): Entered username

**Returns**: None

**Protocol**:
```json
Send: {"action": "login", "name": name}
Recv: {"action": "login", "status": "ok|duplicate"}
```

---

##### `layout(name)`
Create main chat window.

**Parameters**:
- `name` (str): Username

**Returns**: None

**Creates**:
- Text display area
- Message input field
- Send button
- Emoji buttons
- Bot button

---

##### `sendButton(msg)`
Queue message to send.

**Parameters**:
- `msg` (str): Message text

**Returns**: None

**Side Effects**:
- Sets `self.my_msg`
- Clears entry field

---

##### `proc()`
Main receive loop.

**Returns**: None

**Loop**:
1. Check for messages from server
2. Process through state machine
3. Handle special messages (__IMAGE__, __EMOTION__)
4. Display in chat window

**Runs**: Forever in daemon thread

---

##### `run()`
Start GUI.

**Returns**: None

**Calls**: `login()` → Tkinter mainloop

---

## Utility Functions (chat_utils.py)

```python
def mysend(s: socket, msg: str) -> None
def myrecv(s: socket) -> str
def text_proc(text: str, user: str) -> str
def print_state(state: int) -> None
```

### mysend(s, msg)
Send message with size header.

**Parameters**:
- `s` (socket): Target socket
- `msg` (str): Message to send

**Returns**: None

**Protocol**:
```
[5-digit size][message]
Size: Zero-padded to 5 digits
```

**Example**:
```python
mysend(sock, '{"action": "login"}')
# Sends: "00023{"action": "login"}"
```

---

### myrecv(s)
Receive message with size parsing.

**Parameters**:
- `s` (socket): Source socket

**Returns**: str (decoded message)

**Process**:
1. Read 5-byte size header
2. Parse as integer
3. Read that many bytes
4. Return as string

---

### text_proc(text, user)
Add timestamp and user to message.

**Parameters**:
- `text` (str): Message content
- `user` (str): Username

**Returns**: str (formatted message)

**Format**: `(DD.MM.YY,HH:MM) user : text`

**Example**:
```python
text_proc("hello", "alice")
# Returns: "(06.05.26,19:56) alice : hello"
```

---

### print_state(state)
Print state name.

**Parameters**:
- `state` (int): State constant

**Returns**: None

**Output**: Prints state name to stdout

---

## NLP Functions (client_state_machine.py)

```python
def _detect_emotion(text: str) -> str
def _run_keywords(history: list) -> str
def _run_summary(history: list) -> str
def _nlp_error() -> str
```

### _detect_emotion(text)
Detect emotion using Ollama.

**Parameters**:
- `text` (str): Text to analyze

**Returns**: str ("positive" | "neutral" | "negative")

**Requirements**:
- Ollama running on localhost:11434
- Model: phi3:mini

---

### _run_keywords(history)
Extract keywords from chat history.

**Parameters**:
- `history` (list): Chat messages

**Returns**: str (comma-separated keywords)

**Requires**: `pip install yake`

---

### _run_summary(history)
Summarize chat history.

**Parameters**:
- `history` (list): Chat messages

**Returns**: str (summary sentences)

**Requires**: `pip install sumy nltk`

---

## Constants (chat_utils.py)

```python
CHAT_IP      # Server IP address (auto-detected)
BOT_NAME     # "3po" (bot username)
CHAT_PORT    # 1112 (TCP port)
SERVER       # (CHAT_IP, CHAT_PORT) tuple
SIZE_SPEC    # 5 (message header size)
CHAT_WAIT    # 0.2 (sleep between polls)

# States
S_OFFLINE    # 0 - Not connected
S_CONNECTED  # 1 - Socket connected
S_LOGGEDIN   # 2 - Authenticated
S_CHATTING   # 3 - In active chat

# Group states
S_ALONE      # 0 - Not in group
S_TALKING    # 1 - In group/chatting
```

---

## JSON Message Formats

### Login
```json
{
  "action": "login",
  "name": "username"
}
```

Response:
```json
{
  "action": "login",
  "status": "ok|duplicate"
}
```

### Connect
```json
{
  "action": "connect",
  "target": "peer_name"
}
```

Response:
```json
{
  "action": "connect",
  "status": "success|self|no-user|busy"
}
```

### Message Exchange
```json
{
  "action": "exchange",
  "from": "username",
  "message": "text"
}
```

### Disconnect
```json
{
  "action": "disconnect"
}
```

### List Users
```json
{
  "action": "list"
}
```

Response:
```json
{
  "action": "list",
  "results": "formatted_user_list"
}
```

### Search
```json
{
  "action": "search",
  "target": "search_term"
}
```

Response:
```json
{
  "action": "search",
  "results": "matching_messages"
}
```

### Get Poem
```json
{
  "action": "poem",
  "target": "sonnet_number"
}
```

Response:
```json
{
  "action": "poem",
  "results": "sonnet_text"
}
```

### Get Time
```json
{
  "action": "time"
}
```

Response:
```json
{
  "action": "time",
  "results": "DD.MM.YY,HH:MM"
}
```

---

## Example Usage

### Server Setup
```python
from chat_server import Server, main

# start_server automatically called
main()
```

### Client Connection
```python
from client_state_machine import ClientSM
from chat_utils import mysend, myrecv
import json

# Connect to server
s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.connect(("localhost", 1112))

# Create state machine
sm = ClientSM(s)

# Login
msg = json.dumps({"action": "login", "name": "alice"})
mysend(s, msg)
response = json.loads(myrecv(s))
if response["status"] == "ok":
    sm.set_state(S_LOGGEDIN)
    sm.set_myname("alice")

# Connect to peer
sm.connect_to("bob")

# Send message
sm.proc("Hello bob!", "")

# Cleanup
s.close()
```

---

**Last Updated**: 2026-05-10
