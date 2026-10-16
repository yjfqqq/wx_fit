import { http } from "./request";

export const authApi = {
  me: () => http.get("/auth/me"),
  updateProfile: (data) => http.put("/auth/profile", data),
  // 头像以 base64 JSON 提交：服务端限 96KiB，前端先压缩再传。
  // 走 request 通道，不必额外配置 uploadFile 合法域名。
  uploadAvatar: (base64) => http.post("/auth/avatar-base64", { data: base64 }),
  getAvatar: () => http.get("/auth/avatar-data"),
  getGoal: () => http.get("/auth/goal"),
  setGoal: (data) => http.put("/auth/goal", data),
};

export const recordApi = {
  clearAll: () => http.del("/records/all"),
  addWeight: (data) => http.post("/records/weight", data),
  listWeight: (params) => http.get("/records/weight", params),
  delWeight: (id) => http.del(`/records/weight/${id}`),

  saveWater: (record_date, amount_ml) => http.put("/records/water", { record_date, amount_ml }),
  listWater: (params) => http.get("/records/water", params),

  addMeal: (data) => http.post("/records/meal", data),
  // 选择食物页多选后一次性入当前餐次：一次提交、一次重算，避免逐条 toast
  addMealBatch: (data) => http.post("/records/meal/batch", data),
  addPhotoMeal: (data) => http.post("/records/meal/photo", data),
  listMeal: (date) => http.get("/records/meal", { date }),
  delMeal: (id) => http.del(`/records/meal/${id}`),
  // 上一餐：lastMeal 查摘要（按钮文案），copyLastMeal 一键复制到指定日期
  lastMeal: (meal_type, before) => http.get("/records/meal/last", { meal_type, before }),
  copyLastMeal: (meal_type, to_date) => http.post("/records/meal/copy-last", { meal_type, to_date }),

  addExercise: (data) => http.post("/records/exercise", data),
  listExercise: (date) => http.get("/records/exercise", { date }),
  delExercise: (id) => http.del(`/records/exercise/${id}`),

  // 微信运动步数：sync 传 code + 加密数据，由后端解密入库
  syncSteps: (data) => http.post("/records/steps/sync", data),
  listSteps: (days) => http.get("/records/steps", { days }),
};

export const foodApi = {
  photoConfig: () => http.get("/foods/photo/config"),
  recognizePhoto: (image_base64) => http.post("/foods/photo/recognize", { image_base64 }),
  // 快速记录：按一段口述（如「午饭 一碗麻辣烫」）估算热量与份量
  estimateText: (text) => http.post("/foods/text/estimate", { text }),
  search: (params) => http.get("/foods", params),
  categories: () => http.get("/foods/categories"),
  listCustom: () => http.get("/foods/custom"),
  addCustom: (data) => http.post("/foods/custom", data),
  delCustom: (id) => http.del(`/foods/custom/${id}`),
  exercises: (params) => http.get("/exercises", params),

  // 常吃 / 收藏
  quick: (params) => http.get("/foods/quick", params),
  favorites: () => http.get("/foods/favorites"),
  // 常吃详情：收藏行 + 食物当前数据 + 常用份量（选择食物页常吃 Tab 用）
  favoriteDetails: () => http.get("/foods/favorites/detail"),
  addFavorite: (data) => http.post("/foods/favorites", data),
  delFavorite: (id) => http.del(`/foods/favorites/${id}`),
};

export const statsApi = {
  summary: (date) => http.get("/summary", { date }),
  // 减肥日历：year + month + 是否已授权微信步数（未授权时后端重新分配权重）
  calendar: (year, month, stepsAuthorized) =>
    http.get("/summary/calendar", {
      year,
      month,
      steps_authorized: stepsAuthorized == null ? "" : stepsAuthorized ? "true" : "false",
    }),
  // 减肥日历：某一天详情（底部弹层）
  day: (date, stepsAuthorized) =>
    http.get("/summary/day", {
      date,
      steps_authorized: stepsAuthorized == null ? "" : stepsAuthorized ? "true" : "false",
    }),
  weight: (days) => http.get("/stats/weight", { days }),
  // 体型四维趋势：体重 / BMI / 体脂率 / 腰围
  body: (days) => http.get("/stats/body", { days }),
  calories: (days) => http.get("/stats/calories", { days }),
  overview: () => http.get("/stats/overview"),
  plan: () => http.get("/stats/plan"),
  analysis: (days) => http.get("/stats/analysis", { days }),
  aiAnalysis: (days) => http.get("/stats/ai-analysis", { days }),
};

export const aiApi = {
  // AI 助手：未配 KEY 时 enabled=false，页面引导改用手动记录
  chatConfig: () => http.get("/ai/chat/config"),
  chat: (data) => http.post("/ai/chat", data),
};

export const weeklyApi = {
  // offset=0 为当前自然周（周一到周日），1 为再往前一周
  report: (offset) => http.get("/weekly/report", { offset }),
};

export const subscribeApi = {
  config: () => http.get("/subscribe/config"),
  status: () => http.get("/subscribe/status"),
  grant: () => http.post("/subscribe/grant", {}),
  // 微信智能提醒开关（一次性订阅授权收集仍需 grant）
  toggle: (enabled) => http.post("/subscribe/toggle", { enabled }),
  // 同步手机系统每日提醒状态到后端（后端只存用户设置状态，无法远程操作手机日历）
  systemReminder: (data) => http.post("/subscribe/system-reminder", data),
};
