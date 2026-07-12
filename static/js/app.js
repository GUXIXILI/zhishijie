/* ============================================================
   知时节 - SPA路由和全局状态管理 (app.js)
   Hash路由 / 导航栏状态 / 初始化
   ============================================================ */

const App = {
  /** 当前路由 */
  currentRoute: '',

  /**
   * 初始化应用
   */
  init() {
    // 初始化主题（在应用渲染前应用，避免闪烁）
    Theme.init();
    this.updateNav();
    this._bindNavEvents();
    Theme.bindUI();
    this._bindCalendarSwitch();
    this._bindGlobalSearch();
    this._handleRoute();
    window.addEventListener('hashchange', () => this._handleRoute());

    // 初始化全局浮动聊天（所有页面可见）
    this._initChatFloat();
  },

  /**
   * 初始化或重新初始化全局浮动聊天
   * 在登录状态变化后调用，确保输入框等登录态相关 UI 正确
   */
  _initChatFloat() {
    if (typeof ChatFloat !== 'undefined' && ChatFloat.init) {
      ChatFloat.init();
    }
  },

  /**
   * 导航到指定路由
   * @param {string} path - 路由路径（不含#）
   */
  navigate(path) {
    window.location.hash = '#' + path;
  },

  /**
   * 获取当前用户信息
   */
  getUser() {
    try {
      const user = localStorage.getItem('user');
      return user ? JSON.parse(user) : null;
    } catch (e) {
      return null;
    }
  },

  /**
   * 是否已登录
   */
  isLoggedIn() {
    return !!localStorage.getItem('token');
  },

  /**
   * 更新导航栏状态
   */
  updateNav() {
    const user = this.getUser();
    const navAuth = document.getElementById('navAuth');
    const navUser = document.getElementById('navUser');
    const adminEntry = document.getElementById('adminEntry');
    const publishEntry = document.getElementById('publishEntry');

    if (user) {
      navAuth.style.display = 'none';
      navUser.style.display = 'flex';
      document.getElementById('navNickname').textContent = user.name || '用户';
      document.getElementById('navUid').textContent = `UID: ${user.id}`;
      if (user.avatar) {
        document.getElementById('navAvatar').src = Utils.sanitizeUrl(user.avatar);
      }

      // 管理员/举办方入口
      if (user.role === 'admin') {
        adminEntry.style.display = 'block';
      }
      if (user.role === 'organizer' || user.role === 'admin') {
        publishEntry.style.display = 'block';
      }
    } else {
      navAuth.style.display = 'flex';
      navUser.style.display = 'none';
      adminEntry.style.display = 'none';
      publishEntry.style.display = 'none';
    }

    // 登录状态变化后刷新浮动聊天，确保输入框等登录态 UI 正确
    this._initChatFloat();
  },

  /**
   * 退出登录
   */
  logout() {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    this.updateNav();
    Toast.success('已退出登录');
    this.navigate('/home');
  },

  /**
   * 绑定导航栏事件
   */
  _bindNavEvents() {
    // 用户下拉菜单
    const navUser = document.getElementById('navUser');
    if (navUser) {
      navUser.addEventListener('click', (e) => {
        e.stopPropagation();
        navUser.classList.toggle('active');
      });
      document.addEventListener('click', () => {
        navUser.classList.remove('active');
      });
    }
  },

  /**
   * 绑定日历切换事件
   */
  _bindCalendarSwitch() {
    const switchEl = document.getElementById('calendarSwitch');
    if (switchEl) {
      switchEl.addEventListener('click', (e) => {
        if (e.target.classList.contains('switch-btn')) {
          const type = e.target.dataset.calendar;
          Calendar.switchCalendar(type);
        }
      });
    }
  },

  /**
   * 绑定顶部全局搜索框
   * - 输入关键词按回车后跳转到搜索页
   */
  _bindGlobalSearch() {
    const input = document.getElementById('globalSearchInput');
    if (!input) return;
    input.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') {
        const q = input.value.trim();
        if (q) {
          this.navigate(`/search?q=${encodeURIComponent(q)}`);
          input.value = '';
        }
      }
    });
  },

  /**
   * 高亮当前导航项
   */
  _updateNavActive() {
    const hash = window.location.hash.slice(1) || '/home';
    document.querySelectorAll('#navMenu .nav-link').forEach(link => {
      const route = link.dataset.route;
      link.classList.toggle('active', route && hash.startsWith(route));
    });
  },

  /**
   * 根据当前路由调整日历切换显示状态
   * - 仅在日历页显示默认/自选切换
   */
  _updateCalendarSwitchVisibility() {
    const switchEl = document.getElementById('calendarSwitch');
    if (!switchEl) return;
    const hash = window.location.hash.slice(1) || '/home';
    switchEl.style.display = hash.startsWith('/calendar') ? 'flex' : 'none';
  },

  /**
   * 处理路由变化
   */
  _handleRoute() {
    const hash = window.location.hash.slice(1) || '/home';
    this.currentRoute = hash;

    // 更新导航高亮与日历切换可见性
    this._updateNavActive();
    this._updateCalendarSwitchVisibility();

    // 清理之前的聊天WebSocket
    if (!hash.startsWith('/chat/')) {
      Chat.cleanup();
    }

    // 路由匹配
    const routes = [
      { pattern: /^\/home\/?$/, handler: () => Home.render() },
      { pattern: /^\/search(?:\?.*)?$/, handler: () => Search.render() },
      { pattern: /^\/calendar\/?$/, handler: () => Calendar.render() },
      { pattern: /^\/activity\/(\d+)$/, handler: (m) => Activity.render(parseInt(m[1])) },
      { pattern: /^\/matching\/?$/, handler: () => Matching.render() },
      { pattern: /^\/login\/?$/, handler: () => Auth.renderLogin() },
      { pattern: /^\/register\/?$/, handler: () => Auth.renderRegisterForm() },
      { pattern: /^\/profile\/?$/, handler: () => this._renderProfile() },
      { pattern: /^\/matching\/(\d+)$/, handler: (m) => Matching.render(parseInt(m[1])) },
      { pattern: /^\/chat\/world\/?$/, handler: () => Chat.render('world', 'world') },
      { pattern: /^\/chat\/team\/(\d+)$/, handler: (m) => Chat.render('team', m[1]) },
      { pattern: /^\/chat\/private\/(\d+)$/, handler: (m) => Chat.render('private', m[1]) },
      { pattern: /^\/chat\/?$/, handler: () => Chat.renderList() },
      { pattern: /^\/admin\/users\/?$/, handler: () => { Admin.currentTab = 'users'; Admin.render(); } },
      { pattern: /^\/admin\/activities\/?$/, handler: () => { Admin.currentTab = 'activities'; Admin.render(); } },
      { pattern: /^\/admin\/?$/, handler: () => Admin.render() },
      { pattern: /^\/publish\/?$/, handler: () => this._renderPublish() },
    ];

    for (const route of routes) {
      const match = hash.match(route.pattern);
      if (match) {
        route.handler(match);
        return;
      }
    }

    // 默认：首页
    Home.render();
  },

  /**
   * 计算资料完整度百分比
   */
  _calcProfileCompletion(user) {
    if (!user) return 0;
    const studentFields = ['name', 'school_name', 'school_level', 'school_region', 'gaokao_score', 'skills'];
    const organizerFields = ['name', 'school_name', 'school_region', 'skills'];
    const fields = user.role === 'organizer' ? organizerFields : studentFields;
    let filled = 0;
    fields.forEach(field => {
      const v = user[field];
      if (Array.isArray(v)) {
        if (v.length > 0) filled++;
      } else if (v !== undefined && v !== null && String(v).trim() !== '' && v !== 0) {
        filled++;
      }
    });
    return Math.round((filled / fields.length) * 100);
  },

  /**
   * 渲染个人中心
   */
  _renderProfile() {
    const user = this.getUser();
    if (!user) {
      Toast.warning('请先登录');
      this.navigate('/login');
      return;
    }

    const main = document.getElementById('mainContent');
    const completion = this._calcProfileCompletion(user);
    const guestTip = user.is_guest
      ? `<div class="profile-guest-banner" style="margin-bottom:16px;padding:12px 16px;background:rgba(234,179,8,0.12);border:1px solid rgba(234,179,8,0.3);border-radius:8px;color:var(--text-primary);">
          ⚠️ 您当前是游客，完善资料可解锁组队匹配等更多功能
          <button class="btn btn-primary btn-sm" style="margin-left:12px;" onclick="App._showEditProfile()">立即完善</button>
        </div>`
      : '';

    main.innerHTML = `
      <div class="profile-page page-transition">
        <h2 style="margin-bottom:20px;">👤 个人中心</h2>
        ${guestTip}
        <div class="profile-header-card">
          <div class="profile-avatar">
            ${user.avatar ? `<img src="${Utils.sanitizeUrl(user.avatar)}" alt="">` : '👤'}
          </div>
          <div class="profile-info">
            <h2>${Utils.escapeHtml(user.name)}</h2>
            <div class="uid">UID: ${user.id}</div>
            <div class="profile-reputation">⭐ 信誉分: ${user.reputation_score || 100}</div>
            <div class="profile-completion" style="margin-top:6px;">资料完整度：${completion}%</div>
            <div class="profile-school">${Utils.escapeHtml(user.school_name || '')} · ${Utils.escapeHtml(user.school_level || '')}</div>
            ${user.gaokao_score ? `<div class="profile-school" style="margin-top:2px;">高考分数: ${user.gaokao_score}</div>` : ''}
            ${(user.skills || []).length ? `<div class="profile-school" style="margin-top:2px;">技能标签: ${user.skills.map(s => Utils.escapeHtml(s)).join('、')}</div>` : ''}
          </div>
        </div>

        <div class="profile-links">
          <div class="profile-link-card" onclick="App.navigate('/calendar')">
            <div class="link-icon">📅</div>
            <div class="link-label">我的自选日历</div>
          </div>
          <div class="profile-link-card" onclick="App.navigate('/matching/1')">
            <div class="link-icon">🤝</div>
            <div class="link-label">我的队伍</div>
          </div>
          <div class="profile-link-card" onclick="App.navigate('/chat/world')">
            <div class="link-icon">💬</div>
            <div class="link-label">我的好友</div>
          </div>
        </div>

        <div class="profile-actions">
          <button class="btn btn-primary btn-sm" onclick="App._showEditProfile()">完善个人信息</button>
          <button class="btn btn-ghost btn-sm" onclick="App._showChangePassword()">修改密码</button>
          <button class="btn btn-danger btn-sm" onclick="App.logout()">退出登录</button>
        </div>
      </div>
    `;
  },

  /**
   * 修改/完善资料弹窗
   */
  _showEditProfile() {
    const user = this.getUser();
    const skillsValue = Array.isArray(user.skills) ? user.skills.join(',') : (user.skills || '');
    Modal.show('完善个人信息', `
      <div class="form-group">
        <label class="form-label">账号名称</label>
        <input type="text" class="form-input" id="editName" value="${Utils.escapeHtml(user.name || '')}">
      </div>
      <div class="form-group">
        <label class="form-label">学校名称</label>
        <input type="text" class="form-input" id="editSchool" value="${Utils.escapeHtml(user.school_name || '')}">
      </div>
      <div class="form-group">
        <label class="form-label">学校等级</label>
        <select class="form-select" id="editSchoolLevel">
          <option value="">请选择</option>
          <option value="C9" ${user.school_level === 'C9' ? 'selected' : ''}>C9</option>
          <option value="985" ${user.school_level === '985' ? 'selected' : ''}>985</option>
          <option value="211" ${user.school_level === '211' ? 'selected' : ''}>211</option>
          <option value="其他" ${user.school_level === '其他' || user.school_level === 'other' ? 'selected' : ''}>其他</option>
        </select>
      </div>
      <div class="form-group">
        <label class="form-label">学校地区</label>
        <input type="text" class="form-input" id="editRegion" value="${Utils.escapeHtml(user.school_region || '')}">
      </div>
      <div class="form-group">
        <label class="form-label">高考分数</label>
        <input type="number" class="form-input" id="editGaokaoScore" value="${user.gaokao_score || ''}">
      </div>
      <div class="form-group">
        <label class="form-label">技能标签（用逗号分隔）</label>
        <input type="text" class="form-input" id="editSkills" value="${Utils.escapeHtml(skillsValue)}">
      </div>
      <div class="form-group">
        <label class="form-label">个人简介</label>
        <textarea class="form-textarea" id="editBio" rows="3">${Utils.escapeHtml(user.bio || '')}</textarea>
      </div>
    `, [{
      text: '取消', class: 'btn-ghost', onClick: () => {}
    }, {
      text: '保存', class: 'btn-primary',
      onClick: async () => {
        const name = document.getElementById('editName').value.trim();
        const school = document.getElementById('editSchool').value.trim();
        const schoolLevel = document.getElementById('editSchoolLevel').value;
        const region = document.getElementById('editRegion').value.trim();
        const scoreInput = document.getElementById('editGaokaoScore').value;
        const gaokaoScore = scoreInput ? parseInt(scoreInput, 10) : null;
        const skills = document.getElementById('editSkills').value.trim();
        const bio = document.getElementById('editBio').value.trim();

        try {
          await API.auth.updateProfile({
            name,
            school_name: school,
            school_level: schoolLevel,
            school_region: region,
            gaokao_score: gaokaoScore,
            skills: skills || '',
            bio: bio || ''
          });
          Toast.success('资料已更新');
          // 重新获取最新用户信息，同步 is_guest / profile_completed 等后端计算字段
          const freshUser = await API.auth.getMe();
          localStorage.setItem('user', JSON.stringify(freshUser));
          this.updateNav();
          this._renderProfile();
        } catch (err) {
          Toast.error(err.message);
        }
      }
    }]);
  },

  /**
   * 修改密码弹窗
   */
  _showChangePassword() {
    Modal.show('修改密码', `
      <div class="form-group">
        <label class="form-label">当前密码</label>
        <input type="password" class="form-input" id="oldPassword">
      </div>
      <div class="form-group">
        <label class="form-label">新密码</label>
        <input type="password" class="form-input" id="newPassword">
      </div>
      <div class="form-group">
        <label class="form-label">确认新密码</label>
        <input type="password" class="form-input" id="confirmPassword">
      </div>
    `, [{
      text: '取消', class: 'btn-ghost', onClick: () => {}
    }, {
      text: '确认修改', class: 'btn-primary',
      onClick: async () => {
        const oldPwd = document.getElementById('oldPassword').value;
        const newPwd = document.getElementById('newPassword').value;
        const confirmPwd = document.getElementById('confirmPassword').value;
        if (!oldPwd || !newPwd) { Toast.warning('请填写密码'); return; }
        if (newPwd !== confirmPwd) { Toast.warning('两次密码不一致'); return; }
        try {
          await API.auth.updateProfile({ old_password: oldPwd, new_password: newPwd });
          Toast.success('密码已修改，请重新登录');
          App.logout();
        } catch (err) {
          Toast.error(err.message);
        }
      }
    }]);
  },

  /**
   * 渲染活动发布页
   */
  renderPublish() {
    this._renderPublish();
  },

  _renderPublish() {
    const user = this.getUser();
    if (!user) {
      Toast.warning('请先登录');
      this.navigate('/login');
      return;
    }
    if (user.role !== 'organizer' && user.role !== 'admin') {
      Toast.warning('仅举办方可发布活动');
      this.navigate('/calendar');
      return;
    }

    const main = document.getElementById('mainContent');
    main.innerHTML = `
      <div class="publish-page page-transition">
        <h2>📝 发布活动</h2>
        <div class="form-section">
          <h3>基本信息</h3>
          <div class="form-group">
            <label class="form-label">活动名称 *</label>
            <input type="text" class="form-input" id="pubTitle" placeholder="请输入活动名称">
          </div>
          <div class="form-group">
            <label class="form-label">活动类型</label>
            <input type="text" class="form-input" id="pubType" placeholder="如：竞赛、讲座、社团活动">
          </div>
          <div class="form-group">
            <label class="form-label">标签</label>
            <div class="tag-select" id="tagSelect">
              <span class="tag-option" data-tag="竞赛">竞赛</span>
              <span class="tag-option" data-tag="学术">学术</span>
              <span class="tag-option" data-tag="体育">体育</span>
              <span class="tag-option" data-tag="文艺">文艺</span>
              <span class="tag-option" data-tag="志愿">志愿</span>
              <span class="tag-option" data-tag="创业">创业</span>
              <span class="tag-option" data-tag="科技">科技</span>
              <span class="tag-option" data-tag="其他">其他</span>
            </div>
          </div>
        </div>

        <div class="form-section">
          <h3>时间安排</h3>
          <div class="form-row">
            <div class="form-group">
              <label class="form-label">报名开始 *</label>
              <input type="date" class="form-input" id="pubRegStart">
            </div>
            <div class="form-group">
              <label class="form-label">报名结束 *</label>
              <input type="date" class="form-input" id="pubRegEnd">
            </div>
          </div>
          <div class="form-row">
            <div class="form-group">
              <label class="form-label">参赛开始 *</label>
              <input type="date" class="form-input" id="pubStart">
            </div>
            <div class="form-group">
              <label class="form-label">参赛结束 *</label>
              <input type="date" class="form-input" id="pubEnd">
            </div>
          </div>
        </div>

        <div class="form-section">
          <h3>详细信息</h3>
          <div class="form-group">
            <label class="form-label">官方网址</label>
            <input type="url" class="form-input" id="pubUrl" placeholder="https://...">
          </div>
          <div class="form-group">
            <label class="form-label">活动说明</label>
            <textarea class="form-textarea" id="pubDesc" rows="4" placeholder="详细描述活动内容..."></textarea>
          </div>
          <div class="form-group">
            <label class="form-label">奖励说明</label>
            <textarea class="form-textarea" id="pubReward" rows="3" placeholder="描述奖励内容..."></textarea>
          </div>
          <div class="form-group">
            <label class="form-label">缩略图URL</label>
            <input type="text" class="form-input" id="pubThumb" placeholder="图片URL">
          </div>
          <div class="form-group">
            <label class="form-label">联系人</label>
            <input type="text" class="form-input" id="pubContact" placeholder="联系人姓名">
          </div>
        </div>

        <div class="form-section">
          <h3>奖项与报名</h3>
          <div class="form-group">
            <label class="form-label">奖项设置 *</label>
            <textarea class="form-textarea" id="pubAwards" rows="2" placeholder="如：一等奖、二等奖、三等奖..."></textarea>
          </div>
          <div class="form-row">
            <div class="form-group">
              <label class="form-label">获奖人数 *</label>
              <input type="number" class="form-input" id="pubWinners" min="0" placeholder="0">
            </div>
            <div class="form-group">
              <label class="form-label">奖品描述</label>
              <input type="text" class="form-input" id="pubPrizeDesc" placeholder="奖品说明">
            </div>
          </div>
          <div class="form-group">
            <label class="form-label">主办单位 *</label>
            <input type="text" class="form-input" id="pubOrganizer" placeholder="如：全国大学生英语竞赛组委会">
          </div>
          <div class="form-group">
            <label class="form-label">适合学校等级</label>
            <div class="tag-select" id="schoolLevelSelect">
              <span class="tag-option" data-level="C9">C9</span>
              <span class="tag-option" data-level="985">985</span>
              <span class="tag-option" data-level="211">211</span>
              <span class="tag-option" data-level="other">其他</span>
            </div>
          </div>
          <div class="form-group">
            <label class="form-label">报名链接</label>
            <input type="url" class="form-input" id="pubRegUrl" placeholder="https://...">
          </div>
          <div class="form-group">
            <label class="form-label">活动海报 URL</label>
            <input type="url" class="form-input" id="pubPoster" placeholder="https://...">
          </div>
        </div>

        <div style="display:flex;gap:10px;margin-top:16px;">
          <button class="btn btn-ghost" onclick="App.navigate('/calendar')">取消</button>
          <button class="btn btn-primary btn-lg" style="flex:1" onclick="App._submitPublish()">发布活动</button>
        </div>
      </div>
    `;

    // 绑定标签选择
    this._bindTagSelect();
  },

  /**
   * 绑定标签选择事件（同时支持活动标签与学校等级多选）
   */
  _bindTagSelect() {
    document.querySelectorAll('#tagSelect, #schoolLevelSelect').forEach((selectEl) => {
      if (!selectEl) return;
      selectEl.addEventListener('click', (e) => {
        if (e.target.classList.contains('tag-option')) {
          e.target.classList.toggle('selected');
        }
      });
    });
  },

  /**
   * 提交活动发布
   */
  async _submitPublish() {
    const title = document.getElementById('pubTitle').value.trim();
    const regStart = document.getElementById('pubRegStart').value;
    const regEnd = document.getElementById('pubRegEnd').value;
    const start = document.getElementById('pubStart').value;
    const end = document.getElementById('pubEnd').value;
    const awards = document.getElementById('pubAwards').value.trim();
    const winnersCount = parseInt(document.getElementById('pubWinners').value, 10);
    const organizerUnit = document.getElementById('pubOrganizer').value.trim();

    // 基础必填项校验
    if (!title || !regStart || !regEnd || !start || !end) {
      Toast.warning('请填写所有必填项（活动名称、报名起止、参赛起止）');
      return;
    }
    if (!awards) {
      Toast.warning('请填写奖项设置');
      return;
    }
    if (Number.isNaN(winnersCount) || winnersCount < 0) {
      Toast.warning('获奖人数必须为非负整数');
      return;
    }
    if (!organizerUnit) {
      Toast.warning('请填写主办单位');
      return;
    }

    const selectedTags = [];
    document.querySelectorAll('#tagSelect .tag-option.selected').forEach(el => {
      selectedTags.push(el.dataset.tag);
    });

    const selectedLevels = [];
    document.querySelectorAll('#schoolLevelSelect .tag-option.selected').forEach(el => {
      selectedLevels.push(el.dataset.level);
    });

    const data = {
      title,
      type: document.getElementById('pubType').value.trim(),
      tags: selectedTags,
      registration_start: regStart,
      registration_end: regEnd,
      start_date: start,
      end_date: end,
      official_url: document.getElementById('pubUrl').value.trim(),
      description: document.getElementById('pubDesc').value.trim(),
      reward_description: document.getElementById('pubReward').value.trim(),
      thumbnail_url: document.getElementById('pubThumb').value.trim(),
      contact: document.getElementById('pubContact').value.trim(),
      awards,
      winners_count: winnersCount,
      prize_description: document.getElementById('pubPrizeDesc').value.trim(),
      organizer_unit: organizerUnit,
      target_school_levels: selectedLevels.join(','),
      registration_url: document.getElementById('pubRegUrl').value.trim(),
      poster_url: document.getElementById('pubPoster').value.trim()
    };

    try {
      await API.activities.create(data);
      Toast.success('活动发布成功！');
      this.navigate('/calendar');
    } catch (err) {
      Toast.error(err.message);
    }
  }
};

/* ========== 启动应用 ========== */
document.addEventListener('DOMContentLoaded', () => {
  App.init();
});