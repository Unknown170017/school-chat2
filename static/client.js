let currentUser = null;
let currentChannelId = 'public'; // 'public', 'thread_ID', or target user_id
let socket = null;
let favorites = [];
let allUsers = [];
let unreadCounts = {}; // { user_id: count }

// DOM Elements
const authModal = document.getElementById('auth-modal');
const appContainer = document.getElementById('app-container');
const loginBtn = document.getElementById('login-btn');
const registerBtn = document.getElementById('register-btn');
const usernameInput = document.getElementById('username-input');
const passwordInput = document.getElementById('password-input');
const authError = document.getElementById('auth-error');
const currentUsernameDisplay = document.getElementById('current-username-display');
const logoutBtn = document.getElementById('logout-btn');

// Profile Elements
const profileModal = document.getElementById('profile-modal');
const openProfileBtn = document.getElementById('open-profile-btn');
const saveProfileBtn = document.getElementById('save-profile-btn');
const closeProfileBtn = document.getElementById('close-profile-btn');
const profileDisplayName = document.getElementById('profile-display-name');
const profileStatus = document.getElementById('profile-status');
const profileTheme = document.getElementById('profile-theme');
const profileIconColor = document.getElementById('profile-icon-color');

// Other Profile Elements
const otherProfileModal = document.getElementById('other-profile-modal');
const closeOtherProfileBtn = document.getElementById('close-other-profile-btn');
const startDmBtn = document.getElementById('start-dm-btn');

// Hashtag Elements
const hashtagModal = document.getElementById('hashtag-modal');
const closeHashtagBtn = document.getElementById('close-hashtag-btn');
const hashtagMessagesContainer = document.getElementById('hashtag-messages-container');

// DM Requests
const dmRequestsModal = document.getElementById('dm-requests-modal');
const openDmRequestsBtn = document.getElementById('open-dm-requests-btn');
const closeDmRequestsBtn = document.getElementById('close-dm-requests-btn');
const dmReqBadge = document.getElementById('dm-req-badge');
const dmRequestsList = document.getElementById('dm-requests-list');

// User Search Elements
const sidebarUserSearch = document.getElementById('sidebar-user-search');
const sidebarSearchResult = document.getElementById('sidebar-search-result');
let currentSearchMatch = null;

// Group Elements
const groupCreateModal = document.getElementById('group-create-modal');
const newGroupBtn = document.getElementById('new-group-btn');
const closeGroupCreateBtn = document.getElementById('close-group-create-btn');
const submitGroupCreateBtn = document.getElementById('submit-group-create-btn');
const groupNameInput = document.getElementById('group-name-input');
const groupMemberSearch = document.getElementById('group-member-search');
const groupMemberSearchResults = document.getElementById('group-member-search-results');
const groupSelectedMembersDiv = document.getElementById('group-selected-members');
const groupCreateError = document.getElementById('group-create-error');
const groupList = document.getElementById('group-list');
let selectedGroupMembers = [];

const groupInfoModal = document.getElementById('group-info-modal');
const closeGroupInfoBtn = document.getElementById('close-group-info-btn');
const groupInfoName = document.getElementById('group-info-name');
const groupInfoMembersList = document.getElementById('group-info-members-list');
const groupInfoAddSearch = document.getElementById('group-info-add-search');
const groupInfoAddResults = document.getElementById('group-info-add-results');

// Thread Elements
const threadModal = document.getElementById('thread-modal');
const newThreadBtn = document.getElementById('new-thread-btn');
const submitThreadBtn = document.getElementById('submit-thread-btn');
const closeThreadBtn = document.getElementById('close-thread-btn');
const threadTitleInput = document.getElementById('thread-title-input');
const threadError = document.getElementById('thread-error');
const threadList = document.getElementById('thread-list');

