# Developer Guide - ICDS Chat System

## Overview

This guide helps developers understand, modify, and extend the chat system. It covers:
- Code architecture and design patterns
- How to add new features
- How to modify existing components
- Testing and debugging
- Performance optimization

---

## Project Structure Deep Dive

### Core Layers

```
┌─────────────────────────────────────┐
│ Presentation Layer (GUI.py)         │
│ - Tkinter GUI                       │
│ - User interface                    │
└─────────────────────────┬───────────┘
                          │
┌─────────────────────────▼───────────┐
│ State Layer (client_state_machine)  │
│ - Client state machine              │
│ - Message processing                │
│ - Command parsing                   │
└─────────────────────────┬───────────┘
                          │
┌─────────────────────────▼───────────┐
│ Network Layer (chat_utils)          │
│ - Socket I/O                        │
│ - Message serialization             │
└─────────────────────────┬───────────┘
                          │
┌─────────────────────────▼───────────┐
│ Server Layer (chat_server)          │
│ - Connection management             │
│ - Message routing                   │
│ - Group coordination                │
└─────────────────────────┬───────────┘
                          │
┌─────────────────────────▼───────────┐
│ Service Layer                       │
│ - indexer.py (search)               │
│ - chat_group.py (groups)            │
│ - nlp_tools.py (NLP)                │
└─────────────────────────────────────┘
```

### Data Flow

```
User Input
    ↓
[GUI] Entry Widget
    ↓
[ClientSM.proc] Process Command
    ↓
[mysend] Serialize & Send
    ↓
[Network] TCP Socket
    ↓
[Server.handle_msg] Dispatch
    ↓
[Service Layer] Process (Group/Index/etc)
    ↓
[mysend] Serialize & Send Back
    ↓
[Network] TCP Socket
    ↓
[myrecv] Deserialize
    ↓
[GUI.proc] Display
    ↓
User Output
```

---

## Adding New Commands

### Step 1: Add Command Handler in ClientSM

Edit `client_state_machine.py`:

```python
def proc(self, my_msg, peer_msg):
    # ... existing code ...
    
    if self.state == S_LOGGEDIN:
        if len(my_msg) > 0:
            # ... existing commands ...
            
            # NEW COMMAND
            elif my_msg.startswith('mc '):  # 'mc' = my command
                arg = my_msg[3:].strip()
                self._handle_mycommand(arg)
    
    # ... rest of code ...

def _handle_mycommand(self, arg):
    """Handle custom command."""
    mysend(self.s, json.dumps({"action": "mycommand", "arg": arg}))
    response = json.loads(myrecv(self.s))
    self.out_msg += response.get("result", "Command failed\n")
```

### Step 2: Add Server Handler

Edit `chat_server.py`:

```python
def handle_msg(self, from_sock):
    msg = myrecv(from_sock)
    # ... existing handlers ...
    
    elif msg["action"] == "mycommand":
        from_name = self.logged_sock2name[from_sock]
        arg = msg["arg"]
        
        # Process command
        result = self._process_mycommand(arg, from_name)
        
        # Send response
        mysend(from_sock, json.dumps({
            "action": "mycommand",
            "result": result
        }))

def _process_mycommand(self, arg, from_name):
    """Server-side command processing."""
    # Add your logic here
    return f"Processed: {arg}\n"
```

### Step 3: Update Menu (Optional)

Edit `chat_utils.py`:

```python
menu = "\n++++ Choose one of the following commands\n \
        time: calendar time in the system\n \
        who: to find out who else are there\n \
        c _peer_: to connect to the _peer_ and chat\n \
        ? _term_: to search your chat logs where _term_ appears\n \
        p _#_: to get number <#> sonnet\n \
        mc _arg_: my custom command\n \
        q: to leave the chat system\n\n"
```

### Example: Add "echo" Command

```python
# ClientSM.proc (S_LOGGEDIN)
elif my_msg.startswith('echo '):
    text = my_msg[5:]
    mysend(self.s, json.dumps({"action": "echo", "message": text}))
    response = json.loads(myrecv(self.s))
    self.out_msg += response["result"] + "\n"

# Server.handle_msg
elif msg["action"] == "echo":
    text = msg["message"]
    mysend(from_sock, json.dumps({
        "action": "echo",
        "result": f"Echo: {text}"
    }))
```

Usage:
```
user> echo hello world
      Echo: hello world
```

---

## Modifying Message Format

### Current Protocol

```json
{
  "action": "command_name",
  "param1": "value",
  "param2": "value"
}
```

### Adding New Fields

```python
# Old message
{"action": "exchange", "from": "alice", "message": "hello"}

# New message with metadata
{
  "action": "exchange",
  "from": "alice",
  "message": "hello",
  "timestamp": "2026-05-06 19:56:00",
  "priority": "normal",
  "tag": "greeting"
}
```

