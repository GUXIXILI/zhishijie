/* ============================================================
   知时节 - 组队匹配页 (matching.js)
   活动选择 / 匹配条件设置 / 匹配结果 / 队伍管理
   ============================================================ */

const Matching = {
  /** 活动ID（为 null 时展示活动选择页） */
  activityId: null,
  /** 活动数据 */
  activity: null,
  /** 可选活动列表 */
  activities: [],
  /** 匹配条件 */
  conditions: {
    force_same_school: false,
    force_985: false,
    same_region: false,
    score_min: null,
    score_max: null,
    required_tags: []
  },
  /** 匹配结果 */
  results: [],
  /** 队伍数据 */
  team: null,
  /** 预置常用技能标签 */
  commonSkills: [
    "Python", "Java", "C++", "前端开发", "UI设计", "产品设计",
    "数据分析", "数学建模", "机器学习", "算法竞赛", "英语",
    "演讲", "写作", "摄影", "视频剪辑", "创新创业"
  ],

  /**
   * 渲染匹配页面
   * @param {number|null} activityId - 活动ID，为空时展示活动选择页
   */
  async render(activityId) {
    const main = document.getElementById('mainContent');
    main.innerHTML = '<div class="loading-spinner"><div class="spinner"></div></div>';

    // 游客或未完善资料的用户需要先完善资料，才能使用组队匹配功能
    const user = App.getUser();
    if (!user) {
      Toast.warning('请先登录');
      App.navigate('/login');
      return;
    }
    if (user.is_guest || !user.profile_completed) {
      main.innerHTML = `
        <div class="matching-page page-transition">
          <div class="empty-state" style="padding:40px 20px;">
            <p>您当前是游客或资料未完善，请先完善个人资料后再使用组队匹配功能</p>
            <button class="btn btn-primary btn-sm mt-2" onclick="App.navigate('/profile')">去个人中心完善资料</button>
          </div>
        </div>
      `;
      return;
    }

    // 未指定活动ID时，进入地图式活动选择页
    if (!activityId) {
      this.activityId = null;
      this.activity = null;
      await this.renderActivitySelection();
      return;
    }

    this.activityId = activityId;

    try {
      this.activity = await API.activities.get(activityId);
      this._renderPage();
      // 尝试获取已有队伍
      try {
        this.team = await API.matching.getTeam(activityId);
      } catch (e) {
        this.team = null;
      }
      this._renderTeam();
    } catch (err) {
      main.innerHTML = `
        <div class="empty-state">
          <p>加载失败：${Utils.escapeHtml(err.message)}</p>
          <button class="btn btn-primary btn-sm mt-2" onclick="App.navigate('/calendar')">返回日历</button>
        </div>
      `;
    }
  },

  /**
   * 渲染地图式活动选择页（卡片列表）
   */
  async renderActivitySelection() {
    const main = document.getElementById('mainContent');
    main.innerHTML = '<div class="loading-spinner"><div class="spinner"></div></div>';

    try {
      const data = await API.activities.list({ page: 1, page_size: 100 });
      this.activities = Array.isArray(data) ? data : (data.activities || data.items || []);
    } catch (err) {
      main.innerHTML = `
        <div class="empty-state">
          <p>加载活动失败：${Utils.escapeHtml(err.message)}</p>
          <button class="btn btn-primary btn-sm mt-2" onclick="Matching.renderActivitySelection()">重试</button>
        </div>
      `;
      return;
    }

    if (!this.activities.length) {
      main.innerHTML = `
        <div class="matching-page page-transition">
          <h2 style="margin-bottom:16px;">🗺️ 选择活动进行组队</h2>
          <div class="empty-state">
            <p>暂无可组队活动</p>
            <button class="btn btn-primary btn-sm mt-2" onclick="App.navigate('/calendar')">去日历看看</button>
          </div>
        </div>
      `;
      return;
    }

    const cardsHtml = this.activities.map((act, i) => {
      const status = Utils.getActivityStatus(act.start_date, act.end_date);
      const statusText = status === 'ongoing' ? '进行中' : status === 'ended' ? '已结束' : '未开始';
      const statusClass = status === 'ongoing' ? 'ongoing' : status === 'ended' ? 'ended' : '';
      const thumbIcon = act.thumbnail_url ? `<img src="${Utils.sanitizeUrl(act.thumbnail_url)}" alt="">` : (act.icon || '📋');
      const tags = (act.tags || []).map(t => `<span class="tag">${Utils.escapeHtml(typeof t === 'string' ? t : t.name)}</span>`).join('');

      return `
        <div class="activity-select-card stagger-item" style="animation-delay:${i * 60}ms" onclick="App.navigate('/matching/${act.id}')">
          <div class="activity-select-thumb">${thumbIcon}</div>
          <div class="activity-select-info">
            <div class="activity-select-title">${Utils.escapeHtml(act.title)}</div>
            <div class="activity-select-meta">
              <span class="activity-status-badge ${statusClass}">${statusText}</span>
              ${Utils.formatDate(act.start_date)} ~ ${Utils.formatDate(act.end_date)}
            </div>
            <div class="activity-select-tags">${tags}</div>
            ${act.reward ? `<div class="activity-select-reward">🏆 ${Utils.escapeHtml(act.reward)}</div>` : ''}
          </div>
          <div class="activity-select-action">
            <button class="btn btn-primary btn-sm">组队匹配</button>
          </div>
        </div>
      `;
    }).join('');

    main.innerHTML = `
      <div class="matching-page page-transition">
        <div class="matching-selection-header">
          <h2>🗺️ 选择活动进行组队</h2>
          <p class="matching-selection-subtitle">点击活动卡片，进入该活动的智能组队匹配</p>
        </div>
        <div class="activity-select-grid">
          ${cardsHtml}
        </div>
      </div>
    `;
  },

  _renderPage() {
    const d = this.activity;
    const main = document.getElementById('mainContent');
    main.innerHTML = `
      <div class="matching-page page-transition">
        <div class="matching-header">
          <button class="btn btn-ghost btn-sm" onclick="App.navigate('/matching')">← 返回活动选择</button>
          <h2 style="margin-top:12px;">🤝 组队匹配</h2>
        </div>

        <!-- 活动信息卡片 -->
        <div class="matching-activity-card">
          <h3>${Utils.escapeHtml(d.title)}</h3>
          <div style="font-size:0.85rem;color:var(--text-secondary);margin-top:4px;">
            ${Utils.formatDate(d.start_date)} ~ ${Utils.formatDate(d.end_date)}
          </div>
          ${d.reward ? `<div style="font-size:0.85rem;color:var(--color-secondary);margin-top:4px;">🏆 ${Utils.escapeHtml(d.reward)}</div>` : ''}
        </div>

        <!-- 匹配条件 -->
        <div class="matching-conditions">
          <h3>匹配条件设置</h3>
          <div class="condition-row">
            <label><input type="checkbox" id="condSameSchool" ${this.conditions.force_same_school ? 'checked' : ''}> 强制同校</label>
            <label><input type="checkbox" id="condForce985" ${this.conditions.force_985 ? 'checked' : ''}> 仅限985院校</label>
            <label><input type="checkbox" id="condSameRegion" ${this.conditions.same_region ? 'checked' : ''}> 同地区</label>
          </div>
          <div class="condition-row">
            <label>分数范围：</label>
            <input type="number" id="condScoreMin" placeholder="最低" value="${this.conditions.score_min || ''}" style="width:80px;">
            <span>~</span>
            <input type="number" id="condScoreMax" placeholder="最高" value="${this.conditions.score_max || ''}" style="width:80px;">
          </div>
          <div class="condition-row condition-tags">
            <label>技能标签要求：</label>
            <div class="skill-tag-input" id="skillTagInput">
              <div class="skill-selected-tags" id="skillSelectedTags"></div>
              <input type="text" id="skillTagText" placeholder="输入标签后按回车添加">
            </div>
          </div>
          <div class="skill-common-tags">
            <span class="skill-common-label">常用标签：</span>
            ${this.commonSkills.map(skill => `
              <span class="skill-common-tag" onclick="Matching.toggleSkillTag('${Utils.escapeHtml(skill)}')">${Utils.escapeHtml(skill)}</span>
            `).join('')}
          </div>
          <div style="display:flex;gap:10px;">
            <button class="btn btn-primary" onclick="Matching.startMatch()">开始匹配</button>
            <button class="btn btn-ghost" onclick="Matching.saveConditions()">保存条件</button>
          </div>
        </div>

        <!-- 匹配结果 -->
        <div id="matchingResults"></div>

        <!-- 队伍详情 -->
        <div id="teamDetail" style="margin-top:20px;"></div>
      </div>
    `;

    this._renderSkillTags();
    this._bindSkillTagInput();
  },

  /**
   * 渲染已选技能标签
   */
  _renderSkillTags() {
    const container = document.getElementById('skillSelectedTags');
    if (!container) return;
    container.innerHTML = this.conditions.required_tags.map(tag => `
      <span class="skill-tag selected">
        ${Utils.escapeHtml(tag)}
        <i class="skill-tag-remove" onclick="Matching.removeSkillTag('${Utils.escapeHtml(tag)}')">×</i>
      </span>
    `).join('');
  },

  /**
   * 绑定技能标签输入框事件
   */
  _bindSkillTagInput() {
    const input = document.getElementById('skillTagText');
    if (!input) return;
    input.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') {
        e.preventDefault();
        const value = input.value.trim();
        if (value) {
          this.addSkillTag(value);
          input.value = '';
        }
      }
    });
  },

  /**
   * 添加技能标签
   */
  addSkillTag(tag) {
    if (!tag || this.conditions.required_tags.includes(tag)) return;
    this.conditions.required_tags.push(tag);
    this._renderSkillTags();
  },

  /**
   * 移除技能标签
   */
  removeSkillTag(tag) {
    this.conditions.required_tags = this.conditions.required_tags.filter(t => t !== tag);
    this._renderSkillTags();
  },

  /**
   * 切换常用技能标签选中状态
   */
  toggleSkillTag(tag) {
    if (this.conditions.required_tags.includes(tag)) {
      this.removeSkillTag(tag);
    } else {
      this.addSkillTag(tag);
    }
  },

  /**
   * 保存匹配条件
   */
  async saveConditions() {
    if (!this.activityId) {
      Toast.warning('请先选择活动');
      return;
    }
    this.conditions.force_same_school = document.getElementById('condSameSchool').checked;
    this.conditions.force_985 = document.getElementById('condForce985').checked;
    this.conditions.same_region = document.getElementById('condSameRegion').checked;
    const min = document.getElementById('condScoreMin').value;
    const max = document.getElementById('condScoreMax').value;
    if (min && max) {
      this.conditions.score_range = [parseInt(min), parseInt(max)];
    } else {
      this.conditions.score_range = null;
    }
    // 将前端 score_min 同步到 min_reputation，便于后端识别
    this.conditions.score_min = min ? parseInt(min) : null;
    this.conditions.score_max = max ? parseInt(max) : null;

    // 构造请求体：必须包含 activity_id 与 required_tags
    const payload = {
      activity_id: this.activityId,
      force_same_school: this.conditions.force_same_school,
      force_985: this.conditions.force_985,
      same_region: this.conditions.same_region,
      score_min: this.conditions.score_min,
      score_max: this.conditions.score_max,
      required_tags: this.conditions.required_tags
    };

    try {
      await API.matching.setConditions(payload);
      Toast.success('条件已保存');
    } catch (err) {
      Toast.error(err.message);
    }
  },

  /**
   * 开始匹配
   */
  async startMatch() {
    if (!this.activityId) {
      Toast.warning('请先选择活动');
      return;
    }

    // 先进入匹配池
    try {
      await API.matching.enter(this.activityId);
    } catch (e) {
      // 可能已在匹配池中
    }

    await this.saveConditions();

    try {
      const data = await API.matching.getResult(this.activityId);
      this.results = Array.isArray(data) ? data : (data.users || data.candidates || []);
      this._renderResults();
    } catch (err) {
      Toast.error(err.message);
    }
  },

  /**
   * 渲染匹配结果
   */
  _renderResults() {
    const container = document.getElementById('matchingResults');
    if (!this.results.length) {
      container.innerHTML = `
        <div class="empty-state" style="padding:30px;">
          <p>暂无匹配结果，请调整匹配条件后重试</p>
        </div>
      `;
      return;
    }

    container.innerHTML = `
      <h3 style="margin:16px 0 12px;">匹配结果 (${this.results.length}人)</h3>
      <div class="matching-results">
        ${this.results.map((u, i) => this._renderCandidateCard(u, i)).join('')}
      </div>
      <div style="margin-top:16px;">
        <button class="btn btn-primary" onclick="Matching.showCreateTeam()">创建队伍</button>
      </div>
    `;
  },

  /**
   * 渲染单个候选人卡片
   */
  _renderCandidateCard(u, index = 0) {
    const reasons = Array.isArray(u.recommend_reasons) ? u.recommend_reasons : [];
    const skills = Array.isArray(u.skills) ? u.skills : [];
    const reasonsHtml = reasons.map(r => `<span class="recommend-reason-tag">${Utils.escapeHtml(r)}</span>`).join('');
    const skillsHtml = skills.map(s => `<span class="candidate-skill-tag">${Utils.escapeHtml(s)}</span>`).join('');

    return `
      <div class="match-user-card stagger-item" style="animation-delay:${index * 60}ms">
        <div class="match-user-avatar">
          ${u.avatar ? `<img src="${Utils.sanitizeUrl(u.avatar)}" alt="">` : '👤'}
        </div>
        <div class="match-user-info">
          <div class="match-user-name">${Utils.escapeHtml(u.name)}</div>
          <div class="match-user-school">${Utils.escapeHtml(u.school_name || '')} · ${Utils.escapeHtml(u.school_level || '')}</div>
          ${skillsHtml ? `<div class="match-user-skills">${skillsHtml}</div>` : ''}
          ${reasonsHtml ? `<div class="match-user-reasons">${reasonsHtml}</div>` : ''}
        </div>
        <div class="match-user-score">信誉 ${u.reputation_score || 100}</div>
        ${u.score_diff !== undefined ? `<div class="match-score-diff">分差 ${u.score_diff}</div>` : ''}
      </div>
    `;
  },

  /**
   * 显示创建队伍弹窗
   */
  async showCreateTeam() {
    Modal.show('创建队伍', `
      <div class="form-group">
        <label class="form-label">队伍名称</label>
        <input type="text" class="form-input" id="teamNameInput" placeholder="给你的队伍起个名字">
      </div>
    `, [{
      text: '取消',
      class: 'btn-ghost',
      onClick: () => {}
    }, {
      text: '创建',
      class: 'btn-primary',
      onClick: async () => {
        const name = document.getElementById('teamNameInput').value.trim();
        if (!name) { Toast.warning('请输入队伍名称'); return; }
        try {
          this.team = await API.matching.createTeam(this.activityId, name);
          Toast.success('队伍创建成功');
          this._renderTeam();
        } catch (err) {
          Toast.error(err.message);
        }
      }
    }]);
  },

  /**
   * 渲染队伍详情
   */
  _renderTeam() {
    const container = document.getElementById('teamDetail');
    if (!container) return;
    if (!this.team) {
      container.innerHTML = '';
      return;
    }

    const t = this.team;
    const members = t.members || [];
    const currentUser = App.getUser();

    container.innerHTML = `
      <div class="team-detail">
        <div class="team-header">
          <h3>👥 ${Utils.escapeHtml(t.name)}</h3>
          <span class="team-captain-badge">${t.captain_id === currentUser?.id ? '你是队长' : ''}</span>
        </div>
        ${members.map(m => `
          <div class="team-member">
            <div class="team-member-avatar">
              ${m.avatar ? `<img src="${Utils.sanitizeUrl(m.avatar)}" alt="">` : '👤'}
            </div>
            <span class="team-member-name">${Utils.escapeHtml(m.name)}</span>
            ${m.id === t.captain_id ? '<span class="team-captain-badge">队长</span>' : ''}
          </div>
        `).join('')}
        <div class="team-actions">
          <button class="btn btn-primary btn-sm" onclick="App.navigate('/chat/team/${t.id}')">💬 队伍聊天</button>
          ${t.captain_id === currentUser?.id
            ? `<button class="btn btn-danger btn-sm" onclick="Matching.disbandTeam()">解散队伍</button>`
            : `<button class="btn btn-ghost btn-sm" onclick="Matching.leaveTeam()">退出队伍</button>`
          }
        </div>
      </div>
    `;
  },

  /**
   * 退出队伍
   */
  async leaveTeam() {
    const confirmed = await Modal.confirm('退出队伍', '确定要退出队伍吗？');
    if (!confirmed) return;
    try {
      await API.matching.leaveTeam(this.team.id);
      this.team = null;
      Toast.success('已退出队伍');
      this._renderTeam();
    } catch (err) {
      Toast.error(err.message);
    }
  },

  /**
   * 解散队伍
   */
  async disbandTeam() {
    const confirmed = await Modal.confirm('解散队伍', '确定要解散队伍吗？此操作不可撤销！');
    if (!confirmed) return;
    try {
      await API.matching.disbandTeam(this.team.id);
      this.team = null;
      Toast.success('队伍已解散');
      this._renderTeam();
    } catch (err) {
      Toast.error(err.message);
    }
  }
};
