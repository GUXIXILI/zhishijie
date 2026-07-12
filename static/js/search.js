/* ============================================================
   知时节 - 搜索筛选页 (search.js)
   顶部全局搜索入口 / 多维度筛选 / 结果列表
   ============================================================ */

const Search = {
  /** 当前筛选条件 */
  filters: {
    q: '',
    activityType: '',
    status: '',
    tagId: '',
    startDate: '',
    endDate: '',
    sort: 'relevance'
  },

  /** 标签列表缓存 */
  tags: [],

  /** 当前页码 */
  page: 1,

  /** 每页数量 */
  pageSize: 20,

  /** 是否正在加载 */
  isLoading: false,

  /**
   * 渲染搜索页
   */
  async render() {
    // 重置筛选条件，随后根据 URL 参数重新解析
    this.filters = {
      q: '',
      activityType: '',
      status: '',
      tagId: '',
      startDate: '',
      endDate: '',
      sort: 'relevance'
    };
    this.page = 1;

    const main = document.getElementById('mainContent');
    main.innerHTML = `
      <div class="search-page page-transition">
        <!-- 搜索页标题栏 -->
        <div class="search-header">
          <h1>🔍 活动搜索</h1>
          <div class="search-box-large">
            <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2">
              <circle cx="11" cy="11" r="8"/><path d="M21 21l-4.35-4.35"/>
            </svg>
            <input type="text" id="searchKeywordInput" placeholder="搜索活动、竞赛、主办方..."
              value="${Utils.escapeHtml(this.filters.q)}">
            <button class="btn btn-primary" onclick="Search._onSearchSubmit()">搜索</button>
          </div>
        </div>

        <div class="search-body">
          <!-- 左侧筛选面板 -->
          <aside class="search-filter-panel">
            <div class="filter-section">
              <h3 class="filter-title">活动类型</h3>
              <select class="form-select" id="filterType" onchange="Search._onFilterChange()">
                <option value="">全部类型</option>
                <option value="竞赛">竞赛</option>
                <option value="学术">学术</option>
                <option value="体育">体育</option>
                <option value="文艺">文艺</option>
                <option value="志愿">志愿</option>
                <option value="创业">创业</option>
                <option value="科技">科技</option>
                <option value="其他">其他</option>
              </select>
            </div>

            <div class="filter-section">
              <h3 class="filter-title">活动状态</h3>
              <div class="filter-options" id="filterStatus">
                <label class="filter-option ${this.filters.status === '' ? 'active' : ''}">
                  <input type="radio" name="status" value="" ${this.filters.status === '' ? 'checked' : ''} onchange="Search._onFilterChange()">
                  <span>全部</span>
                </label>
                <label class="filter-option ${this.filters.status === 'registering' ? 'active' : ''}">
                  <input type="radio" name="status" value="registering" ${this.filters.status === 'registering' ? 'checked' : ''} onchange="Search._onFilterChange()">
                  <span>报名中</span>
                </label>
                <label class="filter-option ${this.filters.status === 'ongoing' ? 'active' : ''}">
                  <input type="radio" name="status" value="ongoing" ${this.filters.status === 'ongoing' ? 'checked' : ''} onchange="Search._onFilterChange()">
                  <span>进行中</span>
                </label>
                <label class="filter-option ${this.filters.status === 'ended' ? 'active' : ''}">
                  <input type="radio" name="status" value="ended" ${this.filters.status === 'ended' ? 'checked' : ''} onchange="Search._onFilterChange()">
                  <span>已结束</span>
                </label>
              </div>
            </div>

            <div class="filter-section">
              <h3 class="filter-title">标签</h3>
              <div class="filter-tags" id="filterTags">
                <span class="filter-tag ${this.filters.tagId === '' ? 'active' : ''}" data-id="" onclick="Search._onTagClick(this)">全部</span>
                <div class="filter-tags-loading">加载中...</div>
              </div>
            </div>

            <div class="filter-section">
              <h3 class="filter-title">时间范围</h3>
              <div class="filter-date-row">
                <input type="date" class="form-input" id="filterStartDate" value="${this.filters.startDate}" onchange="Search._onFilterChange()">
                <span>至</span>
                <input type="date" class="form-input" id="filterEndDate" value="${this.filters.endDate}" onchange="Search._onFilterChange()">
              </div>
            </div>

            <button class="btn btn-ghost btn-sm btn-block" onclick="Search._resetFilters()">重置筛选</button>
          </aside>

          <!-- 右侧结果区域 -->
          <div class="search-results">
            <div class="search-results-toolbar">
              <div class="search-results-count" id="resultCount">正在搜索...</div>
              <div class="search-sort">
                <span>排序：</span>
                <select class="form-select" id="sortSelect" onchange="Search._onSortChange()">
                  <option value="relevance" ${this.filters.sort === 'relevance' ? 'selected' : ''}>相关度</option>
                  <option value="start_date" ${this.filters.sort === 'start_date' ? 'selected' : ''}>开始时间</option>
                  <option value="registration" ${this.filters.sort === 'registration' ? 'selected' : ''}>报名截止</option>
                </select>
              </div>
            </div>

            <div class="search-results-list" id="searchResultsList">
              <div class="loading-spinner"><div class="spinner"></div></div>
            </div>

            <div class="pagination" id="searchPagination" style="display:none"></div>
          </div>
        </div>
      </div>
    `;

    this._bindSearchInput();
    this._parseUrlParams();
    await this._loadTags();
    this._loadResults();
  },

  /**
   * 解析 URL hash 中的搜索参数
   * @private
   */
  _parseUrlParams() {
    const hash = window.location.hash.slice(1);
    const queryIndex = hash.indexOf('?');
    if (queryIndex === -1) return;

    const params = new URLSearchParams(hash.substring(queryIndex + 1));
    this.filters.q = params.get('q') || '';
    this.filters.activityType = params.get('type') || '';
    this.filters.status = params.get('status') || '';
    this.filters.tagId = params.get('tag_id') || '';
    this.filters.startDate = params.get('start_date') || '';
    this.filters.endDate = params.get('end_date') || '';
    this.filters.sort = params.get('sort') || 'relevance';
    this.page = parseInt(params.get('page') || '1', 10);

    // 同步输入框与控件状态
    const keywordInput = document.getElementById('searchKeywordInput');
    if (keywordInput) keywordInput.value = this.filters.q;

    const typeSelect = document.getElementById('filterType');
    if (typeSelect) typeSelect.value = this.filters.activityType;

    const startInput = document.getElementById('filterStartDate');
    const endInput = document.getElementById('filterEndDate');
    if (startInput) startInput.value = this.filters.startDate;
    if (endInput) endInput.value = this.filters.endDate;

    const sortSelect = document.getElementById('sortSelect');
    if (sortSelect) sortSelect.value = this.filters.sort;

    this._updateStatusUI();
  },

  /**
   * 绑定顶部搜索框回车事件
   * @private
   */
  _bindSearchInput() {
    const input = document.getElementById('searchKeywordInput');
    if (!input) return;
    input.addEventListener('keydown', (e) => {
      if (e.key === 'Enter') {
        this._onSearchSubmit();
      }
    });
  },

  /**
   * 提交搜索（更新 URL 并重新加载）
   * @private
   */
  _onSearchSubmit() {
    const input = document.getElementById('searchKeywordInput');
    const q = input ? input.value.trim() : '';
    this.filters.q = q;
    this.page = 1;
    this._updateUrl();
    this._loadResults();
  },

  /**
   * 筛选条件变化回调
   * @private
   */
  _onFilterChange() {
    const typeSelect = document.getElementById('filterType');
    const startInput = document.getElementById('filterStartDate');
    const endInput = document.getElementById('filterEndDate');
    const statusRadio = document.querySelector('input[name="status"]:checked');

    this.filters.activityType = typeSelect ? typeSelect.value : '';
    this.filters.startDate = startInput ? startInput.value : '';
    this.filters.endDate = endInput ? endInput.value : '';
    this.filters.status = statusRadio ? statusRadio.value : '';
    this.page = 1;

    this._updateStatusUI();
    this._updateUrl();
    this._loadResults();
  },

  /**
   * 标签点击回调
   * @private
   */
  _onTagClick(el) {
    this.filters.tagId = el.dataset.id || '';
    this.page = 1;
    this._updateTagUI();
    this._updateUrl();
    this._loadResults();
  },

  /**
   * 排序变化回调
   * @private
   */
  _onSortChange() {
    const sortSelect = document.getElementById('sortSelect');
    this.filters.sort = sortSelect ? sortSelect.value : 'relevance';
    this._updateUrl();
    this._loadResults();
  },

  /**
   * 重置所有筛选条件
   * @private
   */
  _resetFilters() {
    this.filters = {
      q: this.filters.q,
      activityType: '',
      status: '',
      tagId: '',
      startDate: '',
      endDate: '',
      sort: 'relevance'
    };
    this.page = 1;

    const typeSelect = document.getElementById('filterType');
    if (typeSelect) typeSelect.value = '';

    const startInput = document.getElementById('filterStartDate');
    const endInput = document.getElementById('filterEndDate');
    if (startInput) startInput.value = '';
    if (endInput) endInput.value = '';

    const statusRadios = document.querySelectorAll('input[name="status"]');
    statusRadios.forEach(r => { r.checked = r.value === ''; });

    const sortSelect = document.getElementById('sortSelect');
    if (sortSelect) sortSelect.value = 'relevance';

    this._updateStatusUI();
    this._updateTagUI();
    this._updateUrl();
    this._loadResults();
  },

  /**
   * 更新状态单选 UI
   * @private
   */
  _updateStatusUI() {
    document.querySelectorAll('#filterStatus .filter-option').forEach(label => {
      const input = label.querySelector('input');
      label.classList.toggle('active', input && input.value === this.filters.status);
    });
  },

  /**
   * 更新标签选中 UI
   * @private
   */
  _updateTagUI() {
    document.querySelectorAll('#filterTags .filter-tag').forEach(tag => {
      tag.classList.toggle('active', String(tag.dataset.id || '') === String(this.filters.tagId));
    });
  },

  /**
   * 更新浏览器 URL hash
   * @private
   */
  _updateUrl() {
    const params = new URLSearchParams();
    if (this.filters.q) params.set('q', this.filters.q);
    if (this.filters.activityType) params.set('type', this.filters.activityType);
    if (this.filters.status) params.set('status', this.filters.status);
    if (this.filters.tagId) params.set('tag_id', this.filters.tagId);
    if (this.filters.startDate) params.set('start_date', this.filters.startDate);
    if (this.filters.endDate) params.set('end_date', this.filters.endDate);
    if (this.filters.sort && this.filters.sort !== 'relevance') params.set('sort', this.filters.sort);
    if (this.page > 1) params.set('page', String(this.page));

    const query = params.toString();
    App.navigate('/search' + (query ? '?' + query : ''));
  },

  /**
   * 加载标签列表
   * @private
   */
  async _loadTags() {
    try {
      const data = await API.activities.getTags();
      this.tags = Array.isArray(data) ? data : (data.items || []);
    } catch (err) {
      this.tags = [];
    }

    const container = document.getElementById('filterTags');
    if (!container) return;

    const tagItems = this.tags.map(tag =>
      `<span class="filter-tag ${String(tag.id) === String(this.filters.tagId) ? 'active' : ''}" data-id="${tag.id}" onclick="Search._onTagClick(this)">${Utils.escapeHtml(tag.name)}</span>`
    ).join('');

    container.innerHTML = `
      <span class="filter-tag ${this.filters.tagId === '' ? 'active' : ''}" data-id="" onclick="Search._onTagClick(this)">全部</span>
      ${tagItems}
    `;
  },

  /**
   * 加载搜索结果
   * @private
   */
  async _loadResults() {
    const container = document.getElementById('searchResultsList');
    const countEl = document.getElementById('resultCount');
    const paginationEl = document.getElementById('searchPagination');
    if (!container) return;

    container.innerHTML = '<div class="loading-spinner"><div class="spinner"></div></div>';
    if (countEl) countEl.textContent = '正在搜索...';
    if (paginationEl) paginationEl.style.display = 'none';

    this.isLoading = true;

    try {
      const params = {
        keyword: this.filters.q,
        activity_type: this.filters.activityType,
        status: this.filters.status || undefined,
        tag_id: this.filters.tagId || undefined,
        start_date: this.filters.startDate || undefined,
        end_date: this.filters.endDate || undefined,
        page: this.page,
        page_size: this.pageSize
      };

      const data = await API.activities.search(params);
      let items = Array.isArray(data) ? data : (data.items || []);
      const total = data.total || items.length;

      // 前端按日期状态二次筛选（报名中/进行中/已结束）
      items = this._filterByStatus(items);

      // 前端排序
      items = this._sortResults(items);

      this._renderResults(items, total);
      this._renderPagination(total);
    } catch (err) {
      container.innerHTML = `
        <div class="empty-state">
          <p>搜索失败：${Utils.escapeHtml(err.message)}</p>
          <button class="btn btn-primary btn-sm mt-2" onclick="Search._loadResults()">重试</button>
        </div>
      `;
      if (countEl) countEl.textContent = '搜索失败';
    } finally {
      this.isLoading = false;
    }
  },

  /**
   * 按前端状态筛选（报名中/进行中/已结束）
   * @private
   */
  _filterByStatus(items) {
    if (!this.filters.status) return items;

    const today = new Date();
    today.setHours(0, 0, 0, 0);

    return items.filter(item => {
      const regStart = item.registration_start ? new Date(item.registration_start) : null;
      const regEnd = item.registration_end ? new Date(item.registration_end) : null;
      const start = item.start_date ? new Date(item.start_date) : null;
      const end = item.end_date ? new Date(item.end_date) : null;

      if (this.filters.status === 'registering') {
        return regStart && regEnd && today >= regStart && today <= regEnd;
      }
      if (this.filters.status === 'ongoing') {
        return start && end && today >= start && today <= end;
      }
      if (this.filters.status === 'ended') {
        return end && today > end;
      }
      return true;
    });
  },

  /**
   * 前端排序结果
   * @private
   */
  _sortResults(items) {
    const sort = this.filters.sort;

    if (sort === 'registration') {
      return [...items].sort((a, b) => {
        const da = a.registration_end ? new Date(a.registration_end) : new Date('9999-12-31');
        const db = b.registration_end ? new Date(b.registration_end) : new Date('9999-12-31');
        return da - db;
      });
    }

    if (sort === 'start_date') {
      return [...items].sort((a, b) => {
        const da = a.start_date ? new Date(a.start_date) : new Date('9999-12-31');
        const db = b.start_date ? new Date(b.start_date) : new Date('9999-12-31');
        return da - db;
      });
    }

    // 相关度：保持后端返回顺序
    return items;
  },

  /**
   * 渲染搜索结果列表
   * @private
   */
  _renderResults(items, total) {
    const container = document.getElementById('searchResultsList');
    const countEl = document.getElementById('resultCount');
    if (!container) return;

    if (countEl) {
      countEl.textContent = total > 0 ? `共找到 ${total} 个活动` : '未找到相关活动';
    }

    if (!items || items.length === 0) {
      container.innerHTML = `
        <div class="empty-state">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
            <circle cx="11" cy="11" r="8"/><path d="M21 21l-4.35-4.35"/>
          </svg>
          <p>没有找到符合条件的活动，换个关键词试试吧</p>
        </div>
      `;
      return;
    }

    container.innerHTML = items.map((item, i) => this._renderResultCard(item, i)).join('');
  },

  /**
   * 渲染单个活动结果卡片
   * @private
   */
  _renderResultCard(item, index = 0) {
    const statusInfo = Utils.getActivityStatus(item);
    const statusClass = { registering: 'tag-warning', ongoing: 'tag-success', ended: 'tag-disabled' };
    const poster = item.poster_url || item.thumbnail_url;
    const tagsHtml = (item.tags || []).slice(0, 3).map(t =>
      `<span class="tag">${Utils.escapeHtml(typeof t === 'string' ? t : t.name)}</span>`
    ).join('');

    return `
      <div class="search-result-card stagger-item" style="animation-delay:${index * 50}ms" onclick="App.navigate('/activity/${item.id}')">
        <div class="result-card-poster">
          ${poster ? `<img src="${Utils.sanitizeUrl(poster)}" alt="">` : `<div class="result-poster-placeholder">${item.icon || '📋'}</div>`}
        </div>
        <div class="result-card-body">
          <div class="result-card-header">
            <h3 class="result-card-title">${Utils.escapeHtml(Utils.getShortTitle(item, 28))}</h3>
            <span class="${statusClass[statusInfo.status]}">${Utils.escapeHtml(statusInfo.label)}</span>
          </div>
          <div class="result-card-meta">
            <span>📅 ${Utils.formatDate(item.start_date)} ~ ${Utils.formatDate(item.end_date)}</span>
            ${statusInfo.status === 'registering' && statusInfo.ddl ? `<span>⏰ 报名截止：${Utils.formatDate(statusInfo.ddl)}</span>` : ''}
          </div>
          <div class="result-card-footer">
            <div class="result-card-tags">${tagsHtml}</div>
            <div class="result-card-organizer">${Utils.escapeHtml(item.organizer_unit || item.publisher_name || '知时节平台')}</div>
          </div>
        </div>
      </div>
    `;
  },

  /**
   * 渲染分页
   * @private
   */
  _renderPagination(total) {
    const el = document.getElementById('searchPagination');
    if (!el) return;

    const totalPages = Math.ceil(total / this.pageSize);
    if (totalPages <= 1) {
      el.style.display = 'none';
      return;
    }

    let html = '';
    if (this.page > 1) {
      html += `<button onclick="Search._goPage(${this.page - 1})">上一页</button>`;
    }

    const startPage = Math.max(1, this.page - 2);
    const endPage = Math.min(totalPages, startPage + 4);

    for (let i = startPage; i <= endPage; i++) {
      html += `<button class="${i === this.page ? 'active' : ''}" onclick="Search._goPage(${i})">${i}</button>`;
    }

    if (this.page < totalPages) {
      html += `<button onclick="Search._goPage(${this.page + 1})">下一页</button>`;
    }

    el.innerHTML = html;
    el.style.display = 'flex';
  },

  /**
   * 跳转指定页
   * @private
   */
  _goPage(page) {
    this.page = page;
    this._updateUrl();
    this._loadResults();
    document.querySelector('.search-results')?.scrollIntoView({ behavior: 'smooth' });
  }
};
