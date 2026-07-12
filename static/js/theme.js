/* ============================================================
   知时节 - 主题管理模块 (theme.js)
   职责：浅色/深色主题切换、localStorage 持久化、初始化
   ============================================================ */

const Theme = {
  /** localStorage 中存储主题偏好的键名 */
  STORAGE_KEY: 'zhishijie-theme',

  /** 支持的两种主题 */
  LIGHT: 'light',
  DARK: 'dark',

  /**
   * 初始化主题
   * - 优先从 localStorage 读取用户偏好
   * - 未保存时默认使用浅色主题
   * - 将主题属性设置到 document.documentElement 的 data-theme 上
   */
  init() {
    const savedTheme = this.getTheme();
    this.setTheme(savedTheme, false);
  },

  /**
   * 设置主题
   * @param {string} theme - 'light' 或 'dark'
   * @param {boolean} [save=true] - 是否持久化到 localStorage
   */
  setTheme(theme, save = true) {
    const validTheme = theme === this.DARK ? this.DARK : this.LIGHT;
    document.documentElement.setAttribute('data-theme', validTheme);
    if (save) {
      localStorage.setItem(this.STORAGE_KEY, validTheme);
    }
    this._updateSettingsPanel(validTheme);
  },

  /**
   * 获取当前主题
   * @returns {string} 'light' 或 'dark'
   */
  getTheme() {
    const saved = localStorage.getItem(this.STORAGE_KEY);
    if (saved === this.DARK || saved === this.LIGHT) {
      return saved;
    }
    // 默认使用浅色主题
    return this.LIGHT;
  },

  /**
   * 切换主题（在浅色与深色之间切换）
   */
  toggle() {
    const nextTheme = this.getTheme() === this.DARK ? this.LIGHT : this.DARK;
    this.setTheme(nextTheme);
  },

  /**
   * 判断当前是否为深色主题
   * @returns {boolean}
   */
  isDark() {
    return this.getTheme() === this.DARK;
  },

  /**
   * 同步设置面板中当前主题的选中状态
   * @private
   */
  _updateSettingsPanel(theme) {
    document.querySelectorAll('.theme-option').forEach((btn) => {
      btn.classList.toggle('active', btn.dataset.theme === theme);
    });
  },

  /**
   * 绑定页面设置浮窗交互
   * - 设置按钮点击展开/收起设置浮窗
   * - 点击浮窗外部区域关闭浮窗
   * - 主题选项点击即时切换主题并持久化
   */
  bindUI() {
    const settingsBtn = document.getElementById('settingsBtn');
    const settingsDropdown = document.getElementById('settingsDropdown');
    if (!settingsBtn || !settingsDropdown) return;

    settingsBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      settingsDropdown.classList.toggle('active');
    });

    settingsDropdown.addEventListener('click', (e) => {
      e.stopPropagation();
    });

    settingsDropdown.querySelectorAll('.theme-option').forEach((btn) => {
      btn.addEventListener('click', () => {
        this.setTheme(btn.dataset.theme);
        settingsDropdown.classList.remove('active');
      });
    });

    document.addEventListener('click', () => {
      settingsDropdown.classList.remove('active');
    });

    this._updateSettingsPanel(this.getTheme());
  }
};
