# wx_fit 服务器主动拉取部署（分阶段迁移）

## 迁移原则

- **当前阶段保留旧的 GitHub Actions SSH 部署工作流**。在新方案于腾讯云完成验证前，不停用旧工作流，避免自动部署空档。
- CI 的后端测试和小程序测试/构建全部通过后，才会更新 `deploy-approved` 分支。
- 腾讯云使用只读 Deploy Key 拉取 `deploy-approved`；本机 systemd timer 每两分钟检查。
- 新方案不需要 GitHub Actions Runner SSH 登录生产服务器，也不需要增加公网 webhook/入站端口。
- 部署只同步 `server/`，排除 `.env`、所有 Compose 文件、`uploads/`、`*.db`、Python 缓存和 `.git`。
- 新脚本部署前会备份代码；不会清理已有 `server_backup_*`、MySQL 或上传文件备份。
- **只有新方案至少一次手动部署成功、健康检查通过后，才单独提交 PR 停用旧 SSH 工作流。** 随后再启用定时器，避免两个部署流程并行。

## 启用前

先合并本 PR，确认 main 的 CI 成功且 `deploy-approved` 分支已存在。合并后旧部署工作流仍保留并继续工作；此时不要启用 timer。

### 1. 创建只读 Deploy Key（ubuntu 用户）

```bash
install -d -m 700 /home/ubuntu/.ssh
ssh-keygen -t ed25519 -C "wx_fit-server-pull" -f /home/ubuntu/.ssh/wx_fit_deploy_key -N ""
chmod 600 /home/ubuntu/.ssh/wx_fit_deploy_key
chmod 644 /home/ubuntu/.ssh/wx_fit_deploy_key.pub
```

将 `.pub` 公钥添加到仓库 Settings → Deploy keys，只启用 Allow read access。不要分享私钥。

### 2. 严格校验 GitHub SSH 主机

```bash
curl -fsSL https://api.github.com/meta | python3 -c 'import json,sys; d=json.load(sys.stdin); print("\\n".join("github.com "+k for k in d["ssh_keys"]))' > /home/ubuntu/.ssh/known_hosts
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

先确认 `/opt/apps/backend/deploy-source` 不存在，再执行：

```bash
git clone git@github.com:yjfqqq/wx_fit.git /opt/apps/backend/deploy-source
```

不要在生产目录初始化 Git 或运行 `git reset --hard`。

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

逐项审查所有同步/删除项。若有差异，先人工检查预览清单，确认目标版本和每项文件都合理；不要因为检查命令没有报错就直接部署。若无差异且本机健康检查通过，可运行 `--baseline`（只记录基线，不重启）。

### 6. 手动验证，再启用定时器

先在维护窗口手动运行部署服务：

```bash
sudo systemctl daemon-reload
sudo systemctl start wx-fit-pull-deploy.service
sudo journalctl -u wx-fit-pull-deploy.service -n 100 --no-pager
```

确认部署成功、本机健康检查通过，并检查公网接口与小程序关键功能。**这一步成功后仍先不要启用 timer**；先安排一次单独的变更，停用旧的 GitHub Actions SSH 工作流，确认旧流程不会再运行，再启用新定时器：

```bash
sudo systemctl enable --now wx-fit-pull-deploy.timer
systemctl list-timers wx-fit-pull-deploy.timer
```

失败提交会被记录，避免每两分钟重复重启。修复后先检查，再手动运行 `sudo -u ubuntu /usr/local/sbin/wx-fit-pull-deploy --retry`。本机 health 失败会尝试恢复旧代码；公网 health 只记录告警。

迁移稳定且新部署成功后，确认 `SERVER_HOST`、`SERVER_USER`、`SERVER_SSH_KEY` 未被其他工作流使用再删除；只有旧公钥专用于 Actions 部署时才从 `authorized_keys` 移除。
