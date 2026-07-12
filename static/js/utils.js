/* ============================================================
   知时节 - 工具函数 (utils.js)
   Toast通知 / Modal弹窗 / 时间格式化等
   ============================================================ */

/* ---------- Toast 通知 ---------- */
const Toast = {
  /**
   * 显示 Toast 通知
   * @param {string} message - 消息内容
   * @param {string} type - 类型: success | error | warning | info
   * @param {number} duration - 显示时长(ms)，默认3000
   */
  show(message, type = 'info', duration = 3000) {
    const container = document.getElementById('toastContainer');
    if (!container) return;
    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.innerHTML = `
      <span>${this._getIcon(type)}</span>
      <span>${Utils.escapeHtml(message)}</span>
    `;
    container.appendChild(toast);

    // 自动移除
    setTimeout(() => {
      toast.classList.add('toast-removing');
      toast.addEventListener('animationend', () => toast.remove());
    }, duration);
  },

  success(msg) { this.show(msg, 'success'); },
  error(msg) { this.show(msg, 'error', 5000); },
  warning(msg) { this.show(msg, 'warning'); },
  info(msg) { this.show(msg, 'info'); },

  _getIcon(type) {
    const icons = {
      success: '✓',
      error: '✕',
      warning: '⚠',
      info: 'ℹ'
    };
    return icons[type] || icons.info;
  }
};

/* ---------- Modal 弹窗 ---------- */
const Modal = {
  /**
   * 显示确认弹窗
   * @param {string} title - 标题
   * @param {string} message - 内容
   * @param {string} confirmText - 确认按钮文字
   * @param {string} cancelText - 取消按钮文字
   * @returns {Promise<boolean>} 确认返回true，取消返回false
   */
  confirm(title, message, confirmText = '确认', cancelText = '取消') {
    return new Promise((resolve) => {
      const overlay = document.getElementById('modalOverlay');
      const titleEl = document.getElementById('modalTitle');
      const bodyEl = document.getElementById('modalBody');
      const footerEl = document.getElementById('modalFooter');
      if (!overlay || !titleEl || !bodyEl || !footerEl) {
        resolve(false);
        return;
      }

      titleEl.textContent = title;
      bodyEl.innerHTML = `<p style="color:var(--text-secondary);line-height:1.6;">${Utils.escapeHtml(message)}</p>`;
      footerEl.innerHTML = `
        <button class="btn btn-ghost btn-sm" id="modalCancelBtn">${cancelText}</button>
        <button class="btn btn-primary btn-sm" id="modalConfirmBtn">${confirmText}</button>
      `;
      overlay.style.display = 'flex';

      const cleanup = () => {
        overlay.style.display = 'none';
        document.getElementById('modalCancelBtn')?.removeEventListener('click', onCancel);
        document.getElementById('modalConfirmBtn')?.removeEventListener('click', onConfirm);
      };

      const onCancel = () => { cleanup(); resolve(false); };
      const onConfirm = () => { cleanup(); resolve(true); };

      document.getElementById('modalCancelBtn').addEventListener('click', onCancel);
      document.getElementById('modalConfirmBtn').addEventListener('click', onConfirm);
      overlay.addEventListener('click', (e) => {
        if (e.target === overlay) { onCancel(); }
      });
    });
  },

  /**
   * 显示自定义内容弹窗
   * @param {string} title - 标题
   * @param {string} htmlContent - HTML内容
   * @param {Array} buttons - 按钮配置 [{text, class, onClick}]
   */
  show(title, htmlContent, buttons = []) {
    const overlay = document.getElementById('modalOverlay');
    const titleEl = document.getElementById('modalTitle');
    const bodyEl = document.getElementById('modalBody');
    const footerEl = document.getElementById('modalFooter');
    if (!overlay || !titleEl || !bodyEl || !footerEl) return;

    titleEl.textContent = title;
    bodyEl.innerHTML = htmlContent;
    footerEl.innerHTML = buttons.map((btn, i) =>
      `<button class="btn ${btn.class || 'btn-ghost'} btn-sm" id="modalBtn${i}">${btn.text}</button>`
    ).join('');
    overlay.style.display = 'flex';

    buttons.forEach((btn, i) => {
      const btnEl = document.getElementById(`modalBtn${i}`);
      if (btnEl) {
        btnEl.addEventListener('click', () => {
          overlay.style.display = 'none';
          if (btn.onClick) btn.onClick();
        });
      }
    });

    overlay.addEventListener('click', (e) => {
      if (e.target === overlay) {
        overlay.style.display = 'none';
      }
    }, { once: true });
  },

  close() {
    const overlay = document.getElementById('modalOverlay');
    if (overlay) overlay.style.display = 'none';
  }
};

