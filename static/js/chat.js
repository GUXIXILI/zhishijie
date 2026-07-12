/* ============================================================
   知时节 - 聊天系统 (chat.js)
   世界聊天 / 组队聊天 / 私聊 / WebSocket
   ============================================================ */

const Chat = {
  /** WebSocket 实例 */
  ws: null,
  /** 当前频道类型 */
  channelType: 'world',
  /** 当前频道ID */
  channelId: 'world',
  /** 消息列表 */
  messages: [],
  /** 待发送消息队列（WebSocket 未连接时暂存） */
  pendingMessages: [],
  /** 当前 WebSocket 连接使用的 token，用于检测登录态变化 */
  wsToken: null,

  /**
   * 渲染聊天列表页
   */
  renderList() {
    const main = document.getElementById('mainContent');
    main.innerHTML = `
      <div class="chat-list-page">
        <h2 style="margin-bottom:20px;">💬 聊天</h2>
        <div class="chat-list-item" onclick="App.navigate('/chat/world')">
          <div class="chat-list-icon">🌍</div>
          <div class="chat-list-info">
            <div class="chat-list-name">世界聊天</div>
            <div class="chat-list-preview">公共聊天频道</div>
          </div>
        </div>
        <h3 style="margin:20px 0 12px;font-size:0.9rem;color:var(--text-disabled);">好友私聊</h3>
        <div id="friendChatList"></div>
        <div id="privateChatSearch" style="margin-top:12px;"></div>
      </div>
    `;
    this._loadFriends();
  },

  /**
   * 加载好友列表
   */
  async _loadFriends() {
    const list = document.getElementById('friendChatList');
    const searchArea = document.getElementById('privateChatSearch');
    const user = App.getUser();
    if (!user) {
      list.innerHTML = '<div class="empty-state"><p>请登录后查看好友</p></div>';
      return;
    }

    try {
      const data = await API.friends.getList();
      const friends = Array.isArray(data) ? data : (data.friends || []);
      if (friends.length === 0) {
        list.innerHTML = '<div class="empty-state" style="padding:20px;"><p>暂无好友</p></div>';
      } else {
        list.innerHTML = friends.map(f => `
          <div class="chat-list-item" onclick="App.navigate('/chat/private/${f.id}')">
            <div class="chat-list-icon">${f.avatar ? `<img src="${Utils.sanitizeUrl(f.avatar)}" style="width:100%;height:100%;border-radius:50%;object-fit:cover;">` : '👤'}</div>
            <div class="chat-list-info">
              <div class="chat-list-name">${Utils.escapeHtml(f.name)}</div>
              <div class="chat-list-preview">${Utils.escapeHtml(f.school_name || '')}</div>
            </div>
          </div>
        `).join('');
      }

      // 搜索用户
      searchArea.innerHTML = `
        <h3 style="margin:20px 0 12px;font-size:0.9rem;color:var(--text-disabled);">搜索用户</h3>
        <div class="friend-search">
          <input type="text" id="friendSearchInput" placeholder="输入用户名或UID搜索" onkeydown="if(event.key==='Enter')Chat.searchUser()">
          <button class="btn btn-primary btn-sm" onclick="Chat.searchUser()">搜索</button>
        </div>
        <div id="userSearchResult"></div>
      `;
    } catch (err) {
      list.innerHTML = `<div class="empty-state"><p>加载好友失败</p></div>`;
    }
  },

  /**
   * 搜索用户
   */
  async searchUser() {
    const keyword = document.getElementById('friendSearchInput').value.trim();
    if (!keyword) { Toast.warning('请输入搜索关键词'); return; }

    const resultArea = document.getElementById('userSearchResult');
    resultArea.innerHTML = '<div class="loading-spinner"><div class="spinner"></div></div>';

    try {
      const data = await API.friends.search(keyword);
      const users = Array.isArray(data) ? data : (data.users || []);
      if (users.length === 0) {
        resultArea.innerHTML = '<div class="empty-state" style="padding:20px;"><p>未找到用户</p></div>';
        return;
      }
      resultArea.innerHTML = `
        <div class="user-search-result">
          ${users.map(u => `
            <div class="user-result-item flex-between">
              <div class="flex gap-1" style="align-items:center;">
                <div style="width:36px;height:36px;border-radius:50%;background:var(--bg-input);overflow:hidden;">
                  ${u.avatar ? `<img src="${Utils.sanitizeUrl(u.avatar)}" style="width:100%;height:100%;object-fit:cover;">` : '👤'}
                </div>
                <div>
                  <div style="font-size:0.85rem;font-weight:600;">${Utils.escapeHtml(u.name)}</div>
                  <div style="font-size:0.72rem;color:var(--text-disabled);">${Utils.escapeHtml(u.school_name || '')}</div>
                </div>
              </div>
              <div class="flex gap-1">
                <button class="btn btn-primary btn-sm" onclick="Chat.sendFriendRequest(${u.id})">加好友</button>
                <button class="btn btn-ghost btn-sm" onclick="App.navigate('/chat/private/${u.id}')">私聊</button>
              </div>
            </div>
          `).join('')}
        </div>
      `;
    } catch (err) {
      resultArea.innerHTML = `<div class="empty-state"><p>搜索失败</p></div>`;
    }
  },

  /**
   * 发送好友请求
   */
  async sendFriendRequest(uid) {
    try {
      await API.friends.sendRequest(uid);
      Toast.success('好友请求已发送');
    } catch (err) {
      Toast.error(err.message);
    }
  },

  /**
   * 渲染聊天页面
   * @param {string} channelType - world | team | private
   * @param {string} channelId - 频道ID
   */
  render(channelType, channelId) {
    this.channelType = channelType;
    this.channelId = channelId || channelType;
    this.messages = [];

    const main = document.getElementById('mainContent');
    const titles = {
      world: '🌍 世界聊天',
      team: '👥 队伍聊天',
      private: '💬 私聊'
    };

    main.innerHTML = `
      <div class="chat-page">
        <div class="chat-header">
          <button class="btn-back" onclick="App.navigate('/chat/world')">←</button>
          <h2>${titles[channelType] || '聊天'}</h2>
          <span class="chat-participants" id="chatParticipants"></span>
        </div>
        <div class="chat-messages" id="chatMessages">
          <div class="loading-spinner"><div class="spinner"></div></div>
        </div>
        <div class="chat-input-area">
          <input type="text" id="chatInput" placeholder="输入消息..." onkeydown="if(event.key==='Enter')Chat.send()">
          <button onclick="Chat.send()">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 2L11 13"/><path d="M22 2l-7 20-4-9-9-4 20-7z"/></svg>
          </button>
        </div>
      </div>
    `;

    this._loadHistory();
    this._connectWebSocket();
  },

  /**
   * 加载聊天历史
   */
  async _loadHistory() {
    try {
      const data = await API.chat.getHistory(this.channelType, this.channelId);
      this.messages = Array.isArray(data) ? data : (data.messages || data.items || []);
      this._renderMessages();
    } catch (err) {
      this.messages = [];
      this._renderMessages();
    }
  },

  /**
   * 渲染消息
   */
  _renderMessages() {
    const container = document.getElementById('chatMessages');
    if (!container) return;

    const currentUser = App.getUser();
    if (this.messages.length === 0) {
      container.innerHTML = '<div class="empty-state"><p>暂无消息</p></div>';
      return;
    }

    container.innerHTML = this.messages.map(msg => {
      if (msg.type === 'system') {
        return `<div class="chat-system-msg">${Utils.escapeHtml(msg.content)}</div>`;
      }
      // 后端广播使用 sender_uid，历史消息可能使用 sender_id，统一取发送者标识
      const senderId = msg.sender_id || msg.sender_uid || '';
      const isSelf = currentUser && String(senderId) === String(currentUser.id);
      const senderName = isSelf ? '' : `<div class="chat-msg-sender">${Utils.escapeHtml(msg.sender_name || '')}</div>`;
      const avHtml = msg.sender_avatar
        ? `<img src="${Utils.sanitizeUrl(msg.sender_avatar)}" alt="">`
        : '👤';
      return `
        <div class="chat-message ${isSelf ? 'self' : 'other'}">
          <div class="chat-msg-avatar">${avHtml}</div>
          <div>
            ${senderName}
            <div class="chat-msg-bubble">${Utils.escapeHtml(msg.content)}</div>
            <div class="chat-msg-time">${Utils.timeAgo(msg.created_at)}</div>
          </div>
        </div>
      `;
    }).join('');

    // 滚动到底部
    container.scrollTop = container.scrollHeight;
  },

  /**
   * 连接 WebSocket（复用全局单例）
   */
  _connectWebSocket() {
    this._ensureWebSocketConnected();
    this._joinChannel(this.channelType, this.channelId);
  },

  /**
   * 确保全局 WebSocket 单例已连接
   */
  _ensureWebSocketConnected(channelType = this.channelType, channelId = this.channelId) {
    // 未指定频道时默认使用世界聊天（兼容全局浮动聊天入口）
    if (channelType && channelId) {
      this.channelType = channelType;
      this.channelId = channelId;
    } else if (!this.channelType || !this.channelId) {
      this.channelType = 'world';
      this.channelId = 'world';
    }

    const token = API.getToken();

    // 若已连接但 token 发生变化（如切换账号登录），关闭旧连接重新建立
    if (this.ws && (this.ws.readyState === WebSocket.OPEN || this.ws.readyState === WebSocket.CONNECTING)) {
      if (this.wsToken === token) {
        return;
      }
      this.ws.close();
    }

    if (this.ws) {
      this.ws.close();
    }
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
    const wsUrl = `${protocol}//${window.location.host}/api/chat/ws?token=${encodeURIComponent(token || '')}&channel_type=${encodeURIComponent(this.channelType)}&channel_id=${encodeURIComponent(this.channelId)}`;

    this.ws = new WebSocket(wsUrl);

    this.ws.onopen = () => {
      // 重新加入当前活跃频道
      if (this.channelType && this.channelId) {
        this._joinChannel(this.channelType, this.channelId);
      }
      // 发送连接前暂存的消息
      this._flushPendingMessages();
    };

    this.ws.onmessage = (event) => {
      try {
        const msg = JSON.parse(event.data);
        if (msg.type === 'message') {
          // 分发给当前页面聊天窗口
          if (this.channelType && msg.channel_type === this.channelType &&
              String(msg.channel_id) === String(this.channelId)) {
            this.messages.push(msg);
            this._renderMessages();
          }
          // 分发给全局浮动聊天
          if (typeof ChatFloat !== 'undefined' && ChatFloat.isInitialized &&
              msg.channel_type === ChatFloat.channelType &&
              String(msg.channel_id) === String(ChatFloat.channelId)) {
            ChatFloat.handleMessage(msg);
          }
        }
      } catch (e) {
        // 忽略非JSON消息
      }
    };

    this.ws.onerror = () => {
      console.warn('WebSocket 连接失败');
    };

    this.ws.onclose = () => {
      // 连接关闭，由调用方按需重连
    };
  },

  /**
   * 加入指定频道
   */
  _joinChannel(channelType, channelId) {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) return;
    const joinMsg = JSON.stringify({
      action: 'join',
      channel_type: channelType,
      channel_id: channelId
    });
    this.ws.send(joinMsg);
  },

  /**
   * 发送消息（从全屏聊天输入框读取内容）
   */
  send() {
    const input = document.getElementById('chatInput');
    if (!input) return;
    const content = input.value.trim();
    if (!content) return;

    if (this.sendMessage(content)) {
      input.value = '';
    }
  },

  /**
   * 发送指定内容的消息（全屏聊天与浮动聊天复用）
   * @param {string} content - 消息内容
   * @param {string} [channelType] - 目标频道类型，默认当前频道
   * @param {string} [channelId] - 目标频道ID，默认当前频道
   * @returns {boolean} 是否成功入队或直接发送
   */
  sendMessage(content, channelType, channelId) {
    const user = App.getUser();
    if (!user) {
      Toast.warning('请先登录');
      return false;
    }

    const targetType = channelType || this.channelType || 'world';
    const targetId = channelId || this.channelId || targetType;

    // 保存当前活跃频道，避免发送过程中被临时频道覆盖
    const prevType = this.channelType;
    const prevId = this.channelId;

    this._ensureWebSocketConnected(targetType, targetId);

    if (this.ws && this.ws.readyState === WebSocket.OPEN) {
      this._joinChannel(targetType, targetId);
      const msg = JSON.stringify({
        action: 'message',
        channel_type: targetType,
        channel_id: targetId,
        content: content
      });
      this.ws.send(msg);
      // 恢复活跃频道
      this.channelType = prevType;
      this.channelId = prevId;
      return true;
    }

    // 连接尚未建立，将消息入队等待 onopen 后发送
    this.pendingMessages.push({ content, channelType: targetType, channelId: targetId });
    // 恢复活跃频道
    this.channelType = prevType;
    this.channelId = prevId;
    Toast.warning('正在重新连接...');
    return true;
  },

  /**
   * 冲洗待发送消息队列（WebSocket 连接成功后调用）
   */
  _flushPendingMessages() {
    if (!this.ws || this.ws.readyState !== WebSocket.OPEN) return;
    while (this.pendingMessages.length > 0) {
      const item = this.pendingMessages.shift();
      this.sendMessage(item.content, item.channelType, item.channelId);
    }
  },

  /**
   * 清理当前页面聊天状态（保留全局 WebSocket 单例，供浮动聊天复用）
   */
  cleanup() {
    this.channelType = null;
    this.channelId = null;
    this.messages = [];
  }
};

