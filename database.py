import sqlite3
import hashlib
from datetime import datetime, timedelta

DB_FILE = 'chat_v3.db'

def get_db():
    conn = sqlite3.connect(DB_FILE, timeout=15.0)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    c = conn.cursor()
    # Users table
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            display_name TEXT,
            status_message TEXT DEFAULT '',
            allow_dms TEXT DEFAULT 'anyone',
            theme TEXT DEFAULT 'dark',
            last_thread_at DATETIME,
            icon_color TEXT DEFAULT 'linear-gradient(135deg, #5865F2, #4752c4)'
        )
    ''')
    # Messages table (Public & DMs)
    c.execute('''
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender_id INTEGER NOT NULL,
            recipient_id INTEGER,
            content TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(sender_id) REFERENCES users(id),
            FOREIGN KEY(recipient_id) REFERENCES users(id)
        )
    ''')
    # Favorites table
    c.execute('''
        CREATE TABLE IF NOT EXISTS favorites (
            user_id INTEGER NOT NULL,
            favorite_id INTEGER NOT NULL,
            PRIMARY KEY (user_id, favorite_id),
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(favorite_id) REFERENCES users(id)
        )
    ''')
    # Threads table
    c.execute('''
        CREATE TABLE IF NOT EXISTS threads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            creator_id INTEGER NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(creator_id) REFERENCES users(id)
        )
    ''')
    # Thread Messages table
    c.execute('''
        CREATE TABLE IF NOT EXISTS thread_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            thread_id INTEGER NOT NULL,
            sender_id INTEGER NOT NULL,
            content TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(thread_id) REFERENCES threads(id),
            FOREIGN KEY(sender_id) REFERENCES users(id)
        )
    ''')
    # DM Requests table
    c.execute('''
        CREATE TABLE IF NOT EXISTS dm_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sender_id INTEGER NOT NULL,
            recipient_id INTEGER NOT NULL,
            status TEXT DEFAULT 'pending',
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(sender_id) REFERENCES users(id),
            FOREIGN KEY(recipient_id) REFERENCES users(id),
            UNIQUE(sender_id, recipient_id)
        )
    ''')

    # Group Chats
    c.execute('''
        CREATE TABLE IF NOT EXISTS group_chats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            creator_id INTEGER NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(creator_id) REFERENCES users(id)
        )
    ''')
    
    # Group Members
    c.execute('''
        CREATE TABLE IF NOT EXISTS group_members (
            group_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            PRIMARY KEY (group_id, user_id),
            FOREIGN KEY(group_id) REFERENCES group_chats(id),
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    ''')
    
    # Group Messages
    c.execute('''
        CREATE TABLE IF NOT EXISTS group_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            sender_id INTEGER NOT NULL,
            content TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(group_id) REFERENCES group_chats(id),
            FOREIGN KEY(sender_id) REFERENCES users(id)
        )
    ''')
    
    # Migrations
    try:
        c.execute("ALTER TABLE users ADD COLUMN icon_color TEXT DEFAULT 'linear-gradient(135deg, #5865F2, #4752c4)'")
    except sqlite3.OperationalError:
        pass
        
    c.execute("UPDATE users SET allow_dms = 'anyone' WHERE allow_dms = '1' OR allow_dms = 1")
    c.execute("UPDATE users SET allow_dms = 'none' WHERE allow_dms = '0' OR allow_dms = 0")
    
    conn.commit()
    conn.close()
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

def create_user(username, password):
    conn = get_db()
    c = conn.cursor()
    try:
        c.execute('INSERT INTO users (username, password, display_name) VALUES (?, ?, ?)', 
                  (username, hash_password(password), username))
        conn.commit()
        user_id = c.lastrowid
        conn.close()
        return user_id
    except sqlite3.IntegrityError:
        conn.close()
        return None

def verify_user(username, password):
    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT * FROM users WHERE username = ? AND password = ?', (username, hash_password(password)))
    user = c.fetchone()
    conn.close()
    return dict(user) if user else None

def get_user_by_id(user_id):
    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT id, username, display_name, status_message, allow_dms, theme, icon_color FROM users WHERE id = ?', (user_id,))
    user = c.fetchone()
    conn.close()
    return dict(user) if user else None

def get_all_users():
    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT id, username, display_name, status_message, icon_color FROM users')
    users = [dict(row) for row in c.fetchall()]
    conn.close()
    return users

def search_users(query):
    conn = get_db()
    c = conn.cursor()
    # Exact match on username only, for privacy
    c.execute('''
        SELECT id, username, display_name, status_message, icon_color
        FROM users 
        WHERE username = ?
        LIMIT 1
    ''', (query,))
    users = [dict(row) for row in c.fetchall()]
    conn.close()
    return users

def update_profile(user_id, display_name, status_message, allow_dms, theme, icon_color):
    conn = get_db()
    c = conn.cursor()
    c.execute('''
        UPDATE users 
        SET display_name = ?, status_message = ?, allow_dms = ?, theme = ?, icon_color = ?
        WHERE id = ?
    ''', (display_name, status_message, allow_dms, theme, icon_color, user_id))
    conn.commit()
    conn.close()

# --- Favorites ---
def toggle_favorite(user_id, target_id):
    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT * FROM favorites WHERE user_id = ? AND favorite_id = ?', (user_id, target_id))
    if c.fetchone():
        c.execute('DELETE FROM favorites WHERE user_id = ? AND favorite_id = ?', (user_id, target_id))
        status = False
    else:
        c.execute('INSERT INTO favorites (user_id, favorite_id) VALUES (?, ?)', (user_id, target_id))
        status = True
    conn.commit()
    conn.close()
    return status

def get_favorites(user_id):
    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT favorite_id FROM favorites WHERE user_id = ?', (user_id,))
    favs = [row['favorite_id'] for row in c.fetchall()]
    conn.close()
    return favs

def is_favorite(user1, user2):
    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT 1 FROM favorites WHERE user_id = ? AND favorite_id = ?', (user1, user2))
    res = c.fetchone() is not None
    conn.close()
    return res

# --- Messages ---
def save_message(sender_id, recipient_id, content):
    conn = get_db()
    c = conn.cursor()
    c.execute('INSERT INTO messages (sender_id, recipient_id, content) VALUES (?, ?, ?)', (sender_id, recipient_id, content))
    conn.commit()
    msg_id = c.lastrowid
    conn.close()
    
    if recipient_id is None:
        cleanup_public_messages() # auto cleanup
        
    return get_message(msg_id)

def get_message(msg_id):
    conn = get_db()
    c = conn.cursor()
    c.execute('''
        SELECT m.id, m.sender_id, u.display_name as sender_name, u.username, u.icon_color, m.recipient_id, m.content, m.timestamp
        FROM messages m
        JOIN users u ON m.sender_id = u.id
        WHERE m.id = ?
    ''', (msg_id,))
    msg = c.fetchone()
    conn.close()
    return dict(msg) if msg else None

def get_public_messages(limit=100):
    conn = get_db()
    c = conn.cursor()
    c.execute('''
        SELECT m.id, m.sender_id, u.display_name as sender_name, u.username, u.icon_color, m.recipient_id, m.content, m.timestamp
        FROM messages m
        JOIN users u ON m.sender_id = u.id
        WHERE m.recipient_id IS NULL
        ORDER BY m.timestamp ASC
        LIMIT ?
    ''', (limit,))
    messages = [dict(row) for row in c.fetchall()]
    conn.close()
    return messages

def cleanup_public_messages(keep=100):
    conn = get_db()
    c = conn.cursor()
    c.execute('''
        DELETE FROM messages 
        WHERE recipient_id IS NULL AND id NOT IN (
            SELECT id FROM messages WHERE recipient_id IS NULL ORDER BY timestamp DESC LIMIT ?
        )
    ''', (keep,))
    conn.commit()
    conn.close()

def get_private_messages(user1_id, user2_id, limit=50):
    conn = get_db()
    c = conn.cursor()
    c.execute('''
        SELECT m.id, m.sender_id, u.display_name as sender_name, u.username, u.icon_color, m.recipient_id, m.content, m.timestamp
        FROM messages m
        JOIN users u ON m.sender_id = u.id
        WHERE (m.sender_id = ? AND m.recipient_id = ?) OR (m.sender_id = ? AND m.recipient_id = ?)
        ORDER BY m.timestamp ASC
        LIMIT ?
    ''', (user1_id, user2_id, user2_id, user1_id, limit))
    messages = [dict(row) for row in c.fetchall()]
    conn.close()
    return messages

def get_dm_history_users(user_id):
    conn = get_db()
    c = conn.cursor()
    c.execute('''
        SELECT DISTINCT u.id, u.username, u.display_name, u.icon_color
        FROM users u
        JOIN messages m ON (u.id = m.sender_id OR u.id = m.recipient_id)
        WHERE (m.sender_id = ? OR m.recipient_id = ?) AND u.id != ? AND m.recipient_id IS NOT NULL
    ''', (user_id, user_id, user_id))
    users = [dict(row) for row in c.fetchall()]
    conn.close()
    return users

def get_messages_by_hashtag(tag):
    conn = get_db()
    c = conn.cursor()
    query = f"%#{tag}%"
    
    # Search both public messages and thread messages
    c.execute('''
        SELECT m.id, m.sender_id, u.display_name as sender_name, u.username, u.icon_color, m.content, m.timestamp, 'public' as source
        FROM messages m
        JOIN users u ON m.sender_id = u.id
        WHERE m.recipient_id IS NULL AND m.content LIKE ?
        UNION ALL
        SELECT tm.id, tm.sender_id, u.display_name as sender_name, u.username, u.icon_color, tm.content, tm.timestamp, 'thread' as source
        FROM thread_messages tm
        JOIN users u ON tm.sender_id = u.id
        WHERE tm.content LIKE ?
        ORDER BY timestamp DESC
        LIMIT 50
    ''', (query, query))
    messages = [dict(row) for row in c.fetchall()]
    conn.close()
    return messages

# --- DM Requests ---
def get_dm_requests(user_id):
    conn = get_db()
    c = conn.cursor()
    c.execute('''
        SELECT dr.id, dr.sender_id, u.display_name as sender_name, u.username, u.icon_color, dr.status, dr.timestamp
        FROM dm_requests dr
        JOIN users u ON dr.sender_id = u.id
        WHERE dr.recipient_id = ? AND dr.status = 'pending'
        ORDER BY dr.timestamp DESC
    ''', (user_id,))
    requests = [dict(row) for row in c.fetchall()]
    conn.close()
    return requests

def get_dm_request_status(sender_id, recipient_id):
    conn = get_db()
    c = conn.cursor()
    c.execute('SELECT status FROM dm_requests WHERE sender_id = ? AND recipient_id = ?', (sender_id, recipient_id))
    row = c.fetchone()
    conn.close()
    return row['status'] if row else None

def create_dm_request(sender_id, recipient_id):
    conn = get_db()
    c = conn.cursor()
    try:
        c.execute('INSERT INTO dm_requests (sender_id, recipient_id) VALUES (?, ?)', (sender_id, recipient_id))
        conn.commit()
    except sqlite3.IntegrityError:
        # Already exists, might just be pending or rejected
        pass
    conn.close()

def update_dm_request_status(request_id, recipient_id, status):
    conn = get_db()
    c = conn.cursor()
    c.execute('UPDATE dm_requests SET status = ? WHERE id = ? AND recipient_id = ?', (status, request_id, recipient_id))
    conn.commit()
    
    # If accepted, also record the reverse so they can chat freely
    if status == 'accepted':
        c.execute('SELECT sender_id FROM dm_requests WHERE id = ?', (request_id,))
        row = c.fetchone()
        if row:
            sender_id = row['sender_id']
            try:
                c.execute("INSERT INTO dm_requests (sender_id, recipient_id, status) VALUES (?, ?, 'accepted')", (recipient_id, sender_id))
            except sqlite3.IntegrityError:
                c.execute("UPDATE dm_requests SET status = 'accepted' WHERE sender_id = ? AND recipient_id = ?", (recipient_id, sender_id))
            conn.commit()
            
    conn.close()

# --- Threads ---
def create_thread(creator_id, title):
    conn = get_db()
    c = conn.cursor()
    
    # Check rate limit
    c.execute('SELECT last_thread_at FROM users WHERE id = ?', (creator_id,))
    row = c.fetchone()
    if row and row['last_thread_at']:
        last_dt = datetime.strptime(row['last_thread_at'], '%Y-%m-%d %H:%M:%S')
        if datetime.utcnow() - last_dt < timedelta(days=1):
            conn.close()
            return None, "You can only create one thread per day."
            
    c.execute('INSERT INTO threads (title, creator_id) VALUES (?, ?)', (title, creator_id))
    thread_id = c.lastrowid
    
    now_str = datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
    c.execute('UPDATE users SET last_thread_at = ? WHERE id = ?', (now_str, creator_id))
    
    conn.commit()
    conn.close()
    return thread_id, None

def get_threads():
    conn = get_db()
    c = conn.cursor()
    c.execute('''
        SELECT t.id, t.title, t.created_at, u.display_name as creator_name 
        FROM threads t
        JOIN users u ON t.creator_id = u.id
        ORDER BY t.created_at DESC
    ''')
    threads = [dict(row) for row in c.fetchall()]
    conn.close()
    return threads

def save_thread_message(thread_id, sender_id, content):
    conn = get_db()
    c = conn.cursor()
    c.execute('INSERT INTO thread_messages (thread_id, sender_id, content) VALUES (?, ?, ?)', (thread_id, sender_id, content))
    conn.commit()
    msg_id = c.lastrowid
    conn.close()
    return get_thread_message(msg_id)

def get_thread_message(msg_id):
    conn = get_db()
    c = conn.cursor()
    c.execute('''
        SELECT tm.id, tm.thread_id, tm.sender_id, u.display_name as sender_name, u.username, u.icon_color, tm.content, tm.timestamp
        FROM thread_messages tm
        JOIN users u ON tm.sender_id = u.id
        WHERE tm.id = ?
    ''', (msg_id,))
    msg = c.fetchone()
    conn.close()
    return dict(msg) if msg else None

def get_thread_messages(thread_id):
    conn = get_db()
    c = conn.cursor()
    c.execute('''
        SELECT tm.id, tm.thread_id, tm.sender_id, u.display_name as sender_name, u.username, u.icon_color, tm.content, tm.timestamp
        FROM thread_messages tm
        JOIN users u ON tm.sender_id = u.id
        WHERE tm.thread_id = ?
        ORDER BY tm.timestamp ASC
    ''', (thread_id,))
    msgs = [dict(row) for row in c.fetchall()]
    conn.close()
    return msgs

# --- Group Chats ---
def create_group(name, creator_id, initial_members):
    conn = get_db()
    c = conn.cursor()
    c.execute('INSERT INTO group_chats (name, creator_id) VALUES (?, ?)', (name, creator_id))
    group_id = c.lastrowid
    
    members = set(initial_members)
    members.add(creator_id)
    
    for user_id in members:
        try:
            c.execute('INSERT INTO group_members (group_id, user_id) VALUES (?, ?)', (group_id, user_id))
        except sqlite3.IntegrityError:
            pass
            
    conn.commit()
    conn.close()
    return group_id

def get_groups_for_user(user_id):
    conn = get_db()
    c = conn.cursor()
    c.execute('''
        SELECT gc.id, gc.name, gc.creator_id, gc.created_at
        FROM group_chats gc
        JOIN group_members gm ON gc.id = gm.group_id
        WHERE gm.user_id = ?
        ORDER BY gc.created_at DESC
    ''', (user_id,))
    groups = [dict(row) for row in c.fetchall()]
    conn.close()
    return groups

def get_group_members(group_id):
    conn = get_db()
    c = conn.cursor()
    c.execute('''
        SELECT u.id, u.username, u.display_name, u.icon_color
        FROM users u
        JOIN group_members gm ON u.id = gm.user_id
        WHERE gm.group_id = ?
    ''', (group_id,))
    members = [dict(row) for row in c.fetchall()]
    conn.close()
    return members

def add_group_member(group_id, user_id):
    conn = get_db()
    c = conn.cursor()
    try:
        c.execute('INSERT INTO group_members (group_id, user_id) VALUES (?, ?)', (group_id, user_id))
        conn.commit()
        success = True
    except sqlite3.IntegrityError:
        success = False
    conn.close()
    return success

def save_group_message(group_id, sender_id, content):
    conn = get_db()
    c = conn.cursor()
    c.execute('INSERT INTO group_messages (group_id, sender_id, content) VALUES (?, ?, ?)', (group_id, sender_id, content))
    conn.commit()
    msg_id = c.lastrowid
    conn.close()
    return get_group_message(msg_id)

def get_group_message(msg_id):
    conn = get_db()
    c = conn.cursor()
    c.execute('''
        SELECT gm.id, gm.group_id, gm.sender_id, u.display_name as sender_name, u.username, u.icon_color, gm.content, gm.timestamp
        FROM group_messages gm
        JOIN users u ON gm.sender_id = u.id
        WHERE gm.id = ?
    ''', (msg_id,))
    msg = c.fetchone()
    conn.close()
    return dict(msg) if msg else None

def get_group_messages(group_id):
    conn = get_db()
    c = conn.cursor()
    c.execute('''
        SELECT gm.id, gm.group_id, gm.sender_id, u.display_name as sender_name, u.username, u.icon_color, gm.content, gm.timestamp
        FROM group_messages gm
        JOIN users u ON gm.sender_id = u.id
        WHERE gm.group_id = ?
        ORDER BY gm.timestamp ASC
    ''', (group_id,))
    msgs = [dict(row) for row in c.fetchall()]
    conn.close()
    return msgs

init_db()