// Main UI Elements
const userList = document.getElementById('user-list');
const favoritesList = document.getElementById('favorites-list');
const messagesContainer = document.getElementById('messages-container');
const chatForm = document.getElementById('chat-form');
const messageInput = document.getElementById('message-input');
const chatTitle = document.getElementById('chat-title');
const chatSubtitle = document.getElementById('chat-subtitle');
const headerIcon = document.getElementById('header-icon');
const headerActions = document.getElementById('header-actions');
const notificationsContainer = document.getElementById('notifications-container');

// --- Authentication ---
async function handleAuth(endpoint) {
    const username = usernameInput.value.trim();
    const password = passwordInput.value.trim();

    if (!username || !password) {
        authError.textContent = 'Please enter username and password.';
        return;
    }

    try {
        const response = await fetch(`/api/${endpoint}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ username, password })
        });
        
        const data = await response.json();
        
        if (response.ok) {
            // After auth, get full profile
            const profileRes = await fetch('/api/profile', {
                headers: { 'X-User-Id': endpoint === 'login' ? data.user.id : data.user_id }
            });
            currentUser = await profileRes.json();
            initializeApp();
        } else {
            authError.textContent = data.error || 'Authentication failed.';
        }
    } catch (err) {
        authError.textContent = 'Server communication error.';
    }
}

loginBtn.addEventListener('click', () => handleAuth('login'));
registerBtn.addEventListener('click', () => handleAuth('register'));
logoutBtn.addEventListener('click', () => location.reload());

// --- Modals ---
openProfileBtn.addEventListener('click', () => {
    profileDisplayName.value = currentUser.display_name || currentUser.username;
    profileStatus.value = currentUser.status_message || '';
    profileTheme.value = currentUser.theme || 'dark';
    profileIconColor.value = currentUser.icon_color || 'linear-gradient(135deg, #5865F2, #4752c4)';
    
    // Check radio
    const val = currentUser.allow_dms || 'anyone';
    const radio = document.querySelector(`input[name="allow_dms"][value="${val}"]`);
    if(radio) radio.checked = true;
    
    profileModal.classList.remove('hidden');
});

closeProfileBtn.addEventListener('click', () => profileModal.classList.add('hidden'));

// Color Presets
document.querySelectorAll('.color-preset').forEach(btn => {
    btn.addEventListener('click', (e) => {
        profileIconColor.value = e.target.dataset.color;
    });
});

saveProfileBtn.addEventListener('click', async () => {
    const allowDmsRadio = document.querySelector('input[name="allow_dms"]:checked');
    const allowDmsVal = allowDmsRadio ? allowDmsRadio.value : 'anyone';
    
    await fetch('/api/profile', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json', 'X-User-Id': currentUser.id },
        body: JSON.stringify({
            display_name: profileDisplayName.value,
            status_message: profileStatus.value,
            allow_dms: allowDmsVal,
            theme: profileTheme.value,
            icon_color: profileIconColor.value
        })
    });
    currentUser.display_name = profileDisplayName.value;
    currentUser.theme = profileTheme.value;
    currentUser.icon_color = profileIconColor.value;
    
    currentUsernameDisplay.textContent = currentUser.display_name;
    document.getElementById('my-avatar').textContent = currentUser.display_name.charAt(0).toUpperCase();
    document.getElementById('my-avatar').style.background = currentUser.icon_color;
    document.body.className = `theme-${currentUser.theme}`;
    
    profileModal.classList.add('hidden');
    showToast("Profile saved!");
});

// Other Profile
closeOtherProfileBtn.addEventListener('click', () => otherProfileModal.classList.add('hidden'));

async function openOtherProfile(userId) {
    if(userId === currentUser.id) return;
    
    const res = await fetch(`/api/users/${userId}`);
    if(!res.ok) return;
    const user = await res.json();
    
    const icon = document.getElementById('other-profile-icon');
    icon.textContent = user.display_name.charAt(0).toUpperCase();
    icon.style.background = user.icon_color || 'var(--accent)';
    
    document.getElementById('other-profile-name').textContent = user.display_name;
    document.getElementById('other-profile-username').textContent = `@${user.username}`;
    document.getElementById('other-profile-status').textContent = user.status_message || '';
    
    startDmBtn.onclick = () => {
        otherProfileModal.classList.add('hidden');
        selectChannel(user.id, user.display_name);
    };
    
    otherProfileModal.classList.remove('hidden');
}

// Hashtag Modal
closeHashtagBtn.addEventListener('click', () => hashtagModal.classList.add('hidden'));

window.searchHashtag = async function(tag) {
    hashtagModal.classList.remove('hidden');
    document.getElementById('hashtag-title').textContent = `#${tag}`;
    const res = await fetch(`/api/messages/hashtag/${tag}`);
    const msgs = await res.json();
    
    document.getElementById('hashtag-count').textContent = `${msgs.length} messages found.`;
    hashtagMessagesContainer.innerHTML = '';
    msgs.forEach(msg => {
        const div = renderMessageElement(msg);
        hashtagMessagesContainer.appendChild(div);
    });
}

// DM Requests Modal
openDmRequestsBtn.addEventListener('click', async () => {
    dmRequestsModal.classList.remove('hidden');
    await loadDmRequests();
});

closeDmRequestsBtn.addEventListener('click', () => dmRequestsModal.classList.add('hidden'));

async function loadDmRequests() {
    const res = await fetch('/api/dm_requests', { headers: { 'X-User-Id': currentUser.id } });
    const reqs = await res.json();
    
    dmReqBadge.textContent = reqs.length;
    if(reqs.length > 0) {
        dmReqBadge.classList.remove('hidden');
        dmRequestsList.innerHTML = '';
        reqs.forEach(r => {
            const div = document.createElement('div');
            div.className = 'dm-request-item';
            div.style.display = 'flex';
            div.style.alignItems = 'center';
            div.style.padding = '10px';
            div.style.borderBottom = '1px solid var(--divider)';
            
            div.innerHTML = `
                <div class="user-icon" style="background:${r.icon_color || 'var(--accent)'}">${r.sender_name.charAt(0).toUpperCase()}</div>
                <div style="flex:1;">
                    <div style="font-weight:bold;">${r.sender_name}</div>
                    <div style="font-size:12px; color:var(--text-muted);">Wants to send you a message</div>
                </div>
                <div style="display:flex; gap:5px;">
                    <button class="btn-small" style="color:var(--accent)" onclick="handleDmRequest(${r.id}, 'accept', ${r.sender_id}, '${r.sender_name}')">Accept</button>
                    <button class="btn-small" style="color:var(--danger)" onclick="handleDmRequest(${r.id}, 'reject')">Reject</button>
                </div>
            `;
            dmRequestsList.appendChild(div);
        });
    } else {
        dmReqBadge.classList.add('hidden');
        dmRequestsList.innerHTML = '<p class="text-muted">No pending requests.</p>';
    }
}

window.handleDmRequest = async function(reqId, action, senderId, senderName) {
    await fetch(`/api/dm_requests/${reqId}/${action}`, {
        method: 'POST',
        headers: { 'X-User-Id': currentUser.id }
    });
    showToast(`Request ${action}ed`);
    await loadDmRequests();
    if(action === 'accept') {
        // Refresh users list and jump to DM
        await loadUsers();
        selectChannel(senderId, senderName);
    }
}

// User Search in Sidebar
sidebarUserSearch.addEventListener('input', async (e) => {
    const q = e.target.value.trim().replace(/^@/, '');
    if(!q) {
        sidebarSearchResult.style.display = 'none';
        currentSearchMatch = null;
        return;
    }
    
    const res = await fetch(`/api/users/search?q=${encodeURIComponent(q)}`);
    const users = await res.json();
    
    if(users.length > 0) {
        const u = users[0];
        if(u.id !== currentUser.id) {
            currentSearchMatch = u;
            sidebarSearchResult.innerHTML = `
                <div class="channel-item" style="margin: 4px;">
                    <div class="user-icon" style="background:${u.icon_color || 'var(--accent)'}">${u.display_name.charAt(0).toUpperCase()}</div>
                    <div style="flex: 1;">
                        <div style="font-weight: bold; font-size: 14px;">${u.display_name}</div>
                        <div style="font-size: 11px; color: var(--text-muted);">@${u.username}</div>
                    </div>
                </div>
            `;
            sidebarSearchResult.style.display = 'block';
            sidebarSearchResult.firstElementChild.onclick = () => {
                openOtherProfile(u.id);
                sidebarUserSearch.value = '';
                sidebarSearchResult.style.display = 'none';
                currentSearchMatch = null;
            };
        } else {
            sidebarSearchResult.style.display = 'none';
            currentSearchMatch = null;
        }
    } else {
        sidebarSearchResult.style.display = 'none';
        currentSearchMatch = null;
    }
});

sidebarUserSearch.addEventListener('keypress', (e) => {
    if (e.key === 'Enter' && currentSearchMatch) {
        openOtherProfile(currentSearchMatch.id);
        sidebarUserSearch.value = '';
        sidebarSearchResult.style.display = 'none';
        currentSearchMatch = null;
    } else if (e.key === 'Enter') {
        showToast("Exact username not found.");
    }
});

// Group Create Modal
newGroupBtn.addEventListener('click', () => {
    groupNameInput.value = '';
    groupMemberSearch.value = '';
    groupMemberSearchResults.innerHTML = '';
    selectedGroupMembers = [];
    renderSelectedGroupMembers();
    groupCreateError.textContent = '';
    groupCreateModal.classList.remove('hidden');
});
closeGroupCreateBtn.addEventListener('click', () => groupCreateModal.classList.add('hidden'));

groupMemberSearch.addEventListener('input', async (e) => {
    const q = e.target.value.trim().toLowerCase();
    if(q.length < 1) {
        groupMemberSearchResults.innerHTML = '';
        return;
    }
    // Only search from DM history users
    const res = await fetch('/api/users', { headers: { 'X-User-Id': currentUser.id } });
    let historyUsers = await res.json();
    
    let users = historyUsers.filter(u => 
        u.display_name.toLowerCase().includes(q) || u.username.toLowerCase().includes(q)
    );
    
    groupMemberSearchResults.innerHTML = '';
    users.forEach(u => {
        if(u.id === currentUser.id || selectedGroupMembers.find(m => m.id === u.id)) return;
        const div = document.createElement('div');
        div.className = 'channel-item';
        div.innerHTML = `
            <div class="user-icon" style="background:${u.icon_color || 'var(--accent)'}">${u.display_name.charAt(0).toUpperCase()}</div>
            ${u.display_name}
        `;
        div.onclick = () => {
            selectedGroupMembers.push(u);
            renderSelectedGroupMembers();
            groupMemberSearch.value = '';
            groupMemberSearchResults.innerHTML = '';
        };
        groupMemberSearchResults.appendChild(div);
    });
});

function renderSelectedGroupMembers() {
    groupSelectedMembersDiv.innerHTML = '';
    selectedGroupMembers.forEach((u, index) => {
        const badge = document.createElement('div');
        badge.style.cssText = `background: var(--bg-tertiary); padding: 4px 8px; border-radius: 4px; display:flex; align-items:center; gap:5px; font-size:12px;`;
        badge.innerHTML = `${u.display_name} <span style="cursor:pointer; color:var(--danger);" onclick="removeSelectedGroupMember(${index})">x</span>`;
        groupSelectedMembersDiv.appendChild(badge);
    });
}

window.removeSelectedGroupMember = function(index) {
    selectedGroupMembers.splice(index, 1);
    renderSelectedGroupMembers();
};

submitGroupCreateBtn.addEventListener('click', async () => {
    const name = groupNameInput.value.trim();
    if(!name) {
        groupCreateError.textContent = 'Group name is required.';
        return;
    }
    
    const res = await fetch('/api/groups', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-User-Id': currentUser.id },
        body: JSON.stringify({
            name: name,
            members: selectedGroupMembers.map(u => u.id)
        })
    });
    
    const data = await res.json();
    if(res.ok) {
        groupCreateModal.classList.add('hidden');
        showToast("Group created!");
        await loadGroups();
        selectChannel(`group_${data.group_id}`, name);
    } else {
        groupCreateError.textContent = data.error || 'Failed to create group.';
    }
});

// Group Info Modal
closeGroupInfoBtn.addEventListener('click', () => groupInfoModal.classList.add('hidden'));

async function openGroupInfo(groupId, groupName) {
    groupInfoName.textContent = groupName;
    groupInfoAddSearch.value = '';
    groupInfoAddResults.innerHTML = '';
    await renderGroupInfoMembers(groupId);
    
    groupInfoAddSearch.oninput = async (e) => {
        const q = e.target.value.trim().toLowerCase();
        if(q.length < 1) {
            groupInfoAddResults.innerHTML = '';
            return;
        }
        
        const res = await fetch('/api/users', { headers: { 'X-User-Id': currentUser.id } });
        let historyUsers = await res.json();
        
        let users = historyUsers.filter(u => 
            u.display_name.toLowerCase().includes(q) || u.username.toLowerCase().includes(q)
        );
        
        groupInfoAddResults.innerHTML = '';
        users.forEach(u => {
            const div = document.createElement('div');
            div.className = 'channel-item';
            div.innerHTML = `${u.display_name}`;
            div.onclick = async () => {
                await fetch(`/api/groups/${groupId}/members`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json', 'X-User-Id': currentUser.id },
                    body: JSON.stringify({ user_id: u.id })
                });
                showToast("User added to group!");
                groupInfoAddSearch.value = '';
                groupInfoAddResults.innerHTML = '';
                await renderGroupInfoMembers(groupId);
            };
            groupInfoAddResults.appendChild(div);
        });
    };
    
    groupInfoModal.classList.remove('hidden');
}

