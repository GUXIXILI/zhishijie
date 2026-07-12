/**
 * 知时节 - 导航栏组件
 * 职责：根据登录状态和角色动态显示导航项，右侧显示用户头像/昵称
 */
const Nav = (() => {
  let themeToggleBtn = null;

  /* 获取用户信息 */
  function getUser() {
    try {
      const user = localStorage.getItem('user');
      return user ? JSON.parse(user) : null;
    } catch (e) { return null; }
  }

  function isLoggedIn() {
    return !!localStorage.getItem('token');
  }

  /* 渲染导航栏 */
  function render() {
    const navEl = document.getElementById('navbar');
    if (!navEl) return;

    const loggedIn = isLoggedIn();
    const user = getUser();
    const isAdmin = user && user.role === 'admin';
    const isOrganizer = user && user.role === 'organizer';

    let menuItems = '';

    if (loggedIn) {
      menuItems += '<a href="/index.html" class="navbar-link">活动日历</a>';
      if (isAdmin) {
        menuItems += '<a href="/index.html#/admin/users" class="navbar-link">后台管理</a>';
      }
      if (isOrganizer || isAdmin) {
        menuItems += '<a href="/index.html#/publish" class="navbar-link">发布活动</a>';
      }
    } else {
      menuItems += '<a href="/index.html" class="navbar-link">活动日历</a>';
    }

    /* 用户区域 */
    if (loggedIn && user) {
      const initial = user.nickname ? Utils.escapeHtml(user.nickname.charAt(0).toUpperCase()) : 'U';
      menuItems += '<div class="navbar-user" id="navbar-user">';
      menuItems += '<div class="navbar-avatar">' + initial + '</div>';
      menuItems += '<span class="navbar-name">' + Utils.escapeHtml(user.nickname || '用户') + '</span>';
      menuItems += '</div>';
    } else {
      menuItems += '<a href="/login.html" class="btn btn-primary btn-sm">登录</a>';
      menuItems += '<a href="/register.html" class="btn btn-outline btn-sm">注册</a>';
    }

    navEl.innerHTML = `
      <div class="navbar-container">
        <a href="/index.html" class="navbar-brand">知时节</a>
        <div class="navbar-menu">
          ${menuItems}
        </div>
      </div>
    `;

    /* 主题切换 */
    const themeBtn = document.getElementById('theme-toggle');
    if (themeBtn) {
      themeBtn.addEventListener('click', toggleTheme);
      themeToggleBtn = themeBtn;
    }

    /* 用户菜单下拉 */
    const userEl = document.getElementById('navbar-user');
    if (userEl) {
      userEl.addEventListener('click', showUserMenu);
    }

    /* 高亮当前页 */
    highlightCurrentPage();
  }

  /* 高亮当前页导航项 */
  function highlightCurrentPage() {
    const currentPath = window.location.pathname;
    const links = document.querySelectorAll('.navbar-link');
    links.forEach(link => {
      const href = link.getAttribute('href');
      if (href && currentPath.endsWith(href.replace(/^\//, ''))) {
        link.classList.add('active');
      }
    });
  }

  /* 主题切换 */
  function toggleTheme() {
    const isLight = document.body.classList.toggle('light-mode');
    localStorage.setItem('theme', isLight ? 'light' : 'dark');
    if (themeToggleBtn) {
      themeToggleBtn.textContent = isLight ? '暗' : '亮';
    }
  }

  /* 初始化主题 */
  function initTheme() {
    const savedTheme = localStorage.getItem('theme');
    if (savedTheme === 'light') {
      document.body.classList.add('light-mode');
    }
  }

  /* 用户菜单 */
  function showUserMenu(e) {
    e.stopPropagation();
    const existing = document.getElementById('user-dropdown');
    if (existing) {
      existing.remove();
      return;
    }

    const menu = document.createElement('div');
    menu.id = 'user-dropdown';
    menu.style.cssText = 'position:absolute;top:60px;right:0;background:var(--bg-card);border:1px solid var(--border-color);border-radius:var(--radius-md);box-shadow:var(--shadow-lg);z-index:1000;min-width:150px;padding:0.5rem;';
    menu.innerHTML = `
      <a href="/index.html#/profile" style="display:block;padding:0.5rem 0.75rem;color:var(--text-primary);border-radius:var(--radius-sm);">个人中心</a>
      <a href="/index.html#/chat/world" style="display:block;padding:0.5rem 0.75rem;color:var(--text-primary);border-radius:var(--radius-sm);">我的好友</a>
      <div style="height:1px;background:var(--border-color);margin:0.25rem 0;"></div>
      <a href="#" id="logout-btn" style="display:block;padding:0.5rem 0.75rem;color:var(--color-danger);border-radius:var(--radius-sm);">退出登录</a>
    `;

    const userEl = document.getElementById('navbar-user');
    userEl.parentElement.style.position = 'relative';
    userEl.parentElement.appendChild(menu);

    document.getElementById('logout-btn').addEventListener('click', (e) => {
      e.preventDefault();
      localStorage.removeItem('token');
      localStorage.removeItem('user');
      window.location.href = '/index.html';
    });

    setTimeout(() => {
      document.addEventListener('click', function closeMenu() {
        menu.remove();
        document.removeEventListener('click', closeMenu);
      }, { once: true });
    }, 0);
  }

  return { render, initTheme, toggleTheme };
})();

/* 页面加载时初始化导航栏 */
document.addEventListener('DOMContentLoaded', () => {
  Nav.initTheme();
  Nav.render();
});