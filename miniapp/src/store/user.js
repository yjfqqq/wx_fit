import { defineStore } from "pinia";
import { authApi } from "@/api";
import { clearToken, doLogin, getToken } from "@/api/request";
import { BASE_URL } from "@/config";

const staticRoot = BASE_URL.replace(/\/api\/v1\/?$/, "");
// 头像 data URI 的本地缓存：接口又大又慢（base64 走 callContainer），
// 先用缓存秒显，接口在后台刷新。拿到空（容器回收）时保留旧图。
const AVATAR_CACHE_KEY = "fit_avatar_cache";

function readAvatarCache() {
  try {
    return uni.getStorageSync(AVATAR_CACHE_KEY) || "";
  } catch (e) {
    return "";
  }
}

export const useUserStore = defineStore("user", {
  state: () => ({
    token: "",
    profile: null,
    goal: null,
    // 头像走后端经 callContainer 返回的 data URI（无需域名白名单）
    avatarDataUri: "",
  }),
  getters: {
    isLogin: (s) => !!s.token,
    displayName: (s) => s.profile?.nickname || "运动达人",
    avatarFullUrl: (s) => {
      const u = s.profile?.avatar_url;
      if (!u) return "";
      if (u.startsWith("http")) return u;
      return staticRoot + u;
    },
    // 展示用头像：优先 data URI，兜底网络 URL（本地调试直连时可用）
    avatarSrc: (s) => s.avatarDataUri || s.avatarFullUrl,
  },
  actions: {
    restore() {
      this.token = getToken();
      // 头像缓存同步恢复：冷启动进「我的」不用等接口就有头像
      this.avatarDataUri = readAvatarCache();
    },
    async ensureLogin() {
      if (!this.token) {
        await doLogin();
        this.token = getToken();
      }
      if (!this.profile) {
        await this.loadProfile();
      }
    },
    async loadProfile() {
      try {
        // 昵称资料和目标互不依赖，串行等两趟纯属浪费
        const [profile, goal] = await Promise.all([authApi.me(), authApi.getGoal()]);
        this.profile = profile;
        this.goal = goal;
      } catch (e) {
        /* 失败不阻塞页面 */
      }
    },
    async saveProfile(data) {
      this.profile = await authApi.updateProfile(data);
      return this.profile;
    },
    async saveGoal(data) {
      this.goal = await authApi.setGoal(data);
    },
    /**
     * 经 callContainer 取头像的 data URI。
     * 头像存在容器磁盘上，云托管扩缩容/重启后可能被回收，
     * 那时后端返回空 data_uri——**保留缓存里的旧图继续展示**，不清空。
     */
    async loadAvatarData() {
      try {
        const r = await authApi.getAvatar();
        const uri = (r && r.data_uri) || "";
        if (!uri) return; // 容器回收：静默沿用缓存旧图
        this.avatarDataUri = uri;
        try {
          uni.setStorageSync(AVATAR_CACHE_KEY, uri);
        } catch (e) {
          /* 存储失败只影响下次首显速度 */
        }
      } catch (e) {
        /* 请求失败保留缓存旧头像 */
      }
    },
    resetAvatarLocal() {
      this.avatarDataUri = "";
      try {
        uni.removeStorageSync(AVATAR_CACHE_KEY);
      } catch (e) {}
    },
    logout() {
      clearToken();
      this.token = "";
      this.profile = null;
      this.goal = null;
      this.avatarDataUri = "";
      try {
        uni.removeStorageSync(AVATAR_CACHE_KEY);
      } catch (e) {}
    },
  },
});