async function renderGroupInfoMembers(groupId) {
    const res = await fetch(`/api/groups/${groupId}/members`, { headers: { 'X-User-Id': currentUser.id }});
    const members = await res.json();
    groupInfoMembersList.innerHTML = '';
    members.forEach(u => {
        const div = document.createElement('div');
        div.className = 'channel-item';
        div.innerHTML = `
            <div class="user-icon" style="background:${u.icon_color || 'var(--accent)'}">${u.display_name.charAt(0).toUpperCase()}</div>
            ${u.display_name}
        `;
        groupInfoMembersList.appendChild(div);
    });
}

newThreadBtn.addEventListener('click', () => {
    threadError.textContent = '';
    threadTitleInput.value = '';
    threadModal.classList.remove('hidden');
});

closeThreadBtn.addEventListener('click', () => threadModal.classList.add('hidden'));

submitThreadBtn.addEventListener('click', async () => {
    const title = threadTitleInput.value.trim();
    if (!title) return;
    
    const res = await fetch('/api/threads', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-User-Id': currentUser.id },
        body: JSON.stringify({ title })
    });
    const data = await res.json();
    
    if (res.ok) {
        threadModal.classList.add('hidden');
        showToast("Thread created!");
        await loadThreads();
    } else {
        threadError.textContent = data.error || 'Failed to create thread.';
    }
});

