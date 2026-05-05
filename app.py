import eventlet
eventlet.monkey_patch()

import os
from flask import Flask, render_template, request, jsonify, session
from flask_socketio import SocketIO, emit, join_room, leave_room
import database
import moderation

app = Flask(__name__)
app.secret_key = 'super_secret_chatty_key'
socketio = SocketIO(app, cors_allowed_origins="*")

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/register', methods=['POST'])
def register():
    data = request.json
    username = data.get('username')
    password = data.get('password')
    if not username or not password:
        return jsonify({'error': 'Username and password required'}), 400
    
    user_id = database.create_user(username, password)
    if user_id:
        return jsonify({'success': True, 'user_id': user_id, 'username': username})
    else:
        return jsonify({'error': 'Username already exists'}), 409

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    username = data.get('username')
    password = data.get('password')
    
    user = database.verify_user(username, password)
    if user:
        session['user_id'] = user['id']
        session['username'] = user['username']
        return jsonify({'success': True, 'user': user})
    else:
        return jsonify({'error': 'Invalid credentials'}), 401

@app.route('/api/profile', methods=['GET', 'PUT'])
def profile():
    user_id = session.get('user_id') or request.headers.get('X-User-Id')
    if not user_id:
        return jsonify({'error': 'Unauthorized'}), 401
        
    if request.method == 'GET':
        user = database.get_user_by_id(user_id)
        return jsonify(user)
        
    if request.method == 'PUT':
        data = request.json
        database.update_profile(
            user_id, 
            data.get('display_name'), 
            data.get('status_message', ''), 
            data.get('allow_dms', 'anyone'),
            data.get('theme', 'dark'),
            data.get('icon_color', 'linear-gradient(135deg, #5865F2, #4752c4)')
        )
        return jsonify({'success': True})

@app.route('/api/users', methods=['GET'])
def get_users():
    user_id = session.get('user_id') or request.headers.get('X-User-Id')
    if not user_id: return jsonify([])
    users = database.get_dm_history_users(user_id)
    return jsonify(users)

@app.route('/api/users/<int:target_id>', methods=['GET'])
def get_user_profile(target_id):
    user = database.get_user_by_id(target_id)
    if not user: return jsonify({'error': 'Not found'}), 404
    return jsonify(user)

@app.route('/api/users/search', methods=['GET'])
def api_search_users():
    query = request.args.get('q', '')
    if len(query) < 2: return jsonify([])
    users = database.search_users(query)
    return jsonify(users)

@app.route('/api/favorites', methods=['GET'])
def get_favorites():
    user_id = session.get('user_id') or request.headers.get('X-User-Id')
    if not user_id: return jsonify({'error': 'Unauthorized'}), 401
    favs = database.get_favorites(user_id)
    return jsonify(favs)

@app.route('/api/favorites/<int:target_id>', methods=['POST'])
def toggle_favorite(target_id):
    user_id = session.get('user_id') or request.headers.get('X-User-Id')
    if not user_id: return jsonify({'error': 'Unauthorized'}), 401
    status = database.toggle_favorite(user_id, target_id)
    return jsonify({'is_favorite': status})

@app.route('/api/messages/public', methods=['GET'])
def get_public_messages():
    messages = database.get_public_messages()
    return jsonify(messages)

@app.route('/api/messages/private/<int:other_user_id>', methods=['GET'])
def get_private_messages(other_user_id):
    user_id = session.get('user_id') or request.headers.get('X-User-Id')
    if not user_id: return jsonify({'error': 'Unauthorized'}), 401
    
    messages = database.get_private_messages(int(user_id), other_user_id)
    return jsonify(messages)

@app.route('/api/messages/hashtag/<tag>', methods=['GET'])
def get_hashtag_messages(tag):
    messages = database.get_messages_by_hashtag(tag)
    return jsonify(messages)

