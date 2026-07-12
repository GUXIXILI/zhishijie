/* ============================================================
   知时节 - 认证相关 (auth.js)
   登录/注册页面渲染和逻辑
   ============================================================ */

const Auth = {
  /** 当前注册步骤 */
  registerStep: 1,
  /** 注册表单数据 */
  registerData: {},

  /**
   * 渲染登录页面
   */
  renderLogin() {
    const main = document.getElementById('mainContent');
    main.innerHTML = `
      <div class="auth-page page-transition">
        <div class="auth-container">
          <div class="auth-brand">
            <h1>✦ 知时节</h1>
            <p>大学生活动日历平台<br>发现精彩、组队参赛、赢取荣誉</p>
            <div class="brand-features">
              <div class="brand-feature">📅 活动日历可视化</div>
              <div class="brand-feature">🤝 智能组队匹配</div>
              <div class="brand-feature">💬 实时聊天交流</div>
            </div>
          </div>
          <div class="auth-form-section">
            <h2 id="authFormTitle">登录</h2>
            <div id="authFormContent"></div>
            <div class="auth-switch" id="authSwitch"></div>
          </div>
        </div>
      </div>
    `;
    this.renderLoginForm();
  },

  /**
   * 渲染登录表单
   */
  renderLoginForm() {
    document.getElementById('authFormTitle').textContent = '登录';
    document.getElementById('authFormContent').innerHTML = `
      <form id="loginForm" onsubmit="Auth.handleLogin(event)">
        <div class="form-group">
          <label class="form-label">手机号 / 邮箱</label>
          <input type="text" class="form-input" id="loginAccount" placeholder="请输入手机号或邮箱" required>
        </div>
        <div class="form-group">
          <label class="form-label">密码</label>
          <input type="password" class="form-input" id="loginPassword" placeholder="请输入密码" required>
        </div>
        <div id="loginError" class="form-error" style="display:none"></div>
        <button type="submit" class="btn btn-primary btn-block btn-lg mt-2">登 录</button>
      </form>
    `;
    document.getElementById('authSwitch').innerHTML = `
      还没有账号？<a onclick="Auth.renderRegisterForm()">立即注册</a>
    `;
  },

  /**
   * 处理登录
   */
  async handleLogin(e) {
    e.preventDefault();
    const account = document.getElementById('loginAccount').value.trim();
    const password = document.getElementById('loginPassword').value;
    const errorEl = document.getElementById('loginError');

    if (!account || !password) {
      errorEl.textContent = '请填写完整信息';
      errorEl.style.display = 'block';
      return;
    }

    try {
      const res = await API.auth.login(account, password);
      localStorage.setItem('token', res.token);
      localStorage.setItem('user', JSON.stringify(res.user));
      Toast.success('登录成功');
      App.updateNav();
      App._initChatFloat();
      App.navigate('/calendar');
    } catch (err) {
      errorEl.textContent = err.message || '登录失败';
      errorEl.style.display = 'block';
    }
  },

  /**
   * 渲染注册表单
   */
  renderRegisterForm() {
    // 直接访问 /register 时先渲染登录页外壳，保证注册表单有容器可用
    if (!document.getElementById('authFormTitle')) {
      this.renderLogin();
    }
    this.registerStep = 1;
    this.registerData = {};
    document.getElementById('authFormTitle').textContent = '注册';
    document.getElementById('authSwitch').innerHTML = `
      已有账号？<a onclick="Auth.renderLoginForm()">立即登录</a>
    `;
    this._renderStep();
  },

  /**
   * 渲染当前注册步骤
   */
  _renderStep() {
    const content = document.getElementById('authFormContent');
    const stepsHtml = `
      <div class="register-steps">
        <div class="register-step ${this.registerStep >= 1 ? 'active' : ''} ${this.registerStep > 1 ? 'done' : ''}">
          <div class="step-dot">${this.registerStep > 1 ? '✓' : '1'}</div>
          <div class="step-label">基本信息</div>
        </div>
        <div class="register-step ${this.registerStep >= 2 ? 'active' : ''} ${this.registerStep > 2 ? 'done' : ''}">
          <div class="step-dot">${this.registerStep > 2 ? '✓' : '2'}</div>
          <div class="step-label">详细资料</div>
        </div>
        <div class="register-step ${this.registerStep >= 3 ? 'active' : ''}">
          <div class="step-dot">3</div>
          <div class="step-label">完成确认</div>
        </div>
      </div>
    `;

    if (this.registerStep === 1) {
      content.innerHTML = stepsHtml + this._getStep1Html();
    } else if (this.registerStep === 2) {
      content.innerHTML = stepsHtml + this._getStep2Html();
    } else if (this.registerStep === 3) {
      content.innerHTML = stepsHtml + this._getStep3Html();
    }
  },

  /**
   * 步骤1：基本信息
   */
  _getStep1Html() {
    return `
      <form id="regStep1" onsubmit="Auth.handleStep1(event)">
        <div class="form-group">
          <label class="form-label">角色</label>
          <select class="form-select" id="regRole" required>
            <option value="">请选择角色</option>
            <option value="student">学生</option>
            <option value="organizer">举办方</option>
          </select>
        </div>
        <div class="form-group">
          <label class="form-label">账号名称</label>
          <input type="text" class="form-input" id="regName" placeholder="起一个响亮的名字" required>
        </div>
        <div class="form-group">
          <label class="form-label">手机号</label>
          <input type="text" class="form-input" id="regPhone" placeholder="请输入手机号" required>
        </div>
        <div class="form-group">
          <label class="form-label">邮箱</label>
          <input type="email" class="form-input" id="regEmail" placeholder="请输入邮箱" required>
        </div>
        <div class="form-group">
          <label class="form-label">密码</label>
          <input type="password" class="form-input" id="regPassword" placeholder="至少8位，含大小写+数字+特殊字符" required minlength="8">
        </div>
        <div id="regStep1Error" class="form-error" style="display:none"></div>
        <button type="submit" class="btn btn-primary btn-block">下一步</button>
      </form>
    `;
  },

  handleStep1(e) {
    e.preventDefault();
    const role = document.getElementById('regRole').value;
    const name = document.getElementById('regName').value.trim();
    const phone = document.getElementById('regPhone').value.trim();
    const email = document.getElementById('regEmail').value.trim();
    const password = document.getElementById('regPassword').value;
    const errorEl = document.getElementById('regStep1Error');

    if (!role || !name || !phone || !email || !password) {
      errorEl.textContent = '请填写所有必填项';
      errorEl.style.display = 'block';
      return;
    }
    // 前端密码强度校验，与后端保持一致：8位以上，含大小写+数字+特殊字符
    if (password.length < 8) {
      errorEl.textContent = '密码至少8位';
      errorEl.style.display = 'block';
      return;
    }
    const pwdRegex = /^(?=.*[a-z])(?=.*[A-Z])(?=.*\d)(?=.*[!@#$%^&*()_+\-=\[\]{};':"\\|,.<>\/?]).{8,}$/;
    if (!pwdRegex.test(password)) {
      errorEl.textContent = '密码需包含大小写字母、数字和特殊字符';
      errorEl.style.display = 'block';
      return;
    }

    this.registerData = { role, name, phone, email, password };
    this.registerStep = 2;
    this._renderStep();
  },

  /**
   * 步骤2：详细资料（改为可选，可跳过）
   */
  _getStep2Html() {
    const isStudent = this.registerData.role === 'student';
    let fieldsHtml = '';
    if (isStudent) {
      fieldsHtml = `
        <div class="form-group">
          <label class="form-label">学校名称（选填）</label>
          <input type="text" class="form-input" id="regSchoolName" placeholder="请输入学校全称">
        </div>
        <div class="form-group">
          <label class="form-label">学校等级（选填）</label>
          <select class="form-select" id="regSchoolLevel">
            <option value="">请选择</option>
            <option value="C9">C9</option>
            <option value="985">985</option>
            <option value="211">211</option>
            <option value="其他">其他</option>
          </select>
        </div>
        <div class="form-group">
          <label class="form-label">学校地区（选填）</label>
          <input type="text" class="form-input" id="regSchoolRegion" placeholder="如：北京、上海、广东">
        </div>
      `;
    } else {
      fieldsHtml = `
        <div class="form-group">
          <label class="form-label">举办方名称（选填）</label>
          <input type="text" class="form-input" id="regOrgName" placeholder="请输入举办方名称">
        </div>
        <div class="form-group">
          <label class="form-label">联系人（选填）</label>
          <input type="text" class="form-input" id="regContact" placeholder="请输入联系人姓名">
        </div>
      `;
    }

    return `
      <form id="regStep2" onsubmit="Auth.handleStep2(event)">
        ${fieldsHtml}
        <div class="form-group">
          <label class="form-label">真实姓名（选填）</label>
          <input type="text" class="form-input" id="regRealName" placeholder="请输入真实姓名">
        </div>
        <div class="form-group">
          <label class="form-label">身份证号（选填）</label>
          <input type="text" class="form-input" id="regIdCard" placeholder="请输入身份证号">
        </div>
        <div id="regStep2Error" class="form-error" style="display:none"></div>
        <div style="display:flex;gap:10px;">
          <button type="button" class="btn btn-ghost" onclick="Auth.registerStep=1;Auth._renderStep()">上一步</button>
          <button type="button" class="btn btn-ghost" onclick="Auth.skipStep2()">跳过</button>
          <button type="submit" class="btn btn-primary" style="flex:1">下一步</button>
        </div>
      </form>
    `;
  },

  handleStep2(e) {
    e.preventDefault();
    const isStudent = this.registerData.role === 'student';

    // 步骤2所有字段均为选填，仅收集用户愿意提供的信息
    if (isStudent) {
      this.registerData.school_name = document.getElementById('regSchoolName').value.trim() || '';
      this.registerData.school_level = document.getElementById('regSchoolLevel').value || '';
      this.registerData.school_region = document.getElementById('regSchoolRegion').value.trim() || '';
    } else {
      const orgName = document.getElementById('regOrgName').value.trim();
      const contact = document.getElementById('regContact').value.trim();
      this.registerData.school_name = orgName || '';
      this.registerData.school_level = orgName ? '其他' : '';
      this.registerData.school_region = '';
      // 联系人信息暂存到 real_name 字段，便于后端统一接收
      this.registerData.contact = contact || '';
    }

    this.registerData.real_name = document.getElementById('regRealName').value.trim() || '';
    this.registerData.id_card = document.getElementById('regIdCard').value.trim() || '';
    // 用户选择继续填写，则不作为跳过注册处理，由后端根据资料完整度判定游客状态
    delete this.registerData.is_guest;
    this.registerStep = 3;
    this._renderStep();
  },

  /**
   * 跳过步骤2，直接以游客身份完成注册
   */
  skipStep2() {
    // 清除可能已填写但未提交的详细资料
    this.registerData.school_name = '';
    this.registerData.school_level = '';
    this.registerData.school_region = '';
    this.registerData.real_name = '';
    this.registerData.id_card = '';
    this.registerData.contact = '';
    this.registerData.is_guest = true;
    this.handleRegister();
  },

  /**
   * 步骤3：确认提交
   */
  _getStep3Html() {
    const d = this.registerData;
    const rows = [
      ['角色', d.role === 'student' ? '学生' : '举办方'],
      ['账号名称', d.name],
      ['手机号', d.phone],
      ['邮箱', d.email],
      ['真实姓名', d.real_name],
      ['身份证号', d.id_card.replace(/(\d{6})\d{8}(.{4})/, '$1********$2')]
    ];
    if (d.role === 'student') {
      rows.push(
        ['学校名称', d.school_name],
        ['学校等级', d.school_level],
        ['学校地区', d.school_region]
      );
    } else {
      rows.push(['举办方名称', d.school_name]);
    }

    const rowsHtml = rows.map(([label, value]) => `
      <div style="display:flex;justify-content:space-between;padding:8px 0;border-bottom:1px solid rgba(255,255,255,0.04);">
        <span style="color:var(--text-disabled);">${label}</span>
        <span>${Utils.escapeHtml(String(value))}</span>
      </div>
    `).join('');

    return `
      <div style="margin-bottom:16px;font-size:0.85rem;">${rowsHtml}</div>
      <div id="regStep3Error" class="form-error" style="display:none"></div>
      <div style="display:flex;gap:10px;">
        <button type="button" class="btn btn-ghost" onclick="Auth.registerStep=2;Auth._renderStep()">上一步</button>
        <button type="button" class="btn btn-primary" style="flex:1" onclick="Auth.handleRegister()">确认注册</button>
      </div>
    `;
  },

  /**
   * 提交注册
   */
  async handleRegister() {
    const errorEl = document.getElementById('regStep3Error') || document.getElementById('regStep2Error');
    try {
      const res = await API.auth.register(this.registerData);
      // 注册成功后自动登录，避免用户再次输入账号密码
      localStorage.setItem('token', res.token);
      localStorage.setItem('user', JSON.stringify(res.user));
      App.updateNav();

      // 弹出引导弹窗，提示用户完善个人资料
      Modal.show('注册成功', '注册成功！是否立即完善个人资料？', [
        {
          text: '稍后再说',
          class: 'btn-ghost',
          onClick: () => {
            App.navigate('/calendar');
          }
        },
        {
          text: '去完善',
          class: 'btn-primary',
          onClick: () => {
            App.navigate('/profile');
          }
        }
      ]);
    } catch (err) {
      if (errorEl) {
        errorEl.textContent = err.message || '注册失败';
        errorEl.style.display = 'block';
      } else {
        Toast.error(err.message || '注册失败');
      }
    }
  }
};