# ICDS Final Project - Chat System Documentation

## Project Overview

This is a **multi-user chat system** built in Python that allows users to connect to a central server, chat with other users, search chat history, retrieve Shakespeare sonnets, and interact with a chatbot. The system features both a GUI client and command-line interfaces.

**Key Features:**
- Multi-user chat with group conversations
- Chat history indexing and search functionality
- Shakespeare sonnet retrieval system
- NLP-powered sentiment analysis (emotion detection)
- Image generation via AI
- Chatbot integration (3po)
- Real-time message synchronization

---

## System Architecture

### Components Overview

```
┌─────────────────────────────────────────┐
│         Chat Server (chat_server.py)    │
│  - Manages connections & group chats    │
│  - Handles message routing              │
│  - Maintains chat indices               │
│  - Manages sonnet retrieval             │
└─────────────────────────────────────────┘
           ▲           ▲           ▲
           │           │           │
    ┌──────┴──┐  ┌────┴─────┐  ┌─┴──────────┐
    │ Client 1 │  │ Client 2 │  │ Chatbot(3po)│
    │(GUI.py)  │  │(GUI.py)  │  │(bot_runner) │
    └──────────┘  └──────────┘  └─────────────┘
```

---

## Core Modules

### 1. **chat_server.py** - Main Server
Handles all server-side operations and client management.

#### Class: `Server`
**Responsibilities:**
- Accept new client connections
- Manage client login/logout
- Route messages between clients
- Maintain group chat information
- Index chat messages for searching
- Serve Shakespeare sonnets
- Integrate with chatbot

**Key Methods:**
- `__init__()` - Initialize server socket and data structures
- `new_client(sock)` - Register a new incoming connection
- `login(sock)` - Handle user authentication
- `logout(sock)` - Handle user disconnection
- `handle_msg(from_sock)` - Main message dispatcher
- `run()` - Server main loop

**Server Operations:**

| Action | Description |
|--------|-------------|
| `login` | Authenticate user and register in group |
| `connect` | Connect user to another user for chatting |
| `exchange` | Route message between connected users |
| `disconnect` | Disconnect from chat group |
| `list` | Get all online users and groups |
| `search` | Search chat history |
| `poem` | Retrieve a Shakespeare sonnet |
| `time` | Get current system time |

**Data Structures:**
```python
self.new_clients          # List of unregistered sockets
self.logged_name2sock     # {username: socket} mapping
self.logged_sock2name     # {socket: username} mapping
self.all_sockets          # All active sockets
self.group                # Group management object
self.indices              # {username: Index} for chat history
self.sonnet               # PIndex for poem retrieval
self._bot_reply_targets   # {bot_name: [group_members]} for @chatbot group routing
```

---

### 2. **chat_group.py** - Group Management
Manages user groups and chat connections.

#### Class: `Group`
**State Constants:**
- `S_ALONE = 0` - User not in a chat group
- `S_TALKING = 1` - User actively chatting

**Key Methods:**
- `join(name)` - User joins system
- `leave(name)` - User leaves system completely
- `connect(me, peer)` - Create/join chat group
- `disconnect(me)` - Leave chat group but stay online
- `find_group(name)` - Find which group user belongs to
- `list_me(me)` - List all users in same group
- `list_all()` - List all users and groups

**Group Logic:**
- When two users connect, either:
  1. One joins existing group
  2. Both join existing group
  3. New group is created (typical case)
- When user disconnects, group is updated
- When last member leaves, group is deleted

**Example:**
```
Initial: User A (alone), User B (alone)
After A connects to B: Group 1 = [A, B]
After C connects to A: Group 1 = [A, B, C]
After A disconnects: Group 1 = [B, C]
```

---

### 3. **client_state_machine.py** - Client Logic
Implements client state machine with event handling.

#### Class: `ClientSM`
**States:**
- `S_OFFLINE = 0` - Not connected
- `S_LOGGEDIN = 2` - Connected but not chatting
- `S_CHATTING = 3` - In active chat

**Key Methods:**
- `proc(my_msg, peer_msg)` - Main event processor
- `connect_to(peer)` - Initiate connection
- `disconnect()` - Leave chat group
- `set_state(state)` - Change state
- `set_myname(name)` - Set username