// --- App Initialization ---
async function initializeApp() {
    authModal.classList.add('hidden');
    appContainer.classList.remove('hidden');
    currentUsernameDisplay.textContent = currentUser.display_name || currentUser.username;
    
    document.getElementById('my-avatar').textContent = (currentUser.display_name || currentUser.username).charAt(0).toUpperCase();
    document.getElementById('my-avatar').style.background = currentUser.icon_color || 'var(--accent)';
    document.body.className = `theme-${currentUser.theme || 'dark'}`;

    socket = io();
    socket.emit('join', { user_id: currentUser.id });

    socket.on('receive_message', (msg) => {
        handleIncomingMessage(msg);
    });
    
    socket.on('receive_thread_message', (msg) => {
        if (String(currentChannelId).startsWith('thread_') && currentChannelId.split('_')[1] == msg.thread_id) {
            renderMessage(msg);
            scrollToBottom();
        }
    });

    socket.on('message_error', (data) => {
        showToast(data.error, true);
    });
    
    socket.on('receive_dm_request', async () => {
        showToast("New DM request received!");
        await loadDmRequests();
    });

    socket.on('receive_group_message', (msg) => {
        if (String(currentChannelId).startsWith('group_') && currentChannelId.split('_')[1] == msg.group_id) {
            renderMessage(msg);
            scrollToBottom();
        } else {
            // Update unread badge or show toast
            showToast(`New message in group from ${msg.sender_name}`);
            const tEl = document.getElementById(`channel-group-${msg.group_id}`);
            if(tEl && !tEl.querySelector('.badge')) {
                tEl.innerHTML += ` <span class="badge">!</span>`;
            }
        }
    });

    await loadFavorites();
    await loadUsers();
    await loadThreads();
    await loadGroups();
    await loadDmRequests();
    await selectChannel('public', null);
}

