/**
 * 知时节 - Toast 通知组件
 * 职责：显示成功/错误/警告/信息提示，自动消失
 */
const Toast = (() => {
  let container = null;

  function getContainer() {
    if (!container) {
      container = document.createElement('div');
      container.className = 'toast-container';
      document.body.appendChild(container);
    }
    return container;
  }

  /**
   * 显示 toast
   * @param {string} message - 提示消息
   * @param {string} type - 类型：success/error/warning/info
   * @param {number} duration - 自动消失毫秒，默认 3000
   */
  function show(message, type = 'info', duration = 3000) {
    const containerEl = getContainer();

    const iconMap = {
      success: 'OK',
      error: '!',
      warning: '!',
      info: 'i'
    };

    const toastEl = document.createElement('div');
    toastEl.className = 'toast toast-' + type;
    toastEl.innerHTML = `
      <div class="toast-icon">${iconMap[type] || 'i'}</div>
      <div class="toast-content">
        <div class="toast-message">${escapeHtml(message)}</div>
      </div>
      <button class="toast-close" onclick="this.parentElement.remove()">x</button>
    `;

    containerEl.appendChild(toastEl);

    /* 触发动画 */
    requestAnimationFrame(() => {
      toastEl.classList.add('show');
    });

    /* 自动消失 */
    if (duration > 0) {
      setTimeout(() => {
        toastEl.classList.add('hide');
        toastEl.addEventListener('animationend', () => {
          if (toastEl.parentElement) {
            toastEl.remove();
          }
        });
      }, duration);
    }

    return toastEl;
  }

  function success(message, duration) {
    return show(message, 'success', duration);
  }

  function error(message, duration) {
    return show(message, 'error', duration);
  }

  function warning(message, duration) {
    return show(message, 'warning', duration);
  }

  function info(message, duration) {
    return show(message, 'info', duration);
  }

  function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
  }

  return { show, success, error, warning, info };
})();