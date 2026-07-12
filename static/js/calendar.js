/* ============================================================
   知时节 - 日历页面 (calendar.js)
   2026 全年横向时间轴视图
   ============================================================ */

const Calendar = {
  /** 当前展示年份（当前版本固定 2026） */
  YEAR: 2026,
  /** 当前日历类型：default | favorites */
  calendarType: 'default',
  /** 活动数据 */
  activities: [],

  /** 每个月份列宽度（px） */
  MONTH_WIDTH: 200,
  /** 活动卡片最小宽度（px），保证短周期活动可读 */
  MIN_CARD_WIDTH: 80,
  /** 每行活动高度（px） */
  ROW_HEIGHT: 50,
  /** 时间轴轨道总宽度（px） */
  get totalWidth() {
    return this.MONTH_WIDTH * 12;
  },

  /**
   * 渲染日历页面
   */
  render() {
    const main = document.getElementById('mainContent');
    main.innerHTML = `
      <div class="calendar-page page-transition">
        <!-- 日历头部 -->
        <div class="calendar-header">
          <h2 class="calendar-main-title">${this.YEAR} 年活动日历</h2>
          <div>
            <button class="calendar-today-btn" onclick="Calendar.goToday()">回到今天</button>
          </div>
        </div>

        <!-- 图例 -->
        <div class="calendar-legend">
          <div class="legend-item"><span class="legend-dot registering"></span> 报名中</div>
          <div class="legend-item"><span class="legend-dot ongoing"></span> 进行中</div>
          <div class="legend-item"><span class="legend-dot ended"></span> 已结束</div>
        </div>

        <!-- 全年时间轴 -->
        <div class="year-timeline-outer" id="yearTimelineOuter">
          <div class="year-timeline-container" id="yearTimelineContainer">
            <div class="year-timeline-track" id="yearTimelineTrack" style="width:${this.totalWidth}px">
              <div class="year-months" id="yearMonths"></div>
              <div class="year-grid" id="yearGrid"></div>
              <div class="year-activities" id="yearActivities"></div>
              <div class="year-today-line" id="yearTodayLine" style="display:none">
                <span class="year-today-label">今天</span>
              </div>
            </div>
          </div>
        </div>
      </div>
    `;

    this._renderMonthColumns();
    this._renderGridLines();
    this._bindSwitchButtons();
    this._bindScrollInteractions();
    this.loadActivities();
  },

  /**
   * 渲染 12 个月份列标题
   */
  _renderMonthColumns() {
    const container = document.getElementById('yearMonths');
    if (!container) return;
    const months = Array.from({ length: 12 }, (_, i) => i + 1);
    container.innerHTML = months.map((m) => `
      <div class="year-month-column" style="left:${(m - 1) * this.MONTH_WIDTH}px;width:${this.MONTH_WIDTH}px">
        <span class="year-month-name">${m}月</span>
      </div>
    `).join('');
  },

  /**
   * 渲染纵向网格线（每个月首、尾各一条）
   */
  _renderGridLines() {
    const container = document.getElementById('yearGrid');
    if (!container) return;
    const lines = [];
    for (let i = 0; i <= 12; i++) {
      const left = i * this.MONTH_WIDTH;
      lines.push(`<div class="year-grid-line" style="left:${left}px"></div>`);
    }
    container.innerHTML = lines.join('');
  },

  /**
   * 绑定顶部默认/自选切换按钮状态
   */
  _bindSwitchButtons() {
    document.querySelectorAll('#calendarSwitch .switch-btn').forEach((btn) => {
      btn.classList.toggle('active', btn.dataset.calendar === this.calendarType);
    });
  },

  /**
   * 加载活动数据
   */
  async loadActivities() {
    const container = document.getElementById('yearActivities');
    container.innerHTML = '<div class="loading-spinner"><div class="spinner"></div></div>';

    try {
      // 优先使用 API.calendar.getYear；若不存在则直接 fetch 后端接口
      const data = await (API.calendar && API.calendar.getYear
        ? API.calendar.getYear(this.YEAR, this.calendarType)
        : this._fetchYearData(this.YEAR, this.calendarType));
      this.activities = Array.isArray(data) ? data : (data.activities || []);
      this.renderTimeline();
      this._positionTodayLine();
      // 首次加载完成后，将"今天"滚动到可视区域中央
      const raf = window.requestAnimationFrame || ((cb) => setTimeout(cb, 0));
      raf(() => this.scrollToToday(true));
    } catch (err) {
      container.innerHTML = `
        <div class="empty-state">
          <p>加载失败：${Utils.escapeHtml(err.message)}</p>
          <button class="btn btn-primary btn-sm mt-2" onclick="Calendar.loadActivities()">重试</button>
        </div>
      `;
    }
  },

  /**
   * 直接 fetch 全年日历接口（API.calendar.getYear 不存在时的降级方案）
   * @param {number} year - 年份
   * @param {string} type - 日历类型
   * @returns {Promise<object>}
   */
  async _fetchYearData(year, type) {
    const url = new URL(`/api/calendar/year/${year}`, window.location.origin);
    if (type) url.searchParams.set('type', type);
    const response = await fetch(url);
    if (!response.ok) {
      const text = await response.text();
      throw new Error(text || `请求失败 (${response.status})`);
    }
    const data = await response.json();
    // 解包后端统一响应格式 {"code": 0, "data": ...}
    if (data && typeof data === 'object' && 'code' in data) {
      if (data.code !== 0) {
        throw new Error(data.message || '请求失败');
      }
      return data.data;
    }
    return data;
  },

  /**
   * 渲染时间轴活动
   */
  renderTimeline() {
    const container = document.getElementById('yearActivities');
    if (!container) return;

    if (!this.activities || this.activities.length === 0) {
      container.innerHTML = `
        <div class="empty-state year-empty-state">
          <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5">
            <rect x="3" y="4" width="18" height="18" rx="2"/><path d="M16 2v4M8 2v4M3 10h18"/>
          </svg>
          <p>${this.calendarType === 'favorites' ? '暂无自选活动，去日历中添加吧' : '2026 年暂无活动'}</p>
        </div>
      `;
      return;
    }

    const segments = this._computeSegments(this.activities);
    const rows = this._allocateRows(segments);
    container.innerHTML = rows.map((row, rowIndex) => {
      const cards = row.map((seg) => this._renderActivityCard(seg)).join('');
      return `<div class="year-activity-row" style="top:${rowIndex * this.ROW_HEIGHT}px">${cards}</div>`;
    }).join('');

    // 调整容器高度以容纳所有行
    container.style.height = `${rows.length * this.ROW_HEIGHT}px`;
  },

  /**
   * 计算每个活动在全年时间轴上的几何与状态信息
   * @param {Array} activities - 活动列表
   * @returns {Array} 活动片段数组
   */
  _computeSegments(activities) {
    return activities.map((activity) => {
      const actStart = new Date(activity.start_date);
      const actEnd = new Date(activity.end_date);

      // 将活动时间限制在当年范围内
      const yearStart = new Date(this.YEAR, 0, 1);
      const yearEnd = new Date(this.YEAR, 11, 31, 23, 59, 59, 999);
      let segStart = actStart < yearStart ? yearStart : new Date(actStart);
      let segEnd = actEnd > yearEnd ? yearEnd : new Date(actEnd);
      if (segStart > segEnd) return null;

      // 计算年内第几天（1-365）
      const startDayOfYear = this._getDayOfYear(segStart);
      const endDayOfYear = this._getDayOfYear(segEnd);
      const durationDays = endDayOfYear - startDayOfYear + 1;

      // 按天等比例计算横向位置与宽度
      const left = ((startDayOfYear - 1) / 365) * this.totalWidth;
      const rawWidth = (durationDays / 365) * this.totalWidth;
      const width = Math.max(rawWidth, this.MIN_CARD_WIDTH);

      // 状态与标签
      const statusInfo = Utils.getActivityStatus(activity);
      const statusClass = statusInfo.status;
      const statusLabel = statusInfo.label;

      const displayTitle = Utils.getShortTitle(activity, 20);
      const thumbIcon = activity.thumbnail_url
        ? `<img src="${Utils.sanitizeUrl(activity.thumbnail_url)}" alt="">`
        : (activity.icon ? Utils.escapeHtml(activity.icon) : '📋');
      const dateRange = `${Utils.formatDate(segStart, 'MM/DD')} - ${Utils.formatDate(segEnd, 'MM/DD')}`;

      return {
        activity,
        left,
        width,
        statusClass,
        statusLabel,
        dateRange,
        displayTitle,
        thumbIcon,
        // 用于行分配的重叠判断字段
        startDayOfYear,
        endDayOfYear
      };
    }).filter(Boolean);
  },

  /**
   * 获取日期在年内的第几天（1-365）
   * @param {Date} date
   * @returns {number}
   */
  _getDayOfYear(date) {
    const start = new Date(this.YEAR, 0, 1);
    const diff = new Date(date.getFullYear(), date.getMonth(), date.getDate()) - start;
    return Math.floor(diff / (1000 * 60 * 60 * 24)) + 1;
  },

  /**
   * 行分配算法：按时间重叠关系将活动分配到不同行，避免卡片互相遮挡
   * @param {Array} segments - 活动片段
   * @returns {Array<Array>} 二维行数组
   */
  _allocateRows(segments) {
    // 按开始日期升序，开始相同则按结束日期升序
    const sorted = [...segments].sort((a, b) => {
      if (a.startDayOfYear !== b.startDayOfYear) {
        return a.startDayOfYear - b.startDayOfYear;
      }
      return a.endDayOfYear - b.endDayOfYear;
    });

    const rows = [];
    sorted.forEach((seg) => {
      let placed = false;
      for (const row of rows) {
        const last = row[row.length - 1];
        // 当前活动开始日 > 上一活动结束日，即可放入同一行
        if (seg.startDayOfYear > last.endDayOfYear) {
          row.push(seg);
          placed = true;
          break;
        }
      }
      if (!placed) {
        rows.push([seg]);
      }
    });
    return rows;
  },

  /**
   * 渲染单个活动卡片 HTML
   * @param {object} seg - 活动片段
   * @returns {string}
   */
  _renderActivityCard(seg) {
    const title = Utils.escapeHtml(seg.displayTitle);
    const fullTitle = Utils.escapeHtml(seg.activity.title);
    return `
      <div class="year-activity-card ${seg.statusClass}"
        style="left:${seg.left.toFixed(2)}px;width:${seg.width.toFixed(2)}px"
        onclick="App.navigate('/activity/${seg.activity.id}')"
        title="${fullTitle}">
        <div class="year-activity-thumb">${seg.thumbIcon}</div>
        <div class="year-activity-info">
          <div class="year-activity-title">${title}</div>
          <div class="year-activity-meta">
            <span class="year-activity-status ${seg.statusClass}">${seg.statusLabel}</span>
            <span class="year-activity-date">${seg.dateRange}</span>
          </div>
        </div>
      </div>
    `;
  },

  /**
   * 定位"今天"红色竖线
   */
  _positionTodayLine() {
    const line = document.getElementById('yearTodayLine');
    if (!line) return;

    const now = new Date();
    if (now.getFullYear() !== this.YEAR) {
      line.style.display = 'none';
      return;
    }

    const dayOfYear = this._getDayOfYear(now);
    const left = ((dayOfYear - 1) / 365) * this.totalWidth;
    line.style.display = 'block';
    line.style.left = `${left.toFixed(2)}px`;
  },

  /**
   * 平滑滚动到"今天"标记处，并尽量居中显示
   * @param {boolean} smooth - 是否平滑滚动
   */
  scrollToToday(smooth = true) {
    const container = document.getElementById('yearTimelineContainer');
    const line = document.getElementById('yearTodayLine');
    if (!container || !line || line.style.display === 'none') return;

    const todayLeft = parseFloat(line.style.left) || 0;
    const viewportWidth = container.clientWidth;
    const maxScroll = container.scrollWidth - viewportWidth;
    let target = todayLeft - viewportWidth / 2;
    target = Math.max(0, Math.min(target, maxScroll));

    if (container.scrollTo) {
      container.scrollTo({
        left: target,
        behavior: smooth ? 'smooth' : 'auto'
      });
    } else {
      container.scrollLeft = target;
    }
  },

  /**
   * 回到今天按钮
   */
  goToday() {
    this._positionTodayLine();
    this.scrollToToday(true);
  },

  /**
   * 切换日历类型
   * - 切换到自选日历时，若用户未登录则提示并阻止切换
   */
  switchCalendar(type) {
    if (type === 'favorites' && typeof App !== 'undefined' && !App.isLoggedIn()) {
      Toast.warning('请先登录后查看自选日历');
      App.navigate('/login');
      return;
    }
    this.calendarType = type;
    this._bindSwitchButtons();
    this.loadActivities();
  },

  /**
   * 绑定滚轮、触摸等横向滚动交互
   */
  _bindScrollInteractions() {
    const container = document.getElementById('yearTimelineContainer');
    if (!container) return;

    // 鼠标滚轮转换为横向滚动
    container.addEventListener('wheel', (e) => {
      if (Math.abs(e.deltaY) > Math.abs(e.deltaX)) {
        e.preventDefault();
        container.scrollLeft += e.deltaY;
      }
    }, { passive: false });

    // 触摸滑动支持
    let touchStartX = 0;
    let touchStartScroll = 0;
    container.addEventListener('touchstart', (e) => {
      touchStartX = e.touches[0].clientX;
      touchStartScroll = container.scrollLeft;
    }, { passive: true });

    container.addEventListener('touchmove', (e) => {
      const deltaX = touchStartX - e.touches[0].clientX;
      container.scrollLeft = touchStartScroll + deltaX;
    }, { passive: true });
  },

};
