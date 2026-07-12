/* ============================================================
   知时节 - 活动详情页 (activity.js)
   活动详情 / 评论 / 自选 / 组队入口
   ============================================================ */

const Activity = {
  /** 当前活动ID */
  activityId: null,
  /** 活动数据 */
  data: null,
  /** 评论排序 */
  commentSort: 'latest',
  /** 评论列表 */
  comments: [],
  /** 当前用户是否已收藏 */
  isFavorited: false,

  /**
   * 渲染活动详情页
   * @param {number} id - 活动ID
   */
  async render(id) {
    this.activityId = id;
    const main = document.getElementById('mainContent');
    main.innerHTML = '<div class="loading-spinner"><div class="spinner"></div></div>';

    try {
      this.data = await API.activities.get(id);
      this._renderDetail();

      // 未登录用户允许浏览活动基本信息；登录后才加载需要身份的数据
      if (App.getUser()) {
        this._loadFavoriteStatus();
        this._loadComments();
      } else {
        this._renderGuestCommentsHint();
      }
    } catch (err) {
      main.innerHTML = `
        <div class="empty-state">
          <p>加载活动失败：${Utils.escapeHtml(err.message)}</p>
          <button class="btn btn-primary btn-sm mt-2" onclick="App.navigate('/calendar')">返回日历</button>
        </div>
      `;
    }
  },

  /**
   * 渲染详情内容
   */
  _renderDetail() {
    const d = this.data;
    const statusInfo = Utils.getActivityStatus(d);
    const statusText = { registering: '报名中', ongoing: '进行中', ended: '已结束' };
    const statusTag = { registering: 'tag-warning', ongoing: 'tag-success', ended: 'tag-disabled' };
    const tags = d.tags || [];

    // 报名截止高亮提示
    const ddlHighlight = statusInfo.status === 'registering' && statusInfo.ddl
      ? `<div class="activity-ddl-highlight">⏰ 报名截止：${Utils.formatDate(statusInfo.ddl, 'YYYY-MM-DD')}</div>`
      : '';

    const main = document.getElementById('mainContent');
    main.innerHTML = `
      <div class="activity-detail-page page-transition">
        <!-- 横幅 -->
        <div class="activity-banner">
          <div class="activity-banner-content">
            <h1>${Utils.escapeHtml(d.title)}</h1>
            <div class="activity-banner-tags">
              <span class="${statusTag[statusInfo.status]}">${statusText[statusInfo.status]}</span>
              ${tags.map(t => {
                const tagName = typeof t === 'string' ? t : (t && t.name ? t.name : '');
                return `<span class="tag">${Utils.escapeHtml(tagName)}</span>`;
              }).join('')}
            </div>
            <div class="activity-banner-meta">
              <span>📅 参赛时间：${Utils.formatDate(d.start_date)} ~ ${Utils.formatDate(d.end_date)}</span>
              ${d.registration_start || d.registration_end ? `<span>✍ 报名时间：${Utils.formatDate(d.registration_start)} ~ ${Utils.formatDate(d.registration_end)}</span>` : ''}
            </div>
            ${ddlHighlight}
          </div>
        </div>

        <div class="activity-detail-grid">
          <!-- 左侧主要内容 -->
          <div class="activity-detail-main">
            <div class="activity-section">
              <h3>📝 活动说明</h3>
              <div class="activity-description">${Utils.escapeHtml(d.description || '暂无说明')}</div>
            </div>
            ${d.reward_description ? `
            <div class="activity-section">
              <h3>🏆 奖励说明</h3>
              <div class="activity-description">${Utils.escapeHtml(d.reward_description)}</div>
            </div>` : ''}
            ${d.official_url ? `
            <div class="activity-section">
              <h3>🔗 官方链接</h3>
              <a href="${Utils.sanitizeUrl(d.official_url)}" target="_blank" rel="noopener" class="btn btn-ghost btn-sm">
                访问官方网站 ↗
              </a>
            </div>` : ''}
          </div>

          <!-- 右侧操作面板 -->
          <div class="activity-sidebar">
            <div class="action-panel">
              <h3>活动操作</h3>
              ${d.reward ? `
              <div class="reward-info">
                <div class="reward-label">奖励</div>
                <div class="reward-value">${Utils.escapeHtml(d.reward)}</div>
              </div>` : ''}
              <div id="actionButtons">
                <button class="btn btn-primary" id="btnFavorite" onclick="Activity.toggleFavorite()">
                  ${this.isFavorited ? '❤️ 取消自选' : '🤍 加入自选'}
                </button>
                <button class="btn btn-secondary" onclick="App.navigate('/matching/${this.activityId}')">
                  🤝 组队匹配
                </button>
              </div>
              <div id="actionLoginHint" style="display:none;text-align:center;padding:12px;color:var(--text-disabled);font-size:0.8rem;">
                请<a href="#/login" style="color:var(--color-primary);">登录</a>后操作
              </div>
            </div>
          </div>
        </div>

        <!-- 评论区 -->
        <div class="comment-section">
          <div class="activity-section">
            <h3>💬 评论 (${d.comment_count || 0})</h3>
            <div class="comment-sort">
              <button class="${this.commentSort === 'hot' ? 'active' : ''}" onclick="Activity.switchSort('hot')">最热</button>
              <button class="${this.commentSort === 'latest' ? 'active' : ''}" onclick="Activity.switchSort('latest')">最新</button>
            </div>
            <div class="comment-list" id="commentList"></div>
            <div id="commentInputArea"></div>
          </div>
        </div>
      </div>
    `;

    // 更新操作按钮状态
    this._updateActionButtons();
  },

  /**
   * 更新操作按钮（登录状态）
   */
  _updateActionButtons() {
    const user = App.getUser();
    const btnArea = document.getElementById('actionButtons');
    const loginHint = document.getElementById('actionLoginHint');

    if (!user) {
      if (btnArea) btnArea.style.display = 'none';
      if (loginHint) loginHint.style.display = 'block';
    } else {
      if (btnArea) btnArea.style.display = 'block';
      if (loginHint) loginHint.style.display = 'none';
    }
  },

  /**
   * 加载当前用户对该活动的收藏状态（登录后调用，未登录时静默跳过）
   */
  async _loadFavoriteStatus() {
    if (!App.getUser()) return;

    try {
      const result = await API.favorites.check(this.activityId);
      this.isFavorited = !!(result && result.is_favorite);
      const btn = document.getElementById('btnFavorite');
      if (btn) {
        btn.innerHTML = this.isFavorited ? '❤️ 取消自选' : '🤍 加入自选';
      }
    } catch (err) {
      // 静默处理，避免影响未登录或 token 过期的浏览体验
      this.isFavorited = false;
    }
  },

  /**
   * 未登录时渲染评论区登录提示（不调用需要登录的 API）
   */
  _renderGuestCommentsHint() {
    const list = document.getElementById('commentList');
    const inputArea = document.getElementById('commentInputArea');

    if (list) {
      list.innerHTML = '<div class="empty-state"><p>请登录后查看评论</p></div>';
    }
    if (inputArea) {
      inputArea.innerHTML = `
        <div class="comment-login-hint">
          请<a href="#/login" style="color:var(--color-primary);">登录</a>后发表评论
        </div>
      `;
    }
  },

  /**
   * 切换收藏
   */
  async toggleFavorite() {
    if (!App.getUser()) {
      Toast.warning('请先登录');
      App.navigate('/login');
      return;
    }

    try {
      if (this.isFavorited) {
        await API.favorites.remove(this.activityId);
        this.isFavorited = false;
        Toast.success('已取消自选');
      } else {
        await API.favorites.add(this.activityId);
        this.isFavorited = true;
        Toast.success('已加入自选');
      }
      const btn = document.getElementById('btnFavorite');
      if (btn) {
        btn.innerHTML = this.isFavorited ? '❤️ 取消自选' : '🤍 加入自选';
      }
    } catch (err) {
      Toast.error(err.message);
    }
  },

  /**
   * 切换评论排序
   */
  switchSort(sort) {
    this.commentSort = sort;
    document.querySelectorAll('.comment-sort button').forEach(btn => {
      btn.classList.toggle('active', btn.textContent.trim() === (sort === 'hot' ? '最热' : '最新'));
    });
    this._loadComments();
  },

  /**
   * 加载评论
   */
  async _loadComments() {
    const list = document.getElementById('commentList');
    if (!list) return;
    list.innerHTML = '<div class="loading-spinner"><div class="spinner"></div></div>';

    try {
      const data = await API.comments.list(this.activityId, this.commentSort);
      this.comments = Array.isArray(data) ? data : (data.comments || []);
      this._renderComments();
    } catch (err) {
      list.innerHTML = `<div class="empty-state"><p>加载评论失败</p></div>`;
    }
  },

  /**
   * 渲染评论列表
   */
  _renderComments() {
    const list = document.getElementById('commentList');
    const inputArea = document.getElementById('commentInputArea');

    if (!this.comments.length) {
      list.innerHTML = '<div class="empty-state"><p>暂无评论，来发表第一条评论吧</p></div>';
    } else {
      list.innerHTML = this.comments.map(c => {
        const avatar = Utils.sanitizeUrl(c.user_avatar || '');
        const avHtml = avatar
          ? `<img src="${avatar}" alt="">`
          : `<span style="color:var(--text-disabled);font-size:1.2rem;">👤</span>`;
        return `
          <div class="comment-item">
            <div class="comment-avatar">${avHtml}</div>
            <div class="comment-body">
              <div class="comment-header">
                <span class="comment-author">${Utils.escapeHtml(c.user_name || '匿名')}</span>
                <span class="comment-time">${Utils.timeAgo(c.created_at)}</span>
              </div>
              <div class="comment-content">${Utils.escapeHtml(c.content)}</div>
              <div class="comment-actions">
                <button class="comment-action-btn ${c.is_liked ? 'liked' : ''}" onclick="Activity.toggleLike(${c.id})">
                  👍 ${c.like_count || 0}
                </button>
                <button class="comment-action-btn" onclick="Activity.reportComment(${c.id})">
                  🚩 举报
                </button>
              </div>
            </div>
          </div>
        `;
      }).join('');
    }

    // 评论输入框
    const user = App.getUser();
    if (user) {
      inputArea.innerHTML = `
        <div class="comment-input-box">
          <textarea id="commentInput" placeholder="写下你的评论..." rows="2"></textarea>
          <button class="btn btn-primary btn-sm" onclick="Activity.submitComment()">发布</button>
        </div>
      `;
    } else {
      inputArea.innerHTML = `
        <div class="comment-login-hint">
          请<a href="#/login" style="color:var(--color-primary);">登录</a>后发表评论
        </div>
      `;
    }
  },

  /**
   * 提交评论
   */
  async submitComment() {
    const input = document.getElementById('commentInput');
    const content = input.value.trim();
    if (!content) {
      Toast.warning('请输入评论内容');
      return;
    }
    try {
      await API.comments.create(this.activityId, content);
      input.value = '';
      Toast.success('评论发布成功');
      this._loadComments();
    } catch (err) {
      Toast.error(err.message);
    }
  },

  /**
   * 点赞/取消点赞
   */
  async toggleLike(commentId) {
    if (!App.getUser()) {
      Toast.warning('请先登录');
      return;
    }
    try {
      const comment = this.comments.find(c => c.id === commentId);
      if (comment && comment.is_liked) {
        await API.comments.unlike(commentId);
      } else {
        await API.comments.like(commentId);
      }
      this._loadComments();
    } catch (err) {
      Toast.error(err.message);
    }
  },

  /**
   * 举报评论
   */
  async reportComment(commentId) {
    if (!App.getUser()) {
      Toast.warning('请先登录');
      return;
    }
    const confirmed = await Modal.confirm('举报评论', '确定要举报这条评论吗？');
    if (!confirmed) return;

    Modal.show('举报原因', `
      <div class="form-group">
        <label class="form-label">请选择举报原因</label>
        <select class="form-select" id="reportReason">
          <option value="垃圾广告">垃圾广告</option>
          <option value="不友善内容">不友善内容</option>
          <option value="违规信息">违规信息</option>
          <option value="其他">其他</option>
        </select>
      </div>
    `, [{
      text: '取消',
      class: 'btn-ghost',
      onClick: () => {}
    }, {
      text: '提交举报',
      class: 'btn-danger',
      onClick: async () => {
        const reason = document.getElementById('reportReason').value;
        try {
          await API.comments.report(commentId, reason);
          Toast.success('举报已提交');
        } catch (err) {
          Toast.error(err.message);
        }
      }
    }]);
  }
};