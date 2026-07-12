/* ============================================================
   知时节 - 后台管理 (admin.js)
   用户管理 / 活动管理 / 日历管理 / 举报处理 / 信誉分
   ============================================================ */

const Admin = {
  /** 当前标签页 */
  currentTab: 'users',

  /**
   * 渲染后台管理页
   */
  render() {
    const user = App.getUser();
    if (!user || user.role !== 'admin') {
      Toast.error('无权访问后台管理');
      App.navigate('/calendar');
      return;
    }

    const main = document.getElementById('mainContent');
    main.innerHTML = `
      <div class="admin-page">
        <h2 style="margin-bottom:20px;">⚙️ 后台管理</h2>
        <div class="admin-tabs">
          <button class="admin-tab ${this.currentTab === 'users' ? 'active' : ''}" onclick="Admin.switchTab('users')">用户管理</button>
          <button class="admin-tab ${this.currentTab === 'activities' ? 'active' : ''}" onclick="Admin.switchTab('activities')">活动管理</button>
          <button class="admin-tab ${this.currentTab === 'calendar' ? 'active' : ''}" onclick="Admin.switchTab('calendar')">默认日历</button>
          <button class="admin-tab ${this.currentTab === 'reports' ? 'active' : ''}" onclick="Admin.switchTab('reports')">举报处理</button>
          <button class="admin-tab ${this.currentTab === 'reputation' ? 'active' : ''}" onclick="Admin.switchTab('reputation')">信誉分记录</button>
        </div>
        <div class="admin-content" id="adminContent">
          <div class="loading-spinner"><div class="spinner"></div></div>
        </div>
      </div>
    `;

    this._loadTab(this.currentTab);
  },

  /**
   * 切换标签页
   */
  switchTab(tab) {
    this.currentTab = tab;
    document.querySelectorAll('.admin-tab').forEach(btn => {
      btn.classList.toggle('active', btn.textContent.trim().includes(this._getTabName(tab)));
    });
    this._loadTab(tab);
  },

  _getTabName(tab) {
    const names = { users: '用户管理', activities: '活动管理', calendar: '默认日历', reports: '举报处理', reputation: '信誉分记录' };
    return names[tab] || '';
  },

  /**
   * 加载标签页内容
   */
  async _loadTab(tab) {
    const content = document.getElementById('adminContent');
    switch (tab) {
      case 'users': await this._renderUsers(); break;
      case 'activities': await this._renderActivities(); break;
      case 'calendar': await this._renderCalendarMgmt(); break;
      case 'reports': await this._renderReports(); break;
      case 'reputation': this._renderReputation(); break;
    }
  },

  /* ========== 用户管理 ========== */
  async _renderUsers() {
    const content = document.getElementById('adminContent');
    content.innerHTML = `
      <div class="admin-toolbar">
        <div class="search-box">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><path d="M21 21l-4.35-4.35"/></svg>
          <input type="text" id="userSearchInput" placeholder="搜索用户名/UID/手机号" onkeydown="if(event.key==='Enter')Admin._searchUsers()">
        </div>
        <select id="userRoleFilter" onchange="Admin._searchUsers()">
          <option value="">全部角色</option>
          <option value="student">学生</option>
          <option value="organizer">举办方</option>
          <option value="admin">管理员</option>
        </select>
        <button class="btn btn-primary btn-sm" onclick="Admin._searchUsers()">搜索</button>
      </div>
      <div id="userTableContainer"><div class="loading-spinner"><div class="spinner"></div></div></div>
    `;
    await this._searchUsers();
  },

  async _searchUsers() {
    const container = document.getElementById('userTableContainer');
    const keyword = document.getElementById('userSearchInput')?.value || '';
    const role = document.getElementById('userRoleFilter')?.value || '';

    try {
      const data = await API.admin.getUsers({ keyword, role });
      const users = Array.isArray(data) ? data : (data.items || []);
      container.innerHTML = `
        <table class="admin-table">
          <thead>
            <tr>
              <th>用户</th><th>角色</th><th>学校</th><th>信誉分</th><th>状态</th><th>注册时间</th><th>操作</th>
            </tr>
          </thead>
          <tbody>
            ${users.map(u => `
              <tr>
                <td>
                  <div class="user-cell">
                    <div style="width:28px;height:28px;border-radius:50%;background:var(--bg-input);overflow:hidden;flex-shrink:0;">
                      ${u.avatar ? `<img src="${Utils.sanitizeUrl(u.avatar)}" style="width:100%;height:100%;object-fit:cover;">` : '👤'}
                    </div>
                    <div>
                      <div style="font-weight:600;">${Utils.escapeHtml(u.name)}</div>
                      <div style="font-size:0.7rem;color:var(--text-disabled);">UID: ${u.id}</div>
                    </div>
                  </div>
                </td>
                <td><span class="tag ${u.role === 'admin' ? 'tag-warning' : ''}">${u.role || '学生'}</span></td>
                <td>${Utils.escapeHtml(u.school_name || '-')}</td>
                <td style="color:${u.reputation_score >= 80 ? 'var(--color-success)' : 'var(--color-danger)'}">${u.reputation_score || 100}</td>
                <td>${u.is_banned ? '<span class="tag tag-danger">已封禁</span>' : '<span class="tag tag-success">正常</span>'}</td>
                <td>${Utils.formatDate(u.created_at)}</td>
                <td>
                  <div class="actions-cell">
                    <button class="${u.is_banned ? 'btn-success-text' : 'btn-danger-text'}" onclick="Admin._toggleBan(${u.id}, ${!u.is_banned})">
                      ${u.is_banned ? '解封' : '封禁'}
                    </button>
                    <button onclick="Admin._editReputation(${u.id}, ${u.reputation_score || 100})">信誉分</button>
                    <button class="btn-danger-text" onclick="Admin._deleteUser(${u.id})">删除</button>
                  </div>
                </td>
              </tr>
            `).join('')}
          </tbody>
        </table>
        ${users.length === 0 ? '<div class="empty-state"><p>暂无数据</p></div>' : ''}
      `;
    } catch (err) {
      container.innerHTML = `<div class="empty-state"><p>加载失败：${Utils.escapeHtml(err.message)}</p></div>`;
    }
  },

  async _toggleBan(userId, ban) {
    const action = ban ? '封禁' : '解封';
    const confirmed = await Modal.confirm(action + '用户', `确定要${action}该用户吗？`);
    if (!confirmed) return;
    try {
      await API.admin.updateUser(userId, { is_banned: ban });
      Toast.success(`已${action}`);
      this._searchUsers();
    } catch (err) {
      Toast.error(err.message);
    }
  },

  _editReputation(userId, current) {
    Modal.show('修改信誉分', `
      <div class="form-group">
        <label class="form-label">当前信誉分：${current}</label>
        <input type="number" class="form-input" id="repInput" value="${current}" min="0" max="100">
      </div>
    `, [{
      text: '取消', class: 'btn-ghost', onClick: () => {}
    }, {
      text: '保存', class: 'btn-primary',
      onClick: async () => {
        const val = parseInt(document.getElementById('repInput').value);
        if (isNaN(val) || val < 0 || val > 100) { Toast.warning('请输入0-100的值'); return; }
        try {
          await API.admin.updateUser(userId, { reputation_score: val });
          Toast.success('信誉分已更新');
          this._searchUsers();
        } catch (err) { Toast.error(err.message); }
      }
    }]);
  },

  async _deleteUser(userId) {
    const confirmed = await Modal.confirm('删除用户', '确定要删除该用户吗？此操作不可撤销！');
    if (!confirmed) return;
    try {
      await API.admin.deleteUser(userId);
      Toast.success('用户已删除');
      this._searchUsers();
    } catch (err) {
      Toast.error(err.message);
    }
  },

  /* ========== 活动管理 ========== */
  async _renderActivities() {
    const content = document.getElementById('adminContent');
    content.innerHTML = '<div class="loading-spinner"><div class="spinner"></div></div>';
    try {
      const data = await API.admin.getActivities();
      const activities = Array.isArray(data) ? data : (data.items || []);
      content.innerHTML = `
        <table class="admin-table">
          <thead>
            <tr><th>ID</th><th>标题</th><th>类型</th><th>时间</th><th>状态</th><th>操作</th></tr>
          </thead>
          <tbody>
            ${activities.map(a => {
              const status = Utils.getActivityStatus(a.start_date, a.end_date);
              const statusClass = { upcoming: 'tag', ongoing: 'tag-success', ended: 'tag-disabled' };
              const statusText = { upcoming: '未开始', ongoing: '进行中', ended: '已结束' };
              return `
                <tr>
                  <td>${a.id}</td>
                  <td>${Utils.escapeHtml(a.title)}</td>
                  <td>${Utils.escapeHtml(a.type || '-')}</td>
                  <td>${Utils.formatDate(a.start_date)} ~ ${Utils.formatDate(a.end_date)}</td>
                  <td><span class="${statusClass[status]}">${statusText[status]}</span></td>
                  <td>
                    <div class="actions-cell">
                      <button onclick="Admin._editActivity(${a.id})">编辑</button>
                      <button class="btn-danger-text" onclick="Admin._toggleActivityOnline(${a.id})">${a.is_offline ? '上线' : '下线'}</button>
                      <button class="btn-danger-text" onclick="Admin._deleteActivity(${a.id})">删除</button>
                    </div>
                  </td>
                </tr>
              `;
            }).join('')}
          </tbody>
        </table>
        ${activities.length === 0 ? '<div class="empty-state"><p>暂无活动</p></div>' : ''}
      `;
    } catch (err) {
      content.innerHTML = `<div class="empty-state"><p>加载失败</p></div>`;
    }
  },

  _editActivity(id) {
    Toast.info('编辑活动功能：跳转到活动编辑页');
    App.navigate(`/activity/${id}`);
  },

  async _toggleActivityOnline(id) {
    const confirmed = await Modal.confirm('操作确认', '确定要切换该活动的上下线状态吗？');
    if (!confirmed) return;
    try {
      await API.admin.updateActivity(id, {});
      Toast.success('操作成功');
      this._renderActivities();
    } catch (err) {
      Toast.error(err.message);
    }
  },

  async _deleteActivity(id) {
    const confirmed = await Modal.confirm('删除活动', '确定要删除该活动吗？');
    if (!confirmed) return;
    try {
      await API.admin.deleteActivity(id);
      Toast.success('活动已删除');
      this._renderActivities();
    } catch (err) {
      Toast.error(err.message);
    }
  },

  /* ========== 默认日历管理 ========== */
  async _renderCalendarMgmt() {
    const content = document.getElementById('adminContent');
    const now = new Date();
    try {
      const data = await API.calendar.getDefault(now.getFullYear(), now.getMonth() + 1);
      const activities = Array.isArray(data) ? data : (data.activities || []);
      content.innerHTML = `
        <div style="margin-bottom:16px;">
          <button class="btn btn-primary btn-sm" onclick="Admin._showAddCalendarForm()">+ 新增默认大事件</button>
        </div>
        <table class="admin-table">
          <thead>
            <tr><th>标题</th><th>时间</th><th>奖励</th><th>操作</th></tr>
          </thead>
          <tbody>
            ${activities.map(a => `
              <tr>
                <td>${Utils.escapeHtml(a.title)}</td>
                <td>${Utils.formatDate(a.start_date)} ~ ${Utils.formatDate(a.end_date)}</td>
                <td>${Utils.escapeHtml(a.reward || '-')}</td>
                <td>
                  <div class="actions-cell">
                    <button onclick="Admin._editCalendarEvent(${a.id})">编辑</button>
                    <button class="btn-danger-text" onclick="Admin._deleteCalendarEvent(${a.id})">删除</button>
                  </div>
                </td>
              </tr>
            `).join('')}
          </tbody>
        </table>
        ${activities.length === 0 ? '<div class="empty-state"><p>暂无默认事件</p></div>' : ''}
      `;
    } catch (err) {
      content.innerHTML = `<div class="empty-state"><p>加载失败</p></div>`;
    }
  },

  _showAddCalendarForm() {
    Modal.show('新增默认大事件', `
      <div class="form-group"><label class="form-label">标题</label><input type="text" class="form-input" id="calTitle"></div>
      <div class="form-row">
        <div class="form-group"><label class="form-label">开始日期</label><input type="date" class="form-input" id="calStart"></div>
        <div class="form-group"><label class="form-label">结束日期</label><input type="date" class="form-input" id="calEnd"></div>
      </div>
      <div class="form-group"><label class="form-label">奖励</label><input type="text" class="form-input" id="calReward"></div>
      <div class="form-group"><label class="form-label">类型</label><input type="text" class="form-input" id="calType"></div>
    `, [{
      text: '取消', class: 'btn-ghost', onClick: () => {}
    }, {
      text: '创建', class: 'btn-primary',
      onClick: async () => {
        const title = document.getElementById('calTitle').value.trim();
        const start = document.getElementById('calStart').value;
        const end = document.getElementById('calEnd').value;
        if (!title || !start || !end) { Toast.warning('请填写必填项'); return; }
        try {
          await API.admin.addCalendar({
            title, start_date: start, end_date: end,
            description: document.getElementById('calReward').value,
            activity_type: document.getElementById('calType').value
          });
          Toast.success('事件已添加');
          this._renderCalendarMgmt();
        } catch (err) { Toast.error(err.message); }
      }
    }]);
  },

  _editCalendarEvent(id) {
    Toast.info('编辑日历事件');
  },

  async _deleteCalendarEvent(id) {
    const confirmed = await Modal.confirm('删除事件', '确定要删除该默认事件吗？');
    if (!confirmed) return;
    try {
      await API.admin.deleteCalendar(id);
      Toast.success('事件已删除');
      this._renderCalendarMgmt();
    } catch (err) {
      Toast.error(err.message);
    }
  },

  /* ========== 举报处理 ========== */
  async _renderReports() {
    const content = document.getElementById('adminContent');
    try {
      const data = await API.admin.getReports();
      const reports = Array.isArray(data) ? data : (data.items || []);
      content.innerHTML = `
        <table class="admin-table">
          <thead>
            <tr><th>举报人</th><th>被举报内容</th><th>原因</th><th>时间</th><th>状态</th><th>操作</th></tr>
          </thead>
          <tbody>
            ${reports.map(r => `
              <tr>
                <td>${Utils.escapeHtml(r.reporter_name || '')}</td>
                <td style="max-width:200px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;">${Utils.escapeHtml(r.content || '')}</td>
                <td>${Utils.escapeHtml(r.reason || '')}</td>
                <td>${Utils.formatDate(r.created_at)}</td>
                <td>${r.handled ? '<span class="tag tag-disabled">已处理</span>' : '<span class="tag tag-warning">待处理</span>'}</td>
                <td>
                  ${!r.handled ? `<button class="btn btn-success btn-sm" onclick="Admin._handleReport(${r.id})">标记已处理</button>` : ''}
                </td>
              </tr>
            `).join('')}
          </tbody>
        </table>
        ${reports.length === 0 ? '<div class="empty-state"><p>暂无举报</p></div>' : ''}
      `;
    } catch (err) {
      content.innerHTML = `<div class="empty-state"><p>加载失败</p></div>`;
    }
  },

  async _handleReport(id) {
    try {
      await API.admin.handleReport(id, { status: 'resolved' });
      Toast.success('已标记为处理');
      this._renderReports();
    } catch (err) {
      Toast.error(err.message);
    }
  },

  /* ========== 信誉分记录 ========== */
  _renderReputation() {
    const content = document.getElementById('adminContent');
    content.innerHTML = `
      <div class="admin-toolbar">
        <div class="search-box">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><path d="M21 21l-4.35-4.35"/></svg>
          <input type="text" id="repUserSearch" placeholder="输入用户ID查询" onkeydown="if(event.key==='Enter')Admin._searchReputation()">
        </div>
        <button class="btn btn-primary btn-sm" onclick="Admin._searchReputation()">查询</button>
      </div>
      <div id="repHistoryContainer"><div class="empty-state"><p>请输入用户ID进行查询</p></div></div>
    `;
  },

  async _searchReputation() {
    const userId = document.getElementById('repUserSearch').value.trim();
    if (!userId) { Toast.warning('请输入用户ID'); return; }

    const container = document.getElementById('repHistoryContainer');
    container.innerHTML = '<div class="loading-spinner"><div class="spinner"></div></div>';

    try {
      const data = await API.admin.getReputation(userId);
      const records = Array.isArray(data) ? data : (data.items || []);
      container.innerHTML = `
        <table class="admin-table">
          <thead>
            <tr><th>变更值</th><th>原因</th><th>时间</th></tr>
          </thead>
          <tbody>
            ${records.map(r => `
              <tr>
                <td style="color:${r.change >= 0 ? 'var(--color-success)' : 'var(--color-danger)'}">${r.change >= 0 ? '+' : ''}${r.change}</td>
                <td>${Utils.escapeHtml(r.reason || '')}</td>
                <td>${Utils.formatDate(r.created_at)}</td>
              </tr>
            `).join('')}
          </tbody>
        </table>
        ${records.length === 0 ? '<div class="empty-state"><p>暂无记录</p></div>' : ''}
      `;
    } catch (err) {
      container.innerHTML = `<div class="empty-state"><p>加载失败</p></div>`;
    }
  }
};