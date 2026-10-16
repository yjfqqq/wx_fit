/**
 * @deprecated 2026-10-16 起废弃（保留仅作历史参考，勿再上传部署）。
 *
 * 提醒已重构为「手机系统每日提醒（主）+ 微信智能提醒（辅）」双通道：
 * 微信智能提醒由 FastAPI 容器内 APScheduler 触发（server/app/services/scheduler.py），
 * 生产 /health 显示 remind_mode=in-process，不再依赖本云函数与云开发定时触发器。
 *
 * 处理建议：真机验证新方案通过后，删除本目录，并到云开发控制台
 * 停用/删除 remind-caller 的定时触发器与函数本体。
 */
const https = require("https");

// 每日打卡提醒定时触发器：
// 云函数定时触发器（每天 22:05）调用本函数 → POST 后端 remind-cron 接口（https://api.kglog.cn）
// 注意：X-Cron-Token 必须与服务端环境变量 CRON_TOKEN 一致，否则返回 401
exports.main = async () => {
  return new Promise((resolve, reject) => {
    const req = https.request(
      {
        hostname: "api.kglog.cn",
        path: "/api/v1/subscribe/remind-cron",
        method: "POST",
        headers: {
          "X-Cron-Token": "8ec7655cc9cdc640244f93fddd600d76",
        },
      },
      (res) => {
        let body = "";
        res.on("data", (c) => (body += c));
        res.on("end", () => {
          try {
            resolve(JSON.parse(body));
          } catch (e) {
            resolve(body);
          }
        });
      }
    );
    req.on("error", reject);
    req.end();
  });
};