**Commands in S_LOGGEDIN state:**

| Command | Action |
|---------|--------|
| `q` | Quit system |
| `time` | Show current time |
| `who` | List all users |
| `c <name>` | Connect to user |
| `? <term>` | Search chat history |
| `p <#>` | Get sonnet number |
| `@picture <desc>` | Generate image (AI) |
| `@keywords` | Extract keywords from chat |
| `@summary` | Summarize chat history |
| `@emotion <text>` | Detect emotion in text |
| `@personality <desc>` | Set chatbot personality |

**Commands in S_CHATTING state:**
- `c <name>` - Add user to group chat
- Regular text - Send message to group
- `bye` - Leave chat
- Special commands: `@picture`, `@keywords`, `@summary`, `@emotion`, `@personality`

**NLP Features:**
- **Emotion Detection** (`@emotion`): Uses Ollama with phi3:mini model
- **Keyword Extraction** (`@keywords`): YAKE library
- **Summary** (`@summary`): Sumy library with NLTK
- **Image Generation** (`@picture`): Pollinations.ai API

---

### 4. **GUI.py** - User Interface
Tkinter-based graphical interface for chat.

#### Class: `GUI`
**Windows:**
1. **Login Window** - Username entry
2. **Chat Window** - Main chat interface

**Features:**
- Real-time message display
- Image rendering in chat
- Emoji quick buttons (😀 🔥 👍)
- Chatbot quick access (🤖 button)
- Message input field
- Scrollable message history

**Key Methods:**
- `login()` - Display login window
- `goAhead(name)` - Process login
- `layout(name)` - Initialize chat window
- `sendButton(msg)` - Queue message to send
- `proc()` - Message receive/display loop
- `_fetch_and_insert_image(url)` - Download and display image
- `_detect_and_insert_emotion(text)` - Detect and display emotion
- `_detect_and_send_emotion(text)` - Detect emotion and broadcast

**Special Message Handlers:**
- `__IMAGE__:` prefix - Image URLs
- `__EMOTION__:` prefix - Emotion detection request
- `__EMOTION_CHAT__:` prefix - Emotion detection in group chat

---

### 5. **indexer.py** - Chat History & Poem Search

#### Class: `Index`
Full-text search index for chat messages.

**Methods:**
- `add_msg(m)` - Add message to history
- `add_msg_and_index(m)` - Add and index message
- `indexing(m, l)` - Index message words
- `search(term)` - Search for term in messages

**Data Structure:**
```python
self.msgs       # List of messages
self.index      # {word: [line_numbers]} inverted index
self.total_msgs # Total messages stored
self.total_words # Total words indexed
```

#### Class: `PIndex` (extends Index)
Specialized index for Shakespeare sonnets.

**Methods:**
- `load_poems()` - Load all sonnets from file
- `get_poem(p)` - Retrieve sonnet by number (p)
- Inherited search functionality

**Sonnet Format:**
- File: `AllSonnets.txt`
- Lookup table: `roman.txt.pk` (Roman numeral conversion)
- Indexing: Sonnets marked with "I.", "II.", "III.", etc.

---

### 6. **chat_utils.py** - Utility Functions

**Constants:**
```python
CHAT_IP         # Server IP address
BOT_NAME        # Bot username ("3po")
CHAT_PORT       # Port 1112
SERVER          # (CHAT_IP, CHAT_PORT) tuple
SIZE_SPEC       # Message size header (5 digits)
```

**Functions:**
- `mysend(s, msg)` - Send message with size header
- `myrecv(s)` - Receive message with size parsing
- `text_proc(text, user)` - Add timestamp and user info
- `print_state(state)` - Print current state

**Message Protocol:**
```
[5-digit size][JSON message]
Example: "00042{"action":"login","name":"alice"}"
```

---

## How It Works

### Connection Flow