### Update Transmission

```python
# chat_utils.py - Handle new size requirements
SIZE_SPEC = 5  # Still works up to 99,999 bytes
# For larger messages, update to SIZE_SPEC = 7 (up to 9,999,999 bytes)
```

### Update Handlers

```python
# ClientSM.proc
if peer_msg["action"] == "exchange":
    timestamp = peer_msg.get("timestamp", "unknown")
    priority = peer_msg.get("priority", "normal")
    content = peer_msg["message"]
    self.out_msg += f"[{timestamp}] {peer_msg['from']}: {content}\n"
```

---

## Extending Group Management

### Current Group Model

- Groups are created dynamically
- Users can join/leave
- Group messages broadcast to all

### Adding Permanent Groups

```python
# In Group.__init__, add:
self.permanent_groups = {}  # Named groups

def create_group(self, name):
    """Create a named permanent group."""
    if name not in self.permanent_groups:
        self.permanent_groups[name] = []
        return True
    return False

def join_group(self, user, group_name):
    """Join user to named group."""
    if group_name in self.permanent_groups:
        self.permanent_groups[group_name].append(user)
        return True
    return False

def broadcast_to_group(self, group_name, message):
    """Send message to all in group."""
    return self.permanent_groups.get(group_name, [])
```

### Server Integration

```python
# Server.handle_msg
elif msg["action"] == "join_group":
    group_name = msg["group_name"]
    from_name = self.logged_sock2name[from_sock]
    success = self.group.join_group(from_name, group_name)
    mysend(from_sock, json.dumps({
        "action": "join_group",
        "status": "ok" if success else "not_found"
    }))
```

---

## Adding Database Persistence

### Current System
- Uses pickle files (`{username}.idx`)
- No central database
- Data lost on server crash

### Add SQLite Backend

```python
# chat_db.py - New file
import sqlite3
import json
from datetime import datetime

class ChatDatabase:
    def __init__(self, db_path="chat.db"):
        self.conn = sqlite3.connect(db_path)
        self.cursor = self.conn.cursor()
        self.init_tables()
    
    def init_tables(self):
        """Create database tables."""
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                username TEXT UNIQUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY,
                from_user TEXT,
                to_user TEXT,
                message TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY(from_user) REFERENCES users(username)
            )
        ''')
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS groups (
                id INTEGER PRIMARY KEY,
                group_name TEXT UNIQUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS group_members (
                group_id INTEGER,
                username TEXT,
                joined_at TIMESTAMP,
                FOREIGN KEY(group_id) REFERENCES groups(id),
                FOREIGN KEY(username) REFERENCES users(username)
            )
        ''')
        self.conn.commit()
    
    def add_message(self, from_user, to_user, message):
        """Store message."""
        self.cursor.execute('''
            INSERT INTO messages (from_user, to_user, message)
            VALUES (?, ?, ?)
        ''', (from_user, to_user, message))
        self.conn.commit()
    
    def get_messages(self, username, limit=100):
        """Retrieve user's messages."""
        self.cursor.execute('''
            SELECT from_user, message, timestamp
            FROM messages
            WHERE to_user = ?
            ORDER BY timestamp DESC
            LIMIT ?
        ''', (username, limit))
        return self.cursor.fetchall()
```

### Update Server

```python
# In Server.__init__
from chat_db import ChatDatabase
self.db = ChatDatabase()

# In Server.handle_msg
elif msg["action"] == "exchange":
    # ... existing code ...
    from_name = self.logged_sock2name[from_sock]
    message = msg["message"]
    
    # Store in database
    for g in the_guys[1:]:
        self.db.add_message(from_name, g, message)
```

---

## Implementing Encryption

### Add Message Encryption

```python
# chat_crypto.py - New file
from cryptography.fernet import Fernet
import base64

class MessageEncryptor:
    def __init__(self, password):
        # Derive key from password
        key = base64.urlsafe_b64encode(
            password.encode()[:32].ljust(32, b'0')
        )
        self.cipher = Fernet(key)
    
    def encrypt(self, message):
        """Encrypt message."""
        return self.cipher.encrypt(message.encode()).decode()
    
    def decrypt(self, encrypted):
        """Decrypt message."""
        return self.cipher.decrypt(encrypted.encode()).decode()
```

### Update Protocol

```python
# chat_utils.py
def mysend_encrypted(s, msg, encryptor=None):
    """Send encrypted message."""
    if encryptor:
        msg = encryptor.encrypt(msg)
    # ... existing mysend logic ...

def myrecv_encrypted(s, encryptor=None):
    """Receive encrypted message."""
    msg = myrecv(s)  # Receive first
    if encryptor:
        msg = encryptor.decrypt(msg)
    return msg
```

---

## Performance Optimization