/* ============================================================
   全局浮动世界聊天组件 (ChatFloat)
   左下角悬浮入口，独立于主内容区渲染
   ============================================================ */

const ChatFloat = {
  /** 是否已初始化 */
  isInitialized: false,
  /** 浮动窗口是否展开 */
  isOpen: false,
  /** 浮动聊天固定频道：世界聊天 */
  channelType: 'world',
  channelId: 'world',
  /** 消息列表 */
  messages: [],
  /** 未读消息数 */
  unreadCount: 0,
  /** 容器元素 */
  container: null,

  /**
   * 初始化浮动聊天组件
   */
  init() {
    this.container = document.getElementById('globalChatFloat');
    if (!this.container) return;

    this._render();
    this.isInitialized = true;

    if (App.isLoggedIn()) {
      this._loadHistory();
      // 复用全局单例 WebSocket，并显式指定浮动聊天固定世界频道
      Chat._ensureWebSocketConnected(this.channelType, this.channelId);
      if (Chat.ws && Chat.ws.readyState === WebSocket.OPEN) {
        Chat._joinChannel(this.channelType, this.channelId);
      }
    } else {
      // 未登录时不请求历史、不建立 WebSocket，仅渲染登录提示
      this.messages = [];
      this._renderMessages();
    }
  },

  /**
   * 渲染浮动聊天 DOM
   */
  _render() {
    const isLoggedIn = App.isLoggedIn();
    const loginPrompt = `
      <div class="empty-state" style="padding:30px 16px;text-align:center;">
        <p>请登录后参与世界聊天</p>
        <button class="btn btn-primary btn-sm" onclick="App.navigate('/login')" style="margin-top:12px;">去登录</button>
      </div>
    `;
    this.container.innerHTML = `
      <button class="chat-float-fab" id="chatFloatFab" onclick="ChatFloat.toggle()" title="世界聊天">
        <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
          <circle cx="12" cy="12" r="10"/>
          <path d="M2 12h20"/>
          <path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>
        </svg>
        <span class="chat-float-badge" id="chatFloatBadge" style="display:none">0</span>
      </button>
      <div class="chat-float-window" id="chatFloatWindow" style="display:none">
        <div class="chat-float-header">
          <div class="chat-float-title">
            <span>🌍</span>
            <span>世界聊天</span>
          </div>
          <div class="chat-float-actions">
            <button class="chat-float-action-btn" onclick="App.navigate('/chat/world')" title="展开全屏">⛶</button>
            <button class="chat-float-action-btn" onclick="ChatFloat.toggle()" title="收起">−</button>
          </div>
        </div>
        <div class="chat-float-messages" id="chatFloatMessages">
          ${isLoggedIn ? '<div class="loading-spinner"><div class="spinner"></div></div>' : loginPrompt}
        </div>
        ${isLoggedIn ? `
        <div class="chat-float-input-area">
          <input type="text" id="chatFloatInput" placeholder="输入消息..." onkeydown="if(event.key==='Enter')ChatFloat.send()">
          <button onclick="ChatFloat.send()" title="发送">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <path d="M22 2L11 13"/>
              <path d="M22 2l-7 20-4-9-9-4 20-7z"/>
            </svg>
          </button>
        </div>
        ` : ''}
      </div>
    `;
  },

  /**
   * 展开 / 收起浮动窗口
   */
  toggle() {
    const isLoggedIn = App.isLoggedIn();
    if (!isLoggedIn) {
      Toast.warning('请先登录');
      // 不自动跳转，继续展开浮窗以显示登录提示
    }

    this.isOpen = !this.isOpen;
    const win = document.getElementById('chatFloatWindow');
    const fab = document.getElementById('chatFloatFab');
    if (!win || !fab) return;

    win.style.display = this.isOpen ? 'flex' : 'none';
    fab.classList.toggle('active', this.isOpen);

    if (this.isOpen) {
      // 清空未读并重新渲染内容区
      this.unreadCount = 0;
      this._updateBadge();
      this._renderMessages();
      if (isLoggedIn) {
        setTimeout(() => {
          const input = document.getElementById('chatFloatInput');
          if (input) input.focus();
        }, 100);
      }
    }
  },

  /**
   * 加载世界聊天历史
   */
  async _loadHistory() {
    // 未登录时不请求历史，避免触发全局登录跳转
    if (!App.isLoggedIn()) {
      this.messages = [];
      this._renderMessages();
      return;
    }
    try {
      const data = await API.chat.getHistory(this.channelType, this.channelId);
      this.messages = Array.isArray(data) ? data : (data.messages || data.items || []);
      this._renderMessages();
    } catch (err) {
      console.warn('加载聊天历史失败', err);
      this.messages = [];
      this._renderMessages();
    }
  },

  /**
   * 渲染浮动聊天消息列表
   */
  _renderMessages() {
    const container = document.getElementById('chatFloatMessages');
    if (!container) return;

    if (!App.isLoggedIn()) {
      container.innerHTML = `
        <div class="empty-state" style="padding:30px 16px;text-align:center;">
          <p>请登录后参与世界聊天</p>
          <button class="btn btn-primary btn-sm" onclick="App.navigate('/login')" style="margin-top:12px;">去登录</button>
        </div>
      `;
      return;
    }

    const currentUser = App.getUser();
    if (this.messages.length === 0) {
      container.innerHTML = '<div class="empty-state" style="padding:30px 16px;"><p>暂无消息，快来发言吧～</p></div>';
      this._scrollToBottom();
      return;
    }

    container.innerHTML = this.messages.map(msg => {
      if (msg.type === 'system') {
        return `<div class="chat-float-system-msg">${Utils.escapeHtml(msg.content)}</div>`;
      }
      // 后端广播使用 sender_uid，历史消息可能使用 sender_id，统一取发送者标识
      const senderId = msg.sender_id || msg.sender_uid || '';
      const isSelf = currentUser && String(senderId) === String(currentUser.id);
      const senderName = isSelf ? '' : `<div class="chat-float-msg-sender">${Utils.escapeHtml(msg.sender_name || '')}</div>`;
      const avHtml = msg.sender_avatar ? `<img src="${Utils.sanitizeUrl(msg.sender_avatar)}" alt="">` : '👤';
      return `
        <div class="chat-float-message ${isSelf ? 'self' : 'other'}">
          <div class="chat-float-msg-avatar">${avHtml}</div>
          <div>
            ${senderName}
            <div class="chat-float-msg-bubble">${Utils.escapeHtml(msg.content)}</div>
            <div class="chat-float-msg-time">${Utils.timeAgo(msg.created_at)}</div>
          </div>
        </div>
      `;
    }).join('');

    this._scrollToBottom();
  },

  /**
   * 滚动到底部
   */
  _scrollToBottom() {
    const container = document.getElementById('chatFloatMessages');
    if (container && this.isOpen) {
      container.scrollTop = container.scrollHeight;
    }
  },

  /**
   * 接收到新消息时的处理入口（由 Chat.ws.onmessage 分发）
   * @param {object} msg - WebSocket 消息
   */
  handleMessage(msg) {
    this.messages.push(msg);
    this._renderMessages();
    if (!this.isOpen) {
      this.unreadCount++;
      this._updateBadge();
    }
  },

  /**
   * 更新未读消息徽章
   */
  _updateBadge() {
    const badge = document.getElementById('chatFloatBadge');
    if (!badge) return;
    if (this.unreadCount > 0) {
      badge.textContent = this.unreadCount > 99 ? '99+' : this.unreadCount;
      badge.style.display = 'flex';
    } else {
      badge.style.display = 'none';
    }
  },

  /**
   * 发送消息（复用 Chat.sendMessage，保持频道与 WebSocket 单例一致）
   */
  send() {
    const input = document.getElementById('chatFloatInput');
    if (!input) return;
    const content = input.value.trim();
    if (!content) return;

    if (Chat.sendMessage(content, this.channelType, this.channelId)) {
      input.value = '';
    }
  }
};