/* ============================================================
   知时节 - AI助手 (ai.js)
   右下角悬浮聊天窗口，模拟AI回复
   ============================================================ */

const AI = {
  /** 聊天窗口是否打开 */
  isOpen: false,

  /**
   * 切换聊天窗口显示/隐藏
   */
  toggle() {
    this.isOpen = !this.isOpen;
    const windowEl = document.getElementById('aiChatWindow');
    const fab = document.getElementById('aiFab');
    if (!windowEl || !fab) return;

    if (this.isOpen) {
      windowEl.style.display = 'flex';
      fab.style.display = 'none';
      const input = document.getElementById('aiChatInput');
      if (input) input.focus();
    } else {
      windowEl.style.display = 'none';
      fab.style.display = 'flex';
    }
  },

  /**
   * 发送消息
   */
  async send() {
    const input = document.getElementById('aiChatInput');
    const messages = document.getElementById('aiChatMessages');
    if (!input || !messages) return;
    const content = input.value.trim();
    if (!content) return;

    // 添加用户消息
    this._addMessage('user', content);
    input.value = '';

    // 显示加载动画
    const typingId = this._addTyping();

    try {
      // 模拟0.5-1秒延迟
      const delay = 500 + Math.random() * 500;
      await new Promise(resolve => setTimeout(resolve, delay));

      // 移除加载动画
      this._removeTyping(typingId);

      // 尝试调用API
      try {
        const res = await API.ai.chat(content);
        this._addMessage('bot', res.reply || '服务繁忙，请稍后再试');
      } catch (e) {
        this._addMessage('bot', '服务繁忙，请稍后再试');
      }
    } catch (e) {
      this._removeTyping(typingId);
      this._addMessage('bot', '服务繁忙，请稍后再试');
    }
  },

  /**
   * 添加消息
   */
  _addMessage(type, content) {
    const messages = document.getElementById('aiChatMessages');
    if (!messages) return;
    const div = document.createElement('div');
    div.className = `ai-msg ${type}`;
    div.textContent = content;
    messages.appendChild(div);
    messages.scrollTop = messages.scrollHeight;
  },

  /**
   * 添加加载动画
   * @returns {string} 元素ID
   */
  _addTyping() {
    const messages = document.getElementById('aiChatMessages');
    if (!messages) return null;
    const id = 'aiTyping' + Date.now();
    const div = document.createElement('div');
    div.id = id;
    div.className = 'ai-msg bot';
    div.innerHTML = '<div class="ai-typing"><span></span><span></span><span></span></div>';
    messages.appendChild(div);
    messages.scrollTop = messages.scrollHeight;
    return id;
  },

  /**
   * 移除加载动画
   */
  _removeTyping(id) {
    if (!id) return;
    const el = document.getElementById(id);
    if (el) el.remove();
  }
};