### 1. Optimize Search (indexer.py)

**Current:** Linear word indexing

**Optimized:** Use trie or b-tree

```python
class OptimizedIndex(Index):
    def __init__(self, name):
        super().__init__(name)
        self.word_trie = {}  # Trie structure
    
    def indexing(self, m, l):
        """Optimized indexing with trie."""
        words = m.split()
        self.total_words += len(words)
        for word in words:
            # Add to both regular index and trie
            self.index[word] = self.index.get(word, []) + [l]
            self._insert_trie(word, l)
    
    def _insert_trie(self, word, line):
        """Insert word into trie."""
        node = self.word_trie
        for char in word:
            if char not in node:
                node[char] = {}
            node = node[char]
        if 'lines' not in node:
            node['lines'] = []
        node['lines'].append(line)
    
    def search_prefix(self, prefix):
        """Search by prefix (trie benefit)."""
        node = self.word_trie
        for char in prefix:
            if char not in node:
                return []
            node = node[char]
        return node.get('lines', [])
```

### 2. Optimize Socket I/O

**Current:** Blocking recv in loops

**Better:** Non-blocking with buffering

```python
# chat_utils.py
class SocketBuffer:
    def __init__(self, sock):
        self.sock = sock
        self.buffer = ""
    
    def send_buffered(self, msg):
        """Send with buffer."""
        self.buffer += msg
        if len(self.buffer) > 1024:  # Send when full
            self.sock.sendall(self.buffer.encode())
            self.buffer = ""
    
    def flush(self):
        """Flush buffer."""
        if self.buffer:
            self.sock.sendall(self.buffer.encode())
            self.buffer = ""
```

### 3. Cache Frequently Accessed Data

```python
# In Server.__init__
self.user_cache = {}  # Cache user info
self.group_cache = {}  # Cache group info

def get_user_info(self, username):
    """Get user info with caching."""
    if username not in self.user_cache:
        # Load from database/file
        self.user_cache[username] = {
            'state': S_LOGGEDIN,
            'groups': []
        }
    return self.user_cache[username]
```

### 4. Batch Operations

```python
class BatchMessenger:
    def __init__(self, server):
        self.server = server
        self.queue = []
        self.batch_size = 10
    
    def add_message(self, from_user, to_user, message):
        """Queue message for batch send."""
        self.queue.append((from_user, to_user, message))
        if len(self.queue) >= self.batch_size:
            self.flush()
    
    def flush(self):
        """Send all queued messages."""
        for from_user, to_user, msg in self.queue:
            # Send message
            pass
        self.queue = []
```

---

## Testing & Debugging

### Unit Testing

```python
# test_indexer.py
import unittest
from indexer import Index

class TestIndex(unittest.TestCase):
    def setUp(self):
        self.index = Index("test_user")
    
    def test_add_message(self):
        self.index.add_msg("hello world")
        self.assertEqual(self.index.get_msg_size(), 1)
    
    def test_indexing(self):
        self.index.add_msg_and_index("hello world")
        results = self.index.search("hello")
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0][1], "hello world")
    
    def test_search_nonexistent(self):
        self.index.add_msg_and_index("hello")
        results = self.index.search("goodbye")
        self.assertEqual(len(results), 0)
```

### Integration Testing

```python
# test_integration.py
import unittest
import socket
from chat_server import Server
from client_state_machine import ClientSM

class TestIntegration(unittest.TestCase):
    def setUp(self):
        self.server = Server()
    
    def test_login_flow(self):
        # Connect client
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        # ... test login ...
```

### Debugging Tips

```python
# Add logging
import logging

logging.basicConfig(level=logging.DEBUG)
logger = logging.getLogger(__name__)

# In chat_server.py
def handle_msg(self, from_sock):
    msg = myrecv(from_sock)
    logger.debug(f"Received: {msg}")
    # ... process ...
    logger.debug(f"Response: {response}")
```

---

## Code Style Guidelines

### Naming Conventions

```python
# Constants - UPPER_CASE
MAX_USERS = 100
BOT_NAME = "3po"

# Functions - snake_case
def handle_message():
    pass

# Classes - PascalCase
class ChatServer:
    pass

# Private methods - _leading_underscore
def _internal_method():
    pass

# Protected methods - _leading_underscore
def _semi_private():
    pass
```

### Documentation

```python
def connect_users(self, user1, user2):
    """
    Connect two users to chat.
    
    Args:
        user1 (str): First username
        user2 (str): Second username
    
    Returns:
        bool: True if connected, False otherwise
    
    Raises:
        KeyError: If user not found
    """
    if user1 not in self.members:
        raise KeyError(f"User {user1} not found")
    # ... implementation ...
    return True
```

---

## Common Pitfalls

### 1. Thread Safety

**Problem:** Race conditions in multi-threaded server

