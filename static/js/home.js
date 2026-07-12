/* ============================================================
   知时节 - 起点中文网式首页 (home.js)
   Banner / 火热报名 / 分类入口 / 推荐活动
   ============================================================ */

const Home = {
  /** 火热报名中活动 */
  hotActivities: [],

  /** 推荐活动 */
  recommendedActivities: [],

  /** 分类入口配置 */
  categories: [
    { key: '竞赛', name: '竞赛', icon: '🏆', color: '#EF4444', type: '竞赛' },
    { key: '学术', name: '学术', icon: '📚', color: '#3B82F6', type: '学术' },
    { key: '体育', name: '体育', icon: '⚽', color: '#22C55E', type: '体育' },
    { key: '文艺', name: '文艺', icon: '🎨', color: '#A855F7', type: '文艺' },
    { key: '志愿', name: '志愿', icon: '🤝', color: '#F97316', type: '志愿' },
    { key: '创业', name: '创业', icon: '🚀', color: '#EC4899', type: '创业' },
    { key: '科技', name: '科技', icon: '💻', color: '#06B6D4', type: '科技' },
    { key: '其他', name: '其他', icon: '✨', color: '#64748B', type: '其他' }
  ],

  /**
   * 渲染首页
   */
  async render() {
    const main = document.getElementById('mainContent');
    main.innerHTML = `
      <div class="home-page page-transition">
        <!-- 顶部大 Banner -->
        <section class="home-banner">
          <div class="home-banner-bg"></div>
          <div class="home-banner-content">
            <h1 class="home-banner-title">发现属于你的大学精彩</h1>
            <p class="home-banner-subtitle">竞赛、学术、志愿、创业……一站式大学生活动平台</p>
            <div class="home-banner-actions">
              <button class="btn btn-ghost btn-lg banner-main-btn" onclick="App.navigate('/calendar')">📅 查看活动日历</button>
              <button class="btn btn-primary btn-lg" onclick="App.navigate('/search')">🔍 搜索活动</button>
            </div>
          </div>
          <div class="home-banner-decoration">
            <span class="banner-deco banner-deco-1">🏆</span>
            <span class="banner-deco banner-deco-2">📚</span>
            <span class="banner-deco banner-deco-3">🚀</span>
            <span class="banner-deco banner-deco-4">🎨</span>
          </div>
        </section>

        <!-- 火热报名中 -->
        <section class="home-section">
          <div class="home-section-header">
            <h2 class="home-section-title">
              <span class="section-icon">🔥</span>
              火热报名中
            </h2>
            <a href="#/search?status=registering" class="home-section-more">查看更多 →</a>
          </div>
          <div class="home-hot-scroll" id="homeHotScroll">
            <div class="loading-spinner"><div class="spinner"></div></div>
          </div>
        </section>

        <!-- 分类入口 -->
        <section class="home-section">
          <div class="home-section-header">
            <h2 class="home-section-title">
              <span class="section-icon">🎯</span>
              按分类浏览
            </h2>
          </div>
          <div class="home-category-grid">
            ${this.categories.map(cat => `
              <div class="home-category-card" onclick="Home._onCategoryClick('${cat.key}', '${cat.type}')" style="border-top: 3px solid ${cat.color}">
                <div class="home-category-icon" style="background:${cat.color}20;color:${cat.color}">${cat.icon}</div>
                <span class="home-category-name">${cat.name}</span>
              </div>
            `).join('')}
          </div>
        </section>

        <!-- 推荐活动 -->
        <section class="home-section">
          <div class="home-section-header">
            <h2 class="home-section-title">
              <span class="section-icon">⭐</span>
              推荐活动
            </h2>
            <a href="#/calendar" class="home-section-more">查看日历 →</a>
          </div>
          <div class="home-recommended-grid" id="homeRecommendedGrid">
            <div class="loading-spinner"><div class="spinner"></div></div>
          </div>
        </section>

        <!-- 底部查看完整日历 -->
        <section class="home-calendar-cta">
          <div class="home-cta-content">
            <h2>📅 完整活动日历</h2>
            <p>按月查看所有活动，轻松规划你的大学生活</p>
            <button class="btn btn-primary btn-lg" onclick="App.navigate('/calendar')">查看完整日历</button>
          </div>
        </section>
      </div>
    `;

    await this._loadHotActivities();
    await this._loadRecommendedActivities();
  },

  /**
   * 加载火热报名中活动
   * @private
   */
  async _loadHotActivities() {
    const container = document.getElementById('homeHotScroll');
    if (!container) return;

    try {
      const data = await API.activities.hot({ limit: 12 });
      this.hotActivities = Array.isArray(data) ? data : (data.items || []);
      container.innerHTML = this.hotActivities.length > 0
        ? this.hotActivities.map((item, i) => this._renderHotCard(item, i)).join('')
        : this._renderEmpty('暂无火热报名中的活动', '🔥');
    } catch (err) {
      container.innerHTML = `
        <div class="empty-state" style="padding:30px 20px;">
          <p>加载失败：${Utils.escapeHtml(err.message)}</p>
          <button class="btn btn-primary btn-sm mt-2" onclick="Home._loadHotActivities()">重试</button>
        </div>
      `;
    }
  },

  /**
   * 加载推荐活动
   * @private
   */
  async _loadRecommendedActivities() {
    const container = document.getElementById('homeRecommendedGrid');
    if (!container) return;

    try {
      const data = await API.activities.recommended({ limit: 8 });
      this.recommendedActivities = Array.isArray(data) ? data : (data.items || []);
      container.innerHTML = this.recommendedActivities.length > 0
        ? this.recommendedActivities.map((item, i) => this._renderRecommendedCard(item, i)).join('')
        : this._renderEmpty('暂无推荐活动', '⭐');
    } catch (err) {
      container.innerHTML = `
        <div class="empty-state" style="padding:30px 20px;">
          <p>加载失败：${Utils.escapeHtml(err.message)}</p>
          <button class="btn btn-primary btn-sm mt-2" onclick="Home._loadRecommendedActivities()">重试</button>
        </div>
      `;
    }
  },

  /**
   * 渲染火热报名卡片
   * @private
   */
  _renderHotCard(item, index = 0) {
    const poster = item.poster_url || item.thumbnail_url;
    const statusInfo = Utils.getActivityStatus(item);
    const tagsHtml = (item.tags || []).slice(0, 2).map(t =>
      `<span class="tag">${Utils.escapeHtml(typeof t === 'string' ? t : t.name)}</span>`
    ).join('');
    const ddlMeta = statusInfo.status === 'registering' && statusInfo.ddl
      ? `<span>⏰ 报名截止：${Utils.formatDate(statusInfo.ddl)}</span>`
      : `<span>${Utils.escapeHtml(statusInfo.label)}</span>`;

    return `
      <div class="home-hot-card stagger-item" style="animation-delay:${index * 60}ms" onclick="App.navigate('/activity/${item.id}')">
        <div class="home-hot-poster">
          ${poster ? `<img src="${Utils.sanitizeUrl(poster)}" alt="">` : `<div class="home-hot-placeholder">${item.icon || '📋'}</div>`}
          <div class="home-hot-badge status-${statusInfo.status}">${Utils.escapeHtml(statusInfo.label)}</div>
        </div>
        <div class="home-hot-body">
          <h3 class="home-hot-title">${Utils.escapeHtml(Utils.getShortTitle(item, 22))}</h3>
          <div class="home-hot-meta">
            ${ddlMeta}
          </div>
          <div class="home-hot-tags">${tagsHtml}</div>
        </div>
      </div>
    `;
  },

  /**
   * 渲染推荐活动卡片
   * @private
   */
  _renderRecommendedCard(item, index = 0) {
    const statusInfo = Utils.getActivityStatus(item);
    const statusClass = { registering: 'tag-warning', ongoing: 'tag-success', ended: 'tag-disabled' };
    const poster = item.poster_url || item.thumbnail_url;
    const tagsHtml = (item.tags || []).slice(0, 3).map(t =>
      `<span class="tag">${Utils.escapeHtml(typeof t === 'string' ? t : t.name)}</span>`
    ).join('');

    return `
      <div class="home-recommended-card stagger-item" style="animation-delay:${index * 60}ms" onclick="App.navigate('/activity/${item.id}')">
        <div class="home-rec-poster">
          ${poster ? `<img src="${Utils.sanitizeUrl(poster)}" alt="">` : `<div class="home-rec-placeholder">${item.icon || '📋'}</div>`}
        </div>
        <div class="home-rec-body">
          <div class="home-rec-header">
            <h3 class="home-rec-title">${Utils.escapeHtml(Utils.getShortTitle(item, 20))}</h3>
            <span class="${statusClass[statusInfo.status]}">${Utils.escapeHtml(statusInfo.label)}</span>
          </div>
          <div class="home-rec-meta">
            <span>📅 ${Utils.formatDate(item.start_date)}</span>
            ${statusInfo.status === 'registering' && statusInfo.ddl ? `<span>⏰ 报名截止：${Utils.formatDate(statusInfo.ddl)}</span>` : ''}
          </div>
          <div class="home-rec-footer">
            <div class="home-rec-tags">${tagsHtml}</div>
            <div class="home-rec-organizer">${Utils.escapeHtml(item.organizer_unit || '知时节平台')}</div>
          </div>
        </div>
      </div>
    `;
  },

  /**
   * 渲染空状态
   * @private
   */
  _renderEmpty(text, icon = '') {
    return `
      <div class="empty-state" style="padding:30px 20px;">
        ${icon ? `<div class="empty-state-icon">${icon}</div>` : ''}
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
          <rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>
        </svg>
        <p>${text}</p>
      </div>
    `;
  },

  /**
   * 分类入口点击跳转
   * @private
   */
  _onCategoryClick(key, type) {
    // 学术、科技、竞赛等优先跳搜索页；其他跳日历页也可，统一跳搜索页按类型筛选
    App.navigate(`/search?type=${encodeURIComponent(type)}`);
  }
};