// --- Data Loading & Rendering ---
async function loadFavorites() {
    const res = await fetch('/api/favorites', { headers: { 'X-User-Id': currentUser.id } });
    favorites = await res.json();
}

async function loadUsers() {
    const response = await fetch('/api/users');
    allUsers = await response.json();
    renderSidebarLists();
}

async function loadThreads() {
    const res = await fetch('/api/threads', { headers: { 'X-User-Id': currentUser.id } });
    const threads = await res.json();
    
    threadList.innerHTML = '';
    threads.forEach(t => {
        const div = document.createElement('div');
        div.className = 'channel-item';
        div.id = `channel-thread-${t.id}`;
        div.innerHTML = `<span class="hash">💬</span> ${t.title}`;
        div.onclick = () => selectChannel(`thread_${t.id}`, t.title);
        threadList.appendChild(div);
    });
}

async function loadGroups() {
    const res = await fetch('/api/groups', { headers: { 'X-User-Id': currentUser.id } });
    const groups = await res.json();
    
    groupList.innerHTML = '';
    groups.forEach(g => {
        const div = document.createElement('div');
        div.className = 'channel-item';
        div.id = `channel-group-${g.id}`;
        div.innerHTML = `<span class="hash">👥</span> ${g.name}`;
        div.onclick = () => selectChannel(`group_${g.id}`, g.name);
        groupList.appendChild(div);
    });
}