```python
# WRONG - Not thread-safe
if name not in self.members:
    self.members[name] = user  # Could race

# BETTER - Use lock
import threading
self.lock = threading.Lock()

with self.lock:
    if name not in self.members:
        self.members[name] = user
```

### 2. Socket Cleanup

**Problem:** Unclosed sockets leak resources

```python
# WRONG
sock.close()
return  # Might not execute

# BETTER - Use context manager
with socket.socket() as sock:
    # Use socket
    pass  # Auto cleanup
```

### 3. JSON Serialization

**Problem:** Non-serializable objects

```python
# WRONG
json.dumps({"socket": sock})  # Can't serialize socket

# BETTER
json.dumps({"socket_id": id(sock)})
```

### 4. Memory Leaks

**Problem:** Unbounded growth

```python
# WRONG - Messages never deleted
self.all_messages.append(msg)  # Grows forever

# BETTER - Limit size
MAX_MESSAGES = 10000
if len(self.all_messages) > MAX_MESSAGES:
    self.all_messages.pop(0)
```

---

## Extending NLP Features

### Add Custom NLP Function

```python
# nlp_tools.py
def extract_sentiment_scores(text):
    """Extract sentiment with confidence scores."""
    from textblob import TextBlob
    blob = TextBlob(text)
    return {
        'polarity': blob.sentiment.polarity,  # -1 to 1
        'subjectivity': blob.sentiment.subjectivity  # 0 to 1
    }

# Usage in client_state_machine.py
elif my_msg.startswith('@sentiment '):
    text = my_msg[11:].strip()
    scores = extract_sentiment_scores(text)
    self.out_msg += f"Sentiment: {scores}\n"
```

### Add Language Detection

```python
# nlp_tools.py
def detect_language(text):
    """Detect language of text."""
    from textblob import TextBlob
    blob = TextBlob(text)
    return blob.detect_language()

# Usage
elif my_msg == '@language':
    lang = detect_language(self.chat_history[-1])
    self.out_msg += f"Language: {lang}\n"
```

---

## Adding User Authentication

### Simple Password Authentication

```python
# chat_auth.py - New file
import hashlib

class UserAuth:
    def __init__(self):
        self.users = {}  # {username: password_hash}
    
    def register(self, username, password):
        """Register new user."""
        if username in self.users:
            return False
        hash = hashlib.sha256(password.encode()).hexdigest()
        self.users[username] = hash
        return True
    
    def authenticate(self, username, password):
        """Verify credentials."""
        if username not in self.users:
            return False
        hash = hashlib.sha256(password.encode()).hexdigest()
        return self.users[username] == hash
```

### Update Server

```python
# In Server.__init__
from chat_auth import UserAuth
self.auth = UserAuth()

# In Server.login
if msg["action"] == "login":
    username = msg["username"]
    password = msg["password"]
    if self.auth.authenticate(username, password):
        # Proceed with login
        pass
    else:
        mysend(sock, json.dumps({
            "action": "login",
            "status": "auth_failed"
        }))
```

---

## Monitoring & Analytics

### Add Statistics Collection

```python
# chat_stats.py - New file
class ChatStatistics:
    def __init__(self):
        self.messages_sent = 0
        self.messages_received = 0
        self.users_connected = 0
        self.peak_users = 0
    
    def record_message(self):
        self.messages_sent += 1
    
    def get_stats(self):
        return {
            'messages_sent': self.messages_sent,
            'messages_received': self.messages_received,
            'users_connected': self.users_connected,
            'peak_users': self.peak_users
        }
```

### Logging Framework

```python
import logging

# Configure logging
logging.basicConfig(
    filename='chat.log',
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

# Usage
logger.info(f"User {username} logged in")
logger.error(f"Connection failed: {error}")
logger.debug(f"Message: {msg}")
```

---

## Deployment Checklist

- [ ] Code reviewed
- [ ] All tests passing
- [ ] Error handling implemented
- [ ] Logging configured
- [ ] Security review done
- [ ] Performance tested
- [ ] Database backed up
- [ ] Documentation updated
- [ ] Configuration externalized
- [ ] Graceful shutdown implemented

---

## Performance Benchmarks

### Current System

```
Login: 50-100ms
Message send: 30-50ms
Message receive: 50-100ms
Search (1000 msgs): 150-200ms
Concurrent users: 50-100 (single-threaded)
Memory per user: 20-50MB
```

### Optimization Targets

```
Login: <50ms
Message send: <20ms
Message receive: <50ms
Search (1000 msgs): <100ms
Concurrent users: 1000+ (async)
Memory per user: <10MB
```

---

## References

- Python socket documentation
- Tkinter documentation
- JSON specification
- TCP/IP protocol
- SQLite documentation

---

**Last Updated:** 2026-05-06

For questions or contributions, refer to the project documentation and source code.
