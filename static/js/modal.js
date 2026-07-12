/**
 * 知时节 - 模态框组件
 * 职责：显示确认对话框、表单弹窗
 */
const Modal = (() => {
  /**
   * 创建模态框
   * @param {Object} options
   * @param {string} options.title - 标题
   * @param {string} options.content - 内容（HTML 字符串）
   * @param {Array} options.buttons - 按钮数组 [{text, type, onClick}]
   * @param {boolean} options.closable - 是否可关闭，默认 true
   */
  function create(options = {}) {
    const { title = '', content = '', buttons = [], closable = true } = options;

    const backdrop = document.createElement('div');
    backdrop.className = 'modal-backdrop';

    const modal = document.createElement('div');
    modal.className = 'modal';

    let headerHtml = '';
    if (title || closable) {
      headerHtml = `
        <div class="modal-header">
          <h3 class="modal-title">${title}</h3>
          ${closable ? '<button class="modal-close">&times;</button>' : ''}
        </div>`;
    }

    let footerHtml = '';
    if (buttons.length > 0) {
      footerHtml = `
        <div class="modal-footer">
          ${buttons.map(b => {
            const btnClass = b.type === 'danger' ? 'btn-danger' : b.type === 'primary' ? 'btn-primary' : 'btn-outline';
            return `<button class="btn ${btnClass} modal-btn" data-action="${b.action || ''}">${b.text}</button>`;
          }).join('')}
        </div>`;
    }

    modal.innerHTML = `
      ${headerHtml}
      <div class="modal-body">${content}</div>
      ${footerHtml}
    `;

    backdrop.appendChild(modal);
    document.body.appendChild(backdrop);

    /* 关闭事件 */
    function closeModal() {
      backdrop.remove();
    }

    if (closable) {
      const closeBtn = modal.querySelector('.modal-close');
      if (closeBtn) {
        closeBtn.addEventListener('click', closeModal);
      }
      backdrop.addEventListener('click', (e) => {
        if (e.target === backdrop) {
          closeModal();
        }
      });
    }

    /* 按钮事件 */
    buttons.forEach((btnDef, index) => {
      const btn = modal.querySelectorAll('.modal-btn')[index];
      if (btn && btnDef.onClick) {
        btn.addEventListener('click', () => {
          const result = btnDef.onClick(closeModal, modal);
          if (btnDef.closeOnClick !== false && result !== false) {
            closeModal();
          }
        });
      }
    });

    return { backdrop, modal, close: closeModal };
  }

  /* 确认对话框 */
  function confirm(message, onConfirm, onCancel) {
    return create({
      title: '确认操作',
      content: '<p>' + message + '</p>',
      buttons: [
        { text: '取消', type: 'outline', onClick: (close) => { if (onCancel) onCancel(); } },
        { text: '确认', type: 'primary', onClick: (close) => { if (onConfirm) onConfirm(); } }
      ]
    });
  }

  /* 提示对话框 */
  function alert(message, onOk) {
    return create({
      title: '提示',
      content: '<p>' + message + '</p>',
      buttons: [
        { text: '确定', type: 'primary', onClick: (close) => { if (onOk) onOk(); } }
      ]
    });
  }

  return { create, confirm, alert };
})();