function renderSidebarLists() {
    userList.innerHTML = '';
    favoritesList.innerHTML = '';
    
    allUsers.forEach(user => {
        if (user.id === currentUser.id) return;
        
        const isFav = favorites.includes(user.id);
        const unread = unreadCounts[user.id] || 0;
        const badgeHTML = unread > 0 ? `<span class="badge">${unread}</span>` : '';
        
        const html = `
            <div class="user-icon" style="width:24px;height:24px;font-size:10px;background:${user.icon_color || 'var(--accent)'}">${user.display_name.charAt(0).toUpperCase()}</div>
            <span>${user.display_name}</span>
            ${badgeHTML}
        `;
        
        const div = document.createElement('div');
        div.className = 'channel-item';
        div.id = `channel-user-${user.id}`;
        div.innerHTML = html;
        div.onclick = () => selectChannel(user.id, user.display_name);
        
        if (isFav) {
            favoritesList.appendChild(div);
        } else {
            userList.appendChild(div);
        }
    });
}

// --- Channel Selection ---
window.selectChannel = async function(id, name) {
    if (String(currentChannelId).startsWith('thread_')) {
        socket.emit('leave_thread', { thread_id: currentChannelId.split('_')[1] });
    } else if (String(currentChannelId).startsWith('group_')) {
        socket.emit('leave_group', { group_id: currentChannelId.split('_')[1] });
    }
    
    currentChannelId = id;
    
    // UI Updates
    document.querySelectorAll('.channel-item').forEach(el => el.classList.remove('active'));
    headerActions.innerHTML = '';
    
    if (id === 'public') {
        document.getElementById('channel-public').classList.add('active');
        chatTitle.textContent = 'Public Chat';
        chatSubtitle.textContent = 'Protected by AI Privacy Filter';
        headerIcon.textContent = '#';
        messageInput.placeholder = 'Message #Public Chat';
        await loadMessages('/api/messages/public');
    } else if (String(id).startsWith('thread_')) {
        const threadId = id.split('_')[1];
        const tEl = document.getElementById(`channel-thread-${threadId}`);
        if(tEl) tEl.classList.add('active');
        socket.emit('join_thread', { thread_id: threadId });
        chatTitle.textContent = name;
        chatSubtitle.textContent = 'Discussion Thread';
        headerIcon.textContent = '💬';
        messageInput.placeholder = `Message Thread`;
        await loadMessages(`/api/threads/${threadId}/messages`);
    } else if (String(id).startsWith('group_')) {
        const groupId = id.split('_')[1];
        const tEl = document.getElementById(`channel-group-${groupId}`);
        if(tEl) {
            tEl.classList.add('active');
            const badge = tEl.querySelector('.badge');
            if(badge) badge.remove();
        }
        socket.emit('join_group', { group_id: groupId });
        chatTitle.textContent = name;
        chatSubtitle.textContent = 'Group Chat';
        headerIcon.textContent = '👥';
        messageInput.placeholder = `Message ${name}`;
        
        headerActions.innerHTML = `<button id="group-info-btn" class="btn-small">Members / Info</button>`;
        document.getElementById('group-info-btn').onclick = () => openGroupInfo(groupId, name);
        
        await loadMessages(`/api/groups/${groupId}/messages`);
    } else {
        // DM
        unreadCounts[id] = 0; // Clear unread
        renderSidebarLists(); // Re-render to clear badge
        
        const uEl = document.getElementById(`channel-user-${id}`);
        if(uEl) uEl.classList.add('active');
        
        chatTitle.textContent = name;
        chatSubtitle.textContent = 'Direct Message';
        headerIcon.textContent = '@';
        messageInput.placeholder = `Message @${name}`;
        
        // Add Fav Button
        const isFav = favorites.includes(id);
        headerActions.innerHTML = `<button id="header-fav-btn" class="fav-btn ${isFav ? 'active' : ''}">★</button>`;
        document.getElementById('header-fav-btn').onclick = () => toggleFavorite(id);
        
        await loadMessages(`/api/messages/private/${id}`);
    }
}