@app.route('/api/dm_requests', methods=['GET'])
def get_my_dm_requests():
    user_id = session.get('user_id') or request.headers.get('X-User-Id')
    if not user_id: return jsonify({'error': 'Unauthorized'}), 401
    reqs = database.get_dm_requests(user_id)
    return jsonify(reqs)

@app.route('/api/dm_requests/<int:req_id>/accept', methods=['POST'])
def accept_dm_request(req_id):
    user_id = session.get('user_id') or request.headers.get('X-User-Id')
    if not user_id: return jsonify({'error': 'Unauthorized'}), 401
    database.update_dm_request_status(req_id, user_id, 'accepted')
    return jsonify({'success': True})

@app.route('/api/dm_requests/<int:req_id>/reject', methods=['POST'])
def reject_dm_request(req_id):
    user_id = session.get('user_id') or request.headers.get('X-User-Id')
    if not user_id: return jsonify({'error': 'Unauthorized'}), 401
    database.update_dm_request_status(req_id, user_id, 'rejected')
    return jsonify({'success': True})

@app.route('/api/threads', methods=['GET', 'POST'])
def handle_threads():
    user_id = session.get('user_id') or request.headers.get('X-User-Id')
    if not user_id: return jsonify({'error': 'Unauthorized'}), 401

    if request.method == 'GET':
        threads = database.get_threads()
        return jsonify(threads)
        
    if request.method == 'POST':
        data = request.json
        title = data.get('title')
        # Moderation check for thread title
        success, processed_title = moderation.process_message(user_id, title)
        if not success:
            return jsonify({'error': processed_title}), 400
            
        thread_id, err = database.create_thread(user_id, processed_title)
        if err:
            return jsonify({'error': err}), 429 # Rate limit
        return jsonify({'success': True, 'thread_id': thread_id})

@app.route('/api/threads/<int:thread_id>/messages', methods=['GET'])
def get_thread_messages(thread_id):
    user_id = session.get('user_id') or request.headers.get('X-User-Id')
    if not user_id: return jsonify({'error': 'Unauthorized'}), 401
    msgs = database.get_thread_messages(thread_id)
    return jsonify(msgs)

@app.route('/api/groups', methods=['GET', 'POST'])
def api_groups():
    user_id = session.get('user_id') or request.headers.get('X-User-Id')
    if not user_id: return jsonify({'error': 'Unauthorized'}), 401
    
    if request.method == 'GET':
        groups = database.get_groups_for_user(user_id)
        return jsonify(groups)
        
    if request.method == 'POST':
        data = request.json
        name = data.get('name')
        members = data.get('members', [])
        success, processed_name = moderation.process_message(user_id, name)
        if not success:
            return jsonify({'error': processed_name}), 400
            
        group_id = database.create_group(processed_name, user_id, members)
        return jsonify({'success': True, 'group_id': group_id})

@app.route('/api/groups/<int:group_id>/messages', methods=['GET'])
def api_group_messages(group_id):
    user_id = session.get('user_id') or request.headers.get('X-User-Id')
    if not user_id: return jsonify({'error': 'Unauthorized'}), 401
    
    members = database.get_group_members(group_id)
    if not any(m['id'] == int(user_id) for m in members):
        return jsonify({'error': 'Not a member'}), 403
        
    msgs = database.get_group_messages(group_id)
    return jsonify(msgs)

@app.route('/api/groups/<int:group_id>/members', methods=['GET', 'POST'])
def api_group_members(group_id):
    user_id = session.get('user_id') or request.headers.get('X-User-Id')
    if not user_id: return jsonify({'error': 'Unauthorized'}), 401
    
    if request.method == 'GET':
        members = database.get_group_members(group_id)
        return jsonify(members)
        
    if request.method == 'POST':
        data = request.json
        target_id = data.get('user_id')
        database.add_group_member(group_id, target_id)
        return jsonify({'success': True})

# --- Socket.IO Events ---