/* ---------- 工具函数 ---------- */
const Utils = {
  /**
   * HTML 转义，防止 XSS
   */
  escapeHtml(str) {
    if (!str) return '';
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
  },

  /**
   * 过滤危险 URL 协议，防止 javascript: 等属性注入
   * @param {string} url - 原始 URL
   * @returns {string} 安全的 URL，若协议危险则返回空字符串
   */
  sanitizeUrl(url) {
    if (!url) return '';
    const allowedSchemes = ['http:', 'https:', 'mailto:', 'data:'];
    const trimmed = url.trim().toLowerCase();
    const colonIndex = trimmed.indexOf(':');
    if (colonIndex === -1) return url;
    const scheme = trimmed.substring(0, colonIndex + 1);
    if (!allowedSchemes.includes(scheme)) return '';
    return url;
  },

  /**
   * 格式化日期
   * @param {string|Date} date - 日期
   * @param {string} format - 格式 (默认 'YYYY-MM-DD')
   */
  formatDate(date, format = 'YYYY-MM-DD') {
    if (!date) return '';
    const d = new Date(date);
    if (isNaN(d.getTime())) return '';
    const map = {
      YYYY: d.getFullYear(),
      MM: String(d.getMonth() + 1).padStart(2, '0'),
      DD: String(d.getDate()).padStart(2, '0'),
      HH: String(d.getHours()).padStart(2, '0'),
      mm: String(d.getMinutes()).padStart(2, '0'),
      ss: String(d.getSeconds()).padStart(2, '0')
    };
    return format.replace(/YYYY|MM|DD|HH|mm|ss/g, (m) => map[m]);
  },

  /**
   * 获取相对时间描述
   * @param {string|Date} date - 日期
   * @returns {string} 如 "3分钟前"
   */
  timeAgo(date) {
    if (!date) return '';
    const now = Date.now();
    const past = new Date(date).getTime();
    const diff = now - past;
    const seconds = Math.floor(diff / 1000);
    if (seconds < 60) return '刚刚';
    const minutes = Math.floor(seconds / 60);
    if (minutes < 60) return `${minutes}分钟前`;
    const hours = Math.floor(minutes / 60);
    if (hours < 24) return `${hours}小时前`;
    const days = Math.floor(hours / 24);
    if (days < 30) return `${days}天前`;
    const months = Math.floor(days / 30);
    if (months < 12) return `${months}个月前`;
    return `${Math.floor(months / 12)}年前`;
  },

  /**
   * 判断活动状态（兼容旧版与新版重载）
   * @param {string|object} startDate - 开始日期 或 活动对象
   * @param {string} [endDate] - 结束日期（当第一个参数为字符串时）
   * @returns {string|object} 兼容旧版返回字符串；新版传入活动对象返回 {status, label, ddl}
   */
  getActivityStatus(startDate, endDate) {
    const now = new Date();
    // 归一化为日期零点，忽略时分秒
    const stripTime = (d) => {
      const date = new Date(d);
      date.setHours(0, 0, 0, 0);
      return date;
    };
    const today = stripTime(now);

    // 兼容旧版调用：Utils.getActivityStatus(start_date, end_date)
    if (typeof startDate === 'string' && typeof endDate === 'string') {
      const start = stripTime(startDate);
      const end = stripTime(endDate);
      if (today < start) return 'upcoming';
      if (today > end) return 'ended';
      return 'ongoing';
    }

    // 新版调用：Utils.getActivityStatus(activity)
    const activity = startDate || {};
    const regStart = activity.registration_start ? stripTime(activity.registration_start) : null;
    const regEnd = activity.registration_end ? stripTime(activity.registration_end) : null;
    const actStart = stripTime(activity.start_date);
    const actEnd = stripTime(activity.end_date);

    // 报名中
    if (regStart && regEnd && today >= regStart && today <= regEnd) {
      return { status: 'registering', label: '报名中', ddl: activity.registration_end || '' };
    }
    // 进行中
    if (today >= actStart && today <= actEnd) {
      return { status: 'ongoing', label: '进行中', ddl: '' };
    }
    // 已结束
    if (today > actEnd) {
      return { status: 'ended', label: '已结束', ddl: '' };
    }
    // 既未报名也未开始：统一视为报名中（有报名截止则展示 DDL，否则进行中）
    if (activity.registration_end) {
      return { status: 'registering', label: '报名中', ddl: activity.registration_end };
    }
    return { status: 'ongoing', label: '进行中', ddl: '' };
  },

  /**
   * 获取活动短标题
   * @param {object} activity - 活动对象
   * @param {number} maxLen - 最大长度，默认 20
   * @returns {string}
   */
  getShortTitle(activity, maxLen = 20) {
    activity = activity || {};
    if (activity.short_title) {
      return activity.short_title;
    }
    const title = activity.title || '';
    if (!title) {
      return '未命名活动';
    }
    if (title.length <= maxLen) {
      return title;
    }
    return title.slice(0, maxLen) + '…';
  },

  /**
   * 获取学期标识
   * @param {number} month - 月份 1-12
   * @returns {string}
   */
  getSemester(month) {
    if (month >= 2 && month <= 7) return '春季学期';
    if (month >= 9 || month === 1) return '秋季学期';
    return '暑假';
  },

  /**
   * 节流函数
   */
  throttle(fn, delay = 300) {
    let timer = null;
    return function (...args) {
      if (timer) return;
      timer = setTimeout(() => {
        fn.apply(this, args);
        timer = null;
      }, delay);
    };
  },

  /**
   * 防抖函数
   */
  debounce(fn, delay = 300) {
    let timer = null;
    return function (...args) {
      clearTimeout(timer);
      timer = setTimeout(() => fn.apply(this, args), delay);
    };
  },

  /**
   * 生成随机颜色（用于活动卡片背景）
   */
  randomColor(seed) {
    const colors = [
      '#2563EB', '#7c3aed', '#db2777', '#ea580c',
      '#16a34a', '#0891b2', '#4f46e5', '#c026d3'
    ];
    if (seed !== undefined) {
      return colors[seed % colors.length];
    }
    return colors[Math.floor(Math.random() * colors.length)];
  },

  /**
   * 获取URL查询参数
   */
  getQueryParam(name) {
    const url = new URL(window.location.href);
    return url.searchParams.get(name);
  }
};