async function toggleFavorite(userId) {
    const res = await fetch(`/api/favorites/${userId}`, {
        method: 'POST',
        headers: { 'X-User-Id': currentUser.id }
    });
    const data = await res.json();
    if (data.is_favorite) {
        favorites.push(userId);
    } else {
        favorites = favorites.filter(id => id !== userId);
    }
    const btn = document.getElementById('header-fav-btn');
    if(btn) {
        btn.className = `fav-btn ${data.is_favorite ? 'active' : ''}`;
    }
    renderSidebarLists();
}

async function loadMessages(endpoint) {
    const response = await fetch(endpoint, {
        headers: { 'X-User-Id': currentUser.id }
    });
    const messages = await response.json();
    
    messagesContainer.innerHTML = '';
    messages.forEach(msg => renderMessage(msg));
    scrollToBottom();
}

// --- Message Handling ---
function handleIncomingMessage(msg) {
    const isPublicMsg = !msg.recipient_id;
    const isCurrentPublicChannel = currentChannelId === 'public';
    const isPrivateForMe = msg.recipient_id === currentUser.id;
    const isPrivateFromMe = msg.sender_id === currentUser.id;
    const isCurrentDMChannel = currentChannelId === msg.sender_id || currentChannelId === msg.recipient_id;

    if (isPublicMsg) {
        if (isCurrentPublicChannel) {
            renderMessage(msg);
            scrollToBottom();
        } else {
            // Check for mentions in public if we are not in public channel
            checkMentionNotification(msg);
        }
    } else if (isPrivateForMe || isPrivateFromMe) {
        if (isCurrentDMChannel && !String(currentChannelId).startsWith('thread_')) {
            renderMessage(msg);
            scrollToBottom();
        } else if (isPrivateForMe) {
            // Increment unread badge
            unreadCounts[msg.sender_id] = (unreadCounts[msg.sender_id] || 0) + 1;
            renderSidebarLists();
            showToast(`New DM from ${msg.sender_name}`);
        }
    }
}

