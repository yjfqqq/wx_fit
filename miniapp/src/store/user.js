import { defineStore } from "pinia";
import { authApi } from "@/api";
import { clearToken, doLogin, getToken } from "@/api/request";
import { BASE_URL } from "@/config";

const staticRoot = BASE_URL.replace(/\/api\/v1\/?$/, "");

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
        this.profile = await authApi.me();
        this.goal = await authApi.getGoal();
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
     * 那时后端返回空 data_uri，前端静默回退到首字占位图。
     */
    async loadAvatarData() {
      try {
        const r = await authApi.getAvatar();
        this.avatarDataUri = (r && r.data_uri) || "";
      } catch (e) {
        this.avatarDataUri = "";
      }
    },
    resetAvatarLocal() {
      this.avatarDataUri = "";
    },
    logout() {
      clearToken();
      this.token = "";
      this.profile = null;
      this.goal = null;
      this.avatarDataUri = "";
    },
  },
});
