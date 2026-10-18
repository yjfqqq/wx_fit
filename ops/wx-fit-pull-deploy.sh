#!/usr/bin/env bash
set -Eeuo pipefail
umask 027
APP_ROOT="/opt/apps/backend"
PROD_DIR="$APP_ROOT/server"
SOURCE_DIR="$APP_ROOT/deploy-source"
STATE_DIR="$APP_ROOT/.wx-fit-deploy-state"
BACKUP_ROOT="$APP_ROOT/deploy-backups"
SERVICE="backend"
EXPECTED_ORIGIN="git@github.com:yjfqqq/wx_fit.git"
LOCAL_HEALTH_URL="http://127.0.0.1:8000/health"
PUBLIC_HEALTH_URL="https://api.kglog.cn/health"
SUCCESS_FILE="$STATE_DIR/last-successful-sha"
FAILED_FILE="$STATE_DIR/last-failed-sha"
log() { printf '[%s] %s\n' "$(date '+%F %T')" "$*"; }
die() { log "ERROR: $*"; exit 1; }
MODE="${1:-run}"
case "$MODE" in run|--check|--baseline|--retry) ;; -h|--help) echo "用法：wx-fit-pull-deploy [--check|--baseline|--retry]"; exit 0 ;; *) die "未知参数：$MODE" ;; esac
mkdir -p "$STATE_DIR" "$BACKUP_ROOT"
exec 9>"$APP_ROOT/.wx-fit-deploy.lock"
flock -n 9 || { log "已有任务运行，本次跳过。"; exit 0; }
[[ -d "$PROD_DIR" ]] || die "生产目录不存在"
[[ -f "$PROD_DIR/.env" ]] || die "生产 .env 不存在，拒绝部署"
[[ -f "$PROD_DIR/compose.yaml" ]] || die "生产 compose.yaml 不存在，拒绝部署"
[[ -d "$SOURCE_DIR/.git" ]] || die "拉取目录未初始化"
origin_url="$(git -C "$SOURCE_DIR" remote get-url origin)"
[[ "$origin_url" == "$EXPECTED_ORIGIN" ]] || die "Git origin 不符合预期：$origin_url"
[[ -z "$(git -C "$SOURCE_DIR" status --porcelain)" ]] || die "拉取目录有本地修改，拒绝覆盖"
docker compose -f "$PROD_DIR/compose.yaml" config --services | grep -Fxq "$SERVICE" || die "Compose 中找不到服务 $SERVICE"
log "拉取 CI 批准分支 deploy-approved"
git -C "$SOURCE_DIR" fetch --no-tags origin "refs/heads/main:refs/remotes/origin/main" "refs/heads/deploy-approved:refs/remotes/origin/deploy-approved"
TARGET_SHA="$(git -C "$SOURCE_DIR" rev-parse "refs/remotes/origin/deploy-approved^{commit}")"
if ! git -C "$SOURCE_DIR" merge-base --is-ancestor "$TARGET_SHA" refs/remotes/origin/main; then
  die "deploy-approved 指向的提交不属于 main 历史，拒绝部署"
fi
git -C "$SOURCE_DIR" checkout --detach "$TARGET_SHA" >/dev/null
log "批准提交：$TARGET_SHA"
SUCCESS_SHA=""
FAILED_SHA=""
[ ! -f "$SUCCESS_FILE" ] || SUCCESS_SHA="$(cat "$SUCCESS_FILE")"
[ ! -f "$FAILED_FILE" ] || FAILED_SHA="$(cat "$FAILED_FILE")"
if [ -n "$SUCCESS_SHA" ] && [ "$TARGET_SHA" != "$SUCCESS_SHA" ] && ! git -C "$SOURCE_DIR" merge-base --is-ancestor "$SUCCESS_SHA" "$TARGET_SHA"; then
  die "目标版本不是上次成功版本的后代，拒绝自动降级；请人工审查后处理回滚"
fi
if [ "$MODE" = "--retry" ]; then rm -f "$FAILED_FILE"; FAILED_SHA=""; MODE="run"; fi
if [ "$MODE" != "--check" ] && [ -n "$FAILED_SHA" ] && [ "$TARGET_SHA" = "$FAILED_SHA" ]; then die "该提交上次部署失败，已停止自动重试。修复原因后手动运行 --retry。"; fi
EXCLUDES=(--exclude='.env' --exclude='compose.yaml' --exclude='compose.yml' --exclude='docker-compose.yaml' --exclude='docker-compose.yml' --exclude='uploads/' --exclude='*.db' --exclude='__pycache__/' --exclude='*.pyc' --exclude='.git/')
CHANGES="$(rsync -rcn --delete --itemize-changes --out-format='%i %n' "${EXCLUDES[@]}" "$SOURCE_DIR/server/" "$PROD_DIR/")"
if [ "$MODE" = "--check" ]; then
  log "成功提交：${SUCCESS_SHA:-未建立}；失败提交：${FAILED_SHA:-无}"
  if [ -n "$CHANGES" ]; then log "只读同步预览："; printf '%s\n' "$CHANGES"; else log "生产代码与批准提交一致，无需重建。"; fi
  if curl -fsS --max-time 10 "$LOCAL_HEALTH_URL" >/dev/null 2>&1; then log "本机健康检查通过"; else log "警告：本机健康检查未通过"; fi
  exit 0