function checkMentionNotification(msg) {
    // If message contains @MyDisplayName or @MyUsername
    const myName = currentUser.display_name.toLowerCase();
    const myUser = currentUser.username.toLowerCase();
    const content = msg.content.toLowerCase();
    if (content.includes(`@${myName}`) || content.includes(`@${myUser}`)) {
        showToast(`You were mentioned in Public Chat by ${msg.sender_name}`);
    }
}

function formatContent(text) {
    let escaped = text.replace(/[&<>'"]/g, 
        tag => ({
            '&': '&amp;', '<': '&lt;', '>': '&gt;', "'": '&#39;', '"': '&quot;'
        }[tag] || tag)
    );
    // Format Bold
    escaped = escaped.replace(/\*\*([^\*]+)\*\*/g, '<strong>$1</strong>');
    
    // Format Mentions
    escaped = escaped.replace(/@([a-zA-Z0-9_]+)/g, (match, p1) => {
        const isMe = p1.toLowerCase() === currentUser.display_name.toLowerCase() || p1.toLowerCase() === currentUser.username.toLowerCase();
        return `<span class="mention ${isMe ? 'me' : ''}">${match}</span>`;
    });
    
    // Format Tags - replace with span calling searchHashtag
    // Using negative lookbehind or space to avoid matching HTML entities like &#39;
    escaped = escaped.replace(/(^|\s)#([a-zA-Z0-9_]+)/g, '$1<span class="hashtag" onclick="searchHashtag(\'$2\')">#$2</span>');
    
    return escaped;
}

function renderMessageElement(msg) {
    const date = new Date(msg.timestamp + 'Z');
    const timeString = isNaN(date.getTime()) ? msg.timestamp : date.toLocaleTimeString([], {hour: '2-digit', minute:'2-digit'});
    
    const div = document.createElement('div');
    div.className = 'message';
    div.innerHTML = `
        <div class="message-avatar cursor-pointer" style="background:${msg.icon_color || 'var(--accent)'}" onclick="openOtherProfile(${msg.sender_id})">${msg.sender_name.charAt(0).toUpperCase()}</div>
        <div class="message-content">
            <div class="message-header">
                <span class="message-author cursor-pointer" onclick="openOtherProfile(${msg.sender_id})">${msg.sender_name}</span>
                <span class="message-timestamp">${timeString}</span>
            </div>
            <div class="message-text">${formatContent(msg.content)}</div>
        </div>
    `;
    return div;
}

function renderMessage(msg) {
    const div = renderMessageElement(msg);
    messagesContainer.appendChild(div);
}

function scrollToBottom() {
    messagesContainer.scrollTop = messagesContainer.scrollHeight;
}

function showToast(message, isError=false) {
    const toast = document.createElement('div');
    toast.className = 'toast';
    if(isError) toast.style.borderLeftColor = 'var(--danger)';
    toast.textContent = message;
    notificationsContainer.appendChild(toast);
    setTimeout(() => {
        if(toast.parentElement) toast.remove();
    }, 4500);
}

// --- Submit ---
chatForm.addEventListener('submit', (e) => {
    e.preventDefault();
    const content = messageInput.value.trim();
    if (!content) return;

    if (String(currentChannelId).startsWith('thread_')) {
        socket.emit('send_thread_message', {
            sender_id: currentUser.id,
            thread_id: currentChannelId.split('_')[1],
            content: content
        });
    } else if (String(currentChannelId).startsWith('group_')) {
        socket.emit('send_group_message', {
            sender_id: currentUser.id,
            group_id: currentChannelId.split('_')[1],
            content: content
        });
    } else {
        socket.emit('send_message', {
            sender_id: currentUser.id,
            recipient_id: currentChannelId === 'public' ? null : currentChannelId,
            content: content
        });
    }

    messageInput.value = '';
});