```
1. Client starts GUI.py
   ├─ Login window appears
   ├─ User enters username
   └─ Sends login message to server

2. Server processes login
   ├─ Check for duplicate users
   ├─ Load user's chat index
   ├─ Add to logged_name2sock mapping
   └─ Send login confirmation

3. Client updates state to S_LOGGEDIN
   ├─ Chat window appears
   └─ Display command menu

4. User initiates chat (e.g., "c alice")
   ├─ Client sends connect request
   ├─ Server validates peer
   ├─ Creates/updates group
   └─ Notifies both users

5. Messages exchanged
   ├─ User types message
   ├─ Client sends to server
   ├─ Server routes to group members
   └─ All receive and display

6. Disconnect
   ├─ User sends disconnect
   ├─ Server updates group
   └─ Users return to S_LOGGEDIN
```

### Message Flow

```
Client A                    Server                  Client B
   │                           │                        │
   ├────── exchange msg ───────>│                        │
   │                           ├─── add to index       │
   │                           │                        │
   │                           ├──── route to B ───────>│
   │                           │                        ├─ display
   │                           │                        │
   │                           │<──── response ────────│
   │<────── display ───────────│                        │
```

---

## Running the System

### Start Server
```bash
python chat_server.py
```
- Listens on `localhost:1112` (or network IP)
- Optionally launches bot (bot_runner.py)

### Start Client
```bash
python GUI.py
```
- Opens login window
- Enter username
- Chat interface appears
- Enter commands or chat messages

### Command-Line Clients (Alternative)
```bash
python chat_cmdl_client.py   # Simple command-line client
python chat_bot_client.py    # Chatbot client
```

---

## Data Files

| File | Purpose |
|------|---------|
| `AllSonnets.txt` | Shakespeare sonnets database |
| `roman.txt.pk` | Pickled Roman numeral mapping |
| `{username}.idx` | Pickled chat index per user |
| `{prefix}.idx` | Intermediate index files (3po.idx, aa.idx, bb.idx) |

---

## Configuration

**Server Address** (in `chat_utils.py`):
```python
CHAT_IP = socket.gethostbyname(socket.gethostname())
CHAT_PORT = 1112
```

**Bot Name**:
```python
BOT_NAME = "3po"
```

**Message Protocol**:
```python
SIZE_SPEC = 5  # 5-digit message size header
```

---

## Special Features

### 1. Chatbot Integration (3po)
- Launched automatically by server
- Responds to `@chatbot` mentions
- Routes messages when not in same group via `_bot_reply_targets` on the server
- Maintains full conversation context (message history sent on every call)
- Personality can be changed mid-conversation with `@personality <description>`
- Personality resets to default on disconnect

### 2. NLP Features
Requires: `pip install yake sumy nltk`