@socketio.on('join')
def on_join(data):
    user_id = data.get('user_id')
    if user_id:
        join_room(f"user_{user_id}")
        join_room("public")
        print(f"User {user_id} joined their room and public room.")

@socketio.on('join_thread')
def on_join_thread(data):
    thread_id = data.get('thread_id')
    if thread_id:
        join_room(f"thread_{thread_id}")

@socketio.on('leave_thread')
def on_leave_thread(data):
    thread_id = data.get('thread_id')
    if thread_id:
        leave_room(f"thread_{thread_id}")

@socketio.on('join_group')
def on_join_group(data):
    group_id = data.get('group_id')
    if group_id:
        join_room(f"group_{group_id}")

@socketio.on('leave_group')
def on_leave_group(data):
    group_id = data.get('group_id')
    if group_id:
        leave_room(f"group_{group_id}")

@socketio.on('send_message')
def on_send_message(data):
    sender_id = data.get('sender_id')
    recipient_id = data.get('recipient_id') # None if public
    content = data.get('content')
    
    if not sender_id or not content:
        return

    # Check permission if private
    if recipient_id:
        recipient = database.get_user_by_id(recipient_id)
        if recipient:
            allow_dms = recipient.get('allow_dms', 'anyone')
            if allow_dms == 'none':
                emit('message_error', {'error': 'This user does not accept DMs.'}, room=f"user_{sender_id}")
                return
            elif allow_dms == 'approval':
                # Check if favorite or accepted request
                if not database.is_favorite(recipient_id, sender_id):
                    status = database.get_dm_request_status(sender_id, recipient_id)
                    if status == 'accepted':
                        pass # allow
                    elif status == 'pending':
                        emit('message_error', {'error': 'Waiting for DM approval.'}, room=f"user_{sender_id}")
                        return
                    else:
                        # Create request
                        database.create_dm_request(sender_id, recipient_id)
                        emit('message_error', {'error': 'DM request sent. Waiting for approval.'}, room=f"user_{sender_id}")
                        emit('receive_dm_request', {'sender_id': sender_id}, room=f"user_{recipient_id}")
                        return

    # AI Moderation Filter
    success, processed_text = moderation.process_message(sender_id, content)
    if not success:
        # Rate limit or spam error, emit back to sender
        emit('message_error', {'error': processed_text}, room=f"user_{sender_id}")
        return

    # Save to database
    msg = database.save_message(sender_id, recipient_id, processed_text)
    if not msg:
        return

    if recipient_id:
        emit('receive_message', msg, room=f"user_{recipient_id}")
        if sender_id != recipient_id:
            emit('receive_message', msg, room=f"user_{sender_id}")
    else:
        emit('receive_message', msg, room="public")

@socketio.on('send_thread_message')
def on_send_thread_message(data):
    sender_id = data.get('sender_id')
    thread_id = data.get('thread_id')
    content = data.get('content')
    
    if not sender_id or not content or not thread_id:
        return
        
    success, processed_text = moderation.process_message(sender_id, content)
    if not success:
        emit('message_error', {'error': processed_text}, room=f"user_{sender_id}")
        return
        
    msg = database.save_thread_message(thread_id, sender_id, processed_text)
    emit('receive_thread_message', msg, room=f"thread_{thread_id}")

@socketio.on('send_group_message')
def on_send_group_message(data):
    sender_id = data.get('sender_id')
    group_id = data.get('group_id')
    content = data.get('content')
    
    if not sender_id or not content or not group_id:
        return
        
    success, processed_text = moderation.process_message(sender_id, content)
    if not success:
        emit('message_error', {'error': processed_text}, room=f"user_{sender_id}")
        return
        
    msg = database.save_group_message(group_id, sender_id, processed_text)
    emit('receive_group_message', msg, room=f"group_{group_id}")

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 3000))
    socketio.run(app, debug=False, host='0.0.0.0', port=port, allow_unsafe_werkzeug=True)
