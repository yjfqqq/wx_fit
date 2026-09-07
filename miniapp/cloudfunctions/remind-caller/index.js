const https = require("https");

// 每日打卡提醒定时触发器：
// 云函数定时触发器（每天 22:05）调用本函数 → POST 云托管 remind-cron 接口
// 注意：X-Cron-Token 必须与云托管服务环境变量 CRON_TOKEN 一致，否则返回 401
exports.main = async () => {
  return new Promise((resolve, reject) => {
    const req = https.request(
      {
        hostname: "fit-api-308124-5-1307205988.sh.run.tcloudbase.com",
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