- **Emotion Detection**: Uses Ollama (http://localhost:11434)
- **Keywords**: YAKE algorithm
- **Summary**: Sumy with NLTK

### 3. Image Generation
- Uses `Pollinations.ai` API
- Format: `@picture <description>`
- Generated image URL embedded in chat

### 4. Search
- Full-text search of personal chat history
- Word-level indexing
- Returns matching messages with line numbers

---

## Error Handling

### Server-Side
- **Duplicate Login**: Prevent same user from multiple connections
- **Invalid User**: Check if peer exists before connecting
- **Unexpected Disconnect**: Cleanup and logout user
- **Socket Errors**: Remove from all lists and close

### Client-Side
- **Connection Failed**: Display error message
- **NLP Unavailable**: Fallback message with pip install instruction
- **Image Fetch Failed**: Display error in chat
- **Emotion Detection**: Timeout protection (60 seconds)

---

## Example Usage Scenarios

### Scenario 1: Simple Chat
```
User1: username = "alice"
User2: username = "bob"

alice> who
       Shows bob online

alice> c bob
       Connect to bob

alice> Hello bob!

bob (receives): alice: Hello bob!
bob> Hi there!

alice (receives): bob: Hi there!

alice> bye
       Disconnect
```

### Scenario 2: Multi-User Group Chat
```
alice> c bob          # Connect to bob
bob (joins)
alice> c charlie      # Add charlie
charlie (joins)

# Now all three can chat together
alice> Hello everyone!
bob: Hi alice!
charlie: Hey all!
```

### Scenario 3: Using Special Features
```
# Get current time
user> time
     Shows: "06.05.26,19:56"

# Search history
user> ? love
     Returns: messages containing "love"

# Get sonnet
user> p 18
     Shows: Shakespeare sonnet 18

# Generate image
user> @picture beautiful sunset
     Generates and displays image

# Keywords from chat
user> @keywords
     Shows: extracted keywords from conversation
```

---

## Key Algorithms

### Group Management (Group.connect)
```python
When A connects to B:
1. Check if A in group → Add B to A's group
2. Else if B in group → Add A to B's group
3. Else → Create new group with [A, B]
```

### Message Indexing
```python
1. Split message into words
2. For each word:
   - Add to index: word → [line_numbers]
3. Store full message for retrieval
```

### Emotion Detection
```python
1. Send text to Ollama API
2. phi3:mini classifies as: positive/neutral/negative
3. Display result to user
```

---

## Performance Considerations

### Message Size
- 5-digit header: supports messages up to 99,999 characters
- Typical chat messages: <1KB

### Indexing
- Linear time: O(n) where n = number of words
- Search: O(1) dictionary lookup + O(k) where k = occurrences

### Memory
- Per user: Chat history + inverted index
- Scales with conversation length

### Network
- Non-blocking sockets with select()
- Handles multiple clients efficiently
- Bot runs in separate daemon thread

---

## Limitations & Future Improvements

### Current Limitations
1. **Single-threaded server** - Could use async/await
2. **No encryption** - Messages sent in plain text
3. **No persistence** - Indices deleted on logout
4. **Limited NLP** - Requires local Ollama setup
5. **No file transfer** - Only text and images

### Potential Improvements
1. Database storage (SQLite/PostgreSQL)
2. SSL/TLS encryption
3. Private messages
4. User authentication with passwords
5. Message timestamps
6. Online/offline presence indicators
7. Typing indicators
8. Message reactions/emojis
9. Admin controls
10. Rate limiting

---

## Technical Stack

| Component | Technology |
|-----------|-----------|
| **Language** | Python 3 |
| **GUI** | Tkinter |
| **Networking** | Socket (TCP), Select |
| **Data Format** | JSON |
| **Persistence** | Pickle |
| **NLP** | YAKE, Sumy, NLTK |
| **AI Services** | Ollama (local), Pollinations.ai |
| **Images** | PIL/Pillow |

---

## File Structure

```
ICDS Final Project/
├── chat_server.py          # Server implementation
├── chat_group.py           # Group management
├── client_state_machine.py # Client state logic
├── chat_utils.py           # Common utilities
├── chat_client_class.py    # Client wrapper
├── chat_cmdl_client.py     # CLI client
├── chat_bot_client.py      # Bot client
├── GUI.py                  # GUI client
├── bot_runner.py           # Bot launcher
├── indexer.py              # Search indexing
├── nlp_tools.py            # NLP functions
├── AllSonnets.txt          # Sonnet database
├── roman.txt.pk            # Roman numeral mapping
├── demo/                   # Demo scripts
│   ├── client_demo.py
│   ├── server_demo.py
│   └── ...
└── .git/                   # Version control
```

---

## Testing

### Manual Testing
```bash
# Terminal 1: Start server
python chat_server.py

# Terminal 2: Start client 1
python GUI.py

# Terminal 3: Start client 2
python GUI.py

# Test features:
# - Login both users
# - Connect users
# - Send messages
# - Test commands (who, time, p 18, etc.)
# - Disconnect
# - Logout
```

### Demo Scripts
```bash
python demo/server_demo.py
python demo/client_demo.py
python demo/json-demo.py
```

---

## License & Attribution

**Author**: zhengzhang (initial), lucas (final project)
**Course**: ICDS Final Project
**Date**: 2026

---

## Troubleshooting

### Issue: "Connection refused"
**Solution**: Ensure server is running on correct IP/port

### Issue: "NLP tools not available"
**Solution**: `pip install yake sumy nltk`

### Issue: "Emotion detection timeout"
**Solution**: Ensure Ollama is running: `ollama serve`

### Issue: "Image generation fails"
**Solution**: Check internet connection and Pollinations.ai availability

### Issue: "Module not found"
**Solution**: Install dependencies: `pip install pillow`

---

## Contact & Support

For issues or questions, refer to the NYU-SH Chat System Spec (included in project).

---

**Documentation Last Updated**: 2026-05-10
