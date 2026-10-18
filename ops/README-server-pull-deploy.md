# wx_fit 服务器主动拉取部署

- CI 的后端测试和小程序测试/构建全部通过后，才会更新 deploy-approved 分支。
- 腾讯云使用只读 Deploy Key 拉取 deploy-approved；本机 systemd timer 每两分钟检查。
- 不再由 GitHub Actions Runner SSH 登录生产服务器；不增加公网 webhook/入站端口。
- 部署只同步 server/，排除 .env、所有 Compose 文件、uploads/、*.db、Python 缓存和 .git。
- 部署前创建代码备份，不会清理已有 server_backup_*、MySQL 或上传文件备份。

## 启用前
先合并 PR，确认 main 的 CI 成功且 deploy-approved 分支已存在。不要提前启用 timer。

### 1. 创建只读 Deploy Key（ubuntu 用户）
```bash
install -d -m 700 /home/ubuntu/.ssh
ssh-keygen -t ed25519 -C "wx_fit-server-pull" -f /home/ubuntu/.ssh/wx_fit_deploy_key -N ""
chmod 600 /home/ubuntu/.ssh/wx_fit_deploy_key
chmod 644 /home/ubuntu/.ssh/wx_fit_deploy_key.pub
```
将 .pub 公钥添加到仓库 Settings → Deploy keys，只启用 Allow read access。不要分享私钥。

### 2. 严格校验 GitHub SSH 主机
```bash
curl -fsSL https://api.github.com/meta | python3 -c 'import json,sys; d=json.load(sys.stdin); print("\n".join("github.com "+k for k in d["ssh_keys"]))' > /home/ubuntu/.ssh/known_hosts
chmod 600 /home/ubuntu/.ssh/known_hosts
cat > /home/ubuntu/.ssh/config <<'EOF'
Host github.com
  HostName ssh.github.com
  Port 443
  User git
  IdentityFile /home/ubuntu/.ssh/wx_fit_deploy_key
  IdentitiesOnly yes
  StrictHostKeyChecking yes
  UserKnownHostsFile /home/ubuntu/.ssh/known_hosts
  HostKeyAlias github.com
EOF
chmod 600 /home/ubuntu/.ssh/config
GIT_SSH_COMMAND='ssh -F /home/ubuntu/.ssh/config' git ls-remote git@github.com:yjfqqq/wx_fit.git refs/heads/main refs/heads/deploy-approved
```
两条 ref 都应返回 SHA。

### 3. 克隆独立拉取目录
确认 /opt/apps/backend/deploy-source 不存在后：
```bash
git clone git@github.com:yjfqqq/wx_fit.git /opt/apps/backend/deploy-source
```
不要在生产目录初始化 Git 或运行 git reset --hard。

### 4. 安装脚本
```bash
sudo install -o root -g root -m 0755 /opt/apps/backend/deploy-source/ops/wx-fit-pull-deploy.sh /usr/local/sbin/wx-fit-pull-deploy
sudo install -o root -g root -m 0644 /opt/apps/backend/deploy-source/ops/wx-fit-pull-deploy.service /etc/systemd/system/wx-fit-pull-deploy.service
sudo install -o root -g root -m 0644 /opt/apps/backend/deploy-source/ops/wx-fit-pull-deploy.timer /etc/systemd/system/wx-fit-pull-deploy.timer
```

### 5. 只读预览
```bash
sudo -u ubuntu /usr/local/sbin/wx-fit-pull-deploy --check
```
逐项审查所有同步/删除项。如果无差异且当前服务健康，可运行 --baseline（仅记录基线，不重启）。若有差异，先审查后再手动部署；发现意外删除就停止。

### 6. 手动验证，再启用定时器
```bash
sudo systemctl daemon-reload
sudo systemctl start wx-fit-pull-deploy.service
sudo journalctl -u wx-fit-pull-deploy.service -n 100 --no-pager
```
只有确认成功后：
```bash
sudo systemctl enable --now wx-fit-pull-deploy.timer
systemctl list-timers wx-fit-pull-deploy.timer
```

失败提交会被记录，避免每两分钟重复重启。修复后先检查，再手动运行 --retry。本机 health 失败会尝试恢复旧代码；公网 health 只记录告警。

迁移稳定且至少一次新部署成功后，确认 SERVER_HOST、SERVER_USER、SERVER_SSH_KEY 未被其他工作流使用再删除；只有旧公钥专用于 Actions 部署时才从 authorized_keys 移除。