fi
if [ "$MODE" = "--baseline" ]; then
  [ -z "$CHANGES" ] || die "存在代码差异，拒绝建立基线；请先审查 --check 输出"
  curl -fsS --max-time 10 "$LOCAL_HEALTH_URL" >/dev/null 2>&1 || die "当前后端不健康，拒绝建立基线"
  printf '%s\n' "$TARGET_SHA" > "$SUCCESS_FILE.tmp"; mv "$SUCCESS_FILE.tmp" "$SUCCESS_FILE"; rm -f "$FAILED_FILE"
  log "已建立初始基线，没有重建或重启服务。"; exit 0
fi
if [ -z "$CHANGES" ]; then
  curl -fsS --max-time 10 "$LOCAL_HEALTH_URL" >/dev/null 2>&1 || die "代码无差异但本机健康检查失败"
  printf '%s\n' "$TARGET_SHA" > "$SUCCESS_FILE.tmp"; mv "$SUCCESS_FILE.tmp" "$SUCCESS_FILE"; rm -f "$FAILED_FILE"
  log "代码无差异且服务健康，不重建、不重启。"; exit 0
fi
log "待同步变更："; printf '%s\n' "$CHANGES"
STAMP="$(date '+%Y%m%d%H%M%S')"; BACKUP_DIR="$BACKUP_ROOT/$STAMP"; mkdir -p "$BACKUP_DIR"
log "备份生产代码到 $BACKUP_DIR（排除配置、上传和数据库）"
rsync -a --checksum "${EXCLUDES[@]}" "$PROD_DIR/" "$BACKUP_DIR/" || die "备份失败，生产目录尚未同步"
printf 'target_sha=%s\ncreated_at=%s\n' "$TARGET_SHA" "$(date -Is)" > "$BACKUP_DIR/DEPLOYMENT_META.txt"
RECREATE_ATTEMPTED=0
wait_for_health() {
  local i
  for i in $(seq 1 12); do
    curl -fsS --max-time 10 "$LOCAL_HEALTH_URL" >/dev/null 2>&1 && return 0
    log "本机健康检查第 $i/12 次未通过，5 秒后重试"; sleep 5
  done
  return 1
}
rollback_and_fail() {
  log "部署失败：$1；恢复部署前代码"
  if rsync -a --checksum --delete "${EXCLUDES[@]}" "$BACKUP_DIR/" "$PROD_DIR/"; then log "代码文件已恢复"; else log "严重警告：恢复代码失败，请立即人工检查"; fi
  if [ "$RECREATE_ATTEMPTED" -eq 1 ]; then
    if (cd "$PROD_DIR" && docker compose build "$SERVICE" && docker compose up -d --force-recreate "$SERVICE") && wait_for_health; then log "旧代码回滚后健康检查通过"; else log "严重警告：回滚后的服务未通过健康检查"; fi
  fi
  printf '%s\n' "$TARGET_SHA" > "$FAILED_FILE.tmp"; mv "$FAILED_FILE.tmp" "$FAILED_FILE"; exit 1
}
log "同步生产代码"
if ! rsync -a --checksum --delete "${EXCLUDES[@]}" "$SOURCE_DIR/server/" "$PROD_DIR/"; then rollback_and_fail "rsync 同步失败"; fi
if ! (cd "$PROD_DIR" && docker compose build "$SERVICE"); then rollback_and_fail "Docker 镜像构建失败"; fi
RECREATE_ATTEMPTED=1
if ! (cd "$PROD_DIR" && docker compose up -d --force-recreate "$SERVICE"); then rollback_and_fail "Docker Compose 启动失败"; fi
if ! wait_for_health; then rollback_and_fail "60 秒内本机健康检查未通过"; fi
if curl -fsS --max-time 10 "$PUBLIC_HEALTH_URL" >/dev/null 2>&1; then log "公网健康检查通过"; else log "警告：公网检查失败但本机服务健康；请检查反向代理或 DNS"; fi
printf '%s\n' "$TARGET_SHA" > "$SUCCESS_FILE.tmp"; mv "$SUCCESS_FILE.tmp" "$SUCCESS_FILE"; rm -f "$FAILED_FILE"
log "部署成功：$TARGET_SHA"
