/* ============================================================
   知时节 - API请求封装 (api.js)
   统一处理fetch请求、自动携带Authorization、错误处理
   ============================================================ */

const API = {
  baseUrl: '/api',

  /**
   * 获取存储的 token
   */
  getToken() {
    return localStorage.getItem('token');
  },

  /**
   * 通用请求方法
   * @param {string} url - 请求路径
   * @param {object} options - fetch 选项
   * @returns {Promise<object>}
   */
  async request(url, options = {}) {
    const token = this.getToken();
    const headers = {
      'Content-Type': 'application/json',
      ...options.headers
    };

    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }

    try {
      const response = await fetch(`${this.baseUrl}${url}`, {
        ...options,
        headers
      });

      // 处理 401 未授权
      if (response.status === 401) {
        localStorage.removeItem('token');
        localStorage.removeItem('user');
        if (typeof App !== 'undefined' && App.updateNav) {
          App.updateNav();
        }
        if (typeof App !== 'undefined' && App.navigate && window.location.hash !== '#/login') {
          Toast.warning('登录已过期，请重新登录');
          App.navigate('/login');
        }
        throw new Error('未授权');
      }

      // 处理 403 禁止访问
      if (response.status === 403) {
        Toast.error('权限不足');
        throw new Error('权限不足');
      }

      const data = await response.json();

      // 处理业务错误
      if (!response.ok) {
        throw new Error(data.detail || data.message || `请求失败 (${response.status})`);
      }

      // 解包后端统一响应格式 {"code": 0, "message": "...", "data": ...}
      // 该格式用于移动端及新版接口，旧版直接返回数据的接口不受影响
      if (data && typeof data === 'object' && 'code' in data) {
        if (data.code !== 0) {
          throw new Error(data.message || '请求失败');
        }
        return data.data;
      }

      return data;
    } catch (error) {
      if (error.name === 'TypeError' && error.message === 'Failed to fetch') {
        Toast.error('网络连接失败，请检查网络');
      }
      throw error;
    }
  },

  /**
   * GET 请求
   */
  get(url, params = {}) {
    const query = new URLSearchParams();
    Object.keys(params).forEach(key => {
      if (params[key] !== undefined && params[key] !== null && params[key] !== '') {
        query.append(key, params[key]);
      }
    });
    const queryStr = query.toString();
    const fullUrl = queryStr ? `${url}?${queryStr}` : url;
    return this.request(fullUrl, { method: 'GET' });
  },

  /**
   * POST 请求
   */
  post(url, body = {}) {
    return this.request(url, {
      method: 'POST',
      body: JSON.stringify(body)
    });
  },

  /**
   * PUT 请求
   */
  put(url, body = {}) {
    return this.request(url, {
      method: 'PUT',
      body: JSON.stringify(body)
    });
  },

  /**
   * DELETE 请求
   */
  delete(url) {
    return this.request(url, { method: 'DELETE' });
  },

  /* ========== 认证相关 ========== */
  auth: {
    login(account, password) {
      return API.post('/auth/login', { account, password });
    },
    register(data) {
      return API.post('/auth/register', data);
    },
    getMe() {
      return API.get('/auth/me');
    },
    updateProfile(data) {
      return API.put('/auth/profile', data);
    }
  },

  /* ========== 日历相关 ========== */
  calendar: {
    getDefault(year, month) {
      return API.get('/calendar/default', { year, month });
    },
    getFavorites(year, month) {
      return API.get('/calendar/favorites', { year, month });
    },
    /**
     * 获取全年横向时间轴日历数据
     * @param {number} year - 年份
     * @param {string} type - 日历类型：default | favorites
     */
    getYear(year, type = 'default') {
      return API.get(`/calendar/year/${year}`, { type });
    }
  },

  /* ========== 活动相关 ========== */
  activities: {
    create(data) {
      return API.post('/activities', data);
    },
    list(params) {
      return API.get('/activities', params);
    },
    get(id) {
      return API.get(`/activities/${id}`);
    },
    update(id, data) {
      return API.put(`/activities/${id}`, data);
    },
    delete(id) {
      return API.delete(`/activities/${id}`);
    },
    search(params) {
      return API.get('/activities/search', params);
    },
    hot(params) {
      return API.get('/activities/hot', params);
    },
    recommended(params) {
      return API.get('/activities/recommended', params);
    },
    getTags() {
      return API.get('/activities/tags');
    }
  },

  /* ========== 自选相关 ========== */
  favorites: {
    add(activityId) {
      return API.post('/favorites', { activity_id: activityId });
    },
    remove(activityId) {
      return API.delete(`/favorites/${activityId}`);
    },
    check(activityId) {
      return API.get(`/favorites/${activityId}/check`);
    }
  },

  /* ========== 评论相关 ========== */
  comments: {
    list(activityId, sort = 'latest') {
      return API.get(`/comments/${activityId}`, { sort });
    },
    create(activityId, content) {
      return API.post('/comments', { activity_id: activityId, content });
    },
    like(id) {
      return API.post(`/comments/${id}/like`);
    },
    unlike(id) {
      return API.delete(`/comments/${id}/like`);
    },
    report(id, reason) {
      return API.post(`/comments/${id}/report`, { reason });
    }
  },

  /* ========== 匹配相关 ========== */
  matching: {
    enter(activityId) {
      return API.post('/matching/enter', { activity_id: activityId });
    },
    setConditions(conditions) {
      return API.post('/matching/conditions', conditions);
    },
    getResult(activityId) {
      return API.get('/matching/result', { activity_id: activityId });
    },
    createTeam(activityId, name) {
      return API.post('/matching/team/create', { activity_id: activityId, name });
    },
    // 前端传入的是 activity_id，后端通过 /team/by_activity/{activity_id} 查询当前用户在该活动的队伍
    getTeam(activityId) {
      return API.get(`/matching/team/by_activity/${activityId}`);
    },
    leaveTeam(id) {
      return API.post(`/matching/team/${id}/leave`);
    },
    disbandTeam(id) {
      return API.post(`/matching/team/${id}/disband`);
    }
  },

  /* ========== 聊天相关 ========== */
  chat: {
    getHistory(channelType, channelId) {
      return API.get(`/chat/history/${channelType}/${channelId}`);
    }
  },

  /* ========== 好友相关 ========== */
  friends: {
    search(keyword) {
      return API.get('/friends/search', { keyword });
    },
    sendRequest(addresseeUid) {
      return API.post('/friends/request', { addressee_uid: addresseeUid });
    },
    accept(requesterId) {
      return API.post('/friends/accept', { requester_id: requesterId });
    },
    reject(requesterId) {
      return API.post('/friends/reject', { requester_id: requesterId });
    },
    getList() {
      return API.get('/friends/list');
    }
  },

  /* ========== AI 助手 ========== */
  ai: {
    chat(message) {
      return API.post('/ai/chat', { message });
    }
  },

  /* ========== 后台管理 ========== */
  admin: {
    getUsers(params) {
      return API.get('/admin/users', params);
    },
    updateUser(id, data) {
      return API.put(`/admin/users/${id}`, data);
    },
    deleteUser(id) {
      return API.delete(`/admin/users/${id}`);
    },
    getActivities() {
      return API.get('/admin/activities');
    },
    updateActivity(id, data) {
      return API.put(`/admin/activities/${id}`, data);
    },
    deleteActivity(id) {
      return API.delete(`/admin/activities/${id}`);
    },
    addCalendar(data) {
      return API.post('/admin/calendar', data);
    },
    updateCalendar(id, data) {
      return API.put(`/admin/calendar/${id}`, data);
    },
    deleteCalendar(id) {
      return API.delete(`/admin/calendar/${id}`);
    },
    getReports() {
      return API.get('/admin/reports');
    },
    handleReport(id, data) {
      return API.put(`/admin/reports/${id}`, data || { status: 'resolved' });
    },
    getReputation(userId) {
      return API.get(`/admin/reputation/${userId}`);
    }
  }
};