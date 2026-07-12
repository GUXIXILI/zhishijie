/**
 * 知时节 - 评论相关
 * 职责：加载评论列表、排序切换、发布评论、点赞/取消点赞、举报
 */
const Comments = (() => {
  let activityId = null;
  let sortBy = 'hot'; /* hot | new */
  let currentPage = 1;

  /* 初始化 */
  function init(actId) {
    activityId = actId;
    bindEvents();
    loadComments();
  }

  /* 绑定事件 */
  function bindEvents() {
    const sortBtn = document.getElementById('sort-toggle');
    const submitBtn = document.getElementById('comment-submit');
    const inputEl = document.getElementById('comment-input');

    if (sortBtn) {
      sortBtn.addEventListener('click', () => {
        sortBy = sortBy === 'hot' ? 'new' : 'hot';
        sortBtn.textContent = sortBy === 'hot' ? '最热' : '最新';
        currentPage = 1;
        loadComments();
      });
    }

    if (submitBtn) {
      submitBtn.addEventListener('click', submitComment);
    }

    if (inputEl) {
      inputEl.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' && !e.shiftKey) {
          e.preventDefault();
          submitComment();
        }
      });
    }
  }

  /* 加载评论 */
  async function loadComments() {
    const container = document.getElementById('comments-list');
    if (!container) return;

    container.innerHTML = '<div class="loading"></div>';

    try {
      // API.baseUrl 已经是 /api，这里只需传相对路径 /comments
      const params = '?activity_id=' + activityId + '&sort=' + sortBy + '&page=' + currentPage;
      const data = await API.get('/comments' + params);

      if (data && data.comments) {
        renderComments(data.comments, container);
      } else {
        container.innerHTML = '<p style="color:var(--text-disabled);text-align:center;">暂无评论</p>';
      }
    } catch (err) {
      container.innerHTML = '<p style="color:var(--text-disabled);text-align:center;">暂无评论</p>';
    }
  }

  /* 渲染评论列表 */
  function renderComments(comments, container) {
    if (comments.length === 0) {
      container.innerHTML = '<p style="color:var(--text-disabled);text-align:center;">暂无评论，抢个沙发吧</p>';
      return;
    }

    container.innerHTML = comments.map(c => {
      const date = new Date(c.created_at).toLocaleString('zh-CN');
      return `
        <div class="card" style="margin-bottom:var(--spacing-md);" data-comment-id="${c.id}">
          <div class="card-header">
            <div style="display:flex;align-items:center;gap:var(--spacing-sm);">
              <div class="navbar-avatar" style="width:32px;height:32px;font-size:0.8rem;overflow:hidden;">
                ${c.avatar ? `<img src="${Utils.sanitizeUrl(c.avatar)}" style="width:100%;height:100%;object-fit:cover;border-radius:50%;" alt="">` : Utils.escapeHtml((c.nickname || '?').charAt(0))}
              </div>
              <div>
                <div style="font-weight:600;color:var(--text-primary);">${Utils.escapeHtml(c.nickname || '匿名用户')}</div>
                <div style="font-size:0.75rem;color:var(--text-disabled);">${date}</div>
              </div>
            </div>
          </div>
          <div class="card-body">
            <p style="color:var(--text-secondary);margin-bottom:0;">${Utils.escapeHtml(c.content)}</p>
          </div>
          <div class="card-footer" style="display:flex;justify-content:space-between;align-items:center;">
            <div style="display:flex;gap:var(--spacing-md);align-items:center;">
              <button class="btn btn-sm btn-outline like-btn" data-comment-id="${c.id}" data-liked="${c.liked || false}">
                ${c.liked ? '已赞' : '点赞'} <span class="like-count">${c.likes || 0}</span>
              </button>
            </div>
            <button class="btn btn-sm btn-outline report-btn" data-comment-id="${c.id}">举报</button>
          </div>
        </div>`;
    }).join('');

    /* 绑定点赞事件 */
    container.querySelectorAll('.like-btn').forEach(btn => {
      btn.addEventListener('click', () => toggleLike(btn, btn.dataset.commentId));
    });

    /* 绑定举报事件 */
    container.querySelectorAll('.report-btn').forEach(btn => {
      btn.addEventListener('click', () => reportComment(btn.dataset.commentId));
    });
  }

  /* 提交评论 */
  async function submitComment() {
    const inputEl = document.getElementById('comment-input');
    if (!inputEl) return;

    const content = inputEl.value.trim();
    if (!content) {
      Toast.warning('请输入评论内容');
      return;
    }

    if (!Auth.isLoggedIn()) {
      Toast.warning('请先登录');
      return;
    }

    try {
      await API.post('/api/comments', { activity_id: activityId, content });
      inputEl.value = '';
      Toast.success('评论发布成功');
      loadComments();
    } catch (err) {
      Toast.error(err.message || '评论发布失败');
    }
  }

  /* 点赞/取消点赞 */
  async function toggleLike(btn, commentId) {
    if (!Auth.isLoggedIn()) {
      Toast.warning('请先登录');
      return;
    }

    const isLiked = btn.dataset.liked === 'true';
    try {
      if (isLiked) {
        await API.delete('/api/comments/' + commentId + '/like');
        btn.dataset.liked = 'false';
        btn.innerHTML = '点赞 <span class="like-count">' + (parseInt(btn.querySelector('.like-count').textContent) - 1) + '</span>';
      } else {
        await API.post('/api/comments/' + commentId + '/like');
        btn.dataset.liked = 'true';
        btn.innerHTML = '已赞 <span class="like-count">' + (parseInt(btn.querySelector('.like-count').textContent) + 1) + '</span>';
      }
    } catch (err) {
      Toast.error(err.message || '操作失败');
    }
  }

  /* 举报评论 */
  function reportComment(commentId) {
    if (!Auth.isLoggedIn()) {
      Toast.warning('请先登录');
      return;
    }

    const reasons = ['广告', '虚假信息', '辱骂', '其他'];
    const content = '<div class="form-group"><label class="form-label">举报理由</label><select id="report-reason" class="form-select">' + reasons.map(r => '<option value="' + r + '">' + r + '</option>').join('') + '</select></div>';

    // 使用 utils.js 中统一的 Modal.show 方法
    Modal.show('举报评论', content, [
      { text: '取消', class: 'btn-ghost', onClick: () => {} },
      {
        text: '提交举报',
        class: 'btn-danger',
        onClick: async () => {
          const reason = document.getElementById('report-reason').value;
          try {
            await API.post('/api/comments/' + commentId + '/report', { reason });
            Toast.success('举报已提交');
          } catch (err) {
            Toast.error(err.message || '举报失败');
          }
        }
      }
    ]);
  }

  return { init, loadComments };
})();