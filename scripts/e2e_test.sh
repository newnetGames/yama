#!/usr/bin/env bash
# 阎王生死簿管理系统 — 端到端验证脚本
#
# 流程：
#   1) 启动 docker-compose（除非 E2E_SKIP_UP=1，表示外部已起好）
#   2) 等待服务就绪（nginx /health）
#   3) 注册人生用户 -> 查看寿命
#   4) 管理员(阎王)登录 -> 调整寿命为 0（生成勾魂任务）
#   5) 小鬼登录 -> 领取任务 -> 完成任务
#   6) 验证：功德增加 + 日志记录 + 用户死亡
#   7) 输出测试报告
#
# 用法：
#   ./scripts/e2e_test.sh              # 启动完整栈并验证
#   E2E_SKIP_UP=1 ./scripts/e2e_test.sh  # 仅验证（外部已起好服务）
#   ./scripts/e2e_test.sh --cleanup     # 关闭并清理容器
#
# 依赖：docker compose、curl、python3（用于 JSON 解析，避免 jq 依赖）

set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

BASE_URL="${BASE_URL:-http://localhost:8080}"

# ---------- JSON 解析辅助（python3）----------
extract() {
  # $1 = 点分路径（如 data.id），从 stdin 读取 JSON
  python3 - "$1" <<'PY'
import sys, json
data = json.load(sys.stdin)
cur = data
for p in sys.argv[1].split('.'):
    cur = cur[int(p)] if isinstance(cur, list) else cur[p]
print(cur)
PY
}

find_task() {
  # $1 = user_id，从 stdin 读取任务列表 JSON，输出匹配(待领取且属于该用户)的任务ID
  python3 - "$1" <<'PY'
import sys, json
data = json.loads(sys.stdin.read())
uid = int(sys.argv[1])
for it in data.get('data', {}).get('items', []):
    if it.get('user_id') == uid and it.get('status') == 'pending':
        print(it['id'])
        break
PY
}

# ---------- 断言辅助 ----------
pass_count=0
fail_count=0
check() {
  local desc="$1" ok="$2" detail="$3"
  if [ "$ok" = "0" ]; then
    echo "  [PASS] $desc"
    pass_count=$((pass_count + 1))
  else
    echo "  [FAIL] $desc :: $detail"
    fail_count=$((fail_count + 1))
  fi
}

# ---------- HTTP 辅助 ----------
api() {
  local method="$1" path="$2" body="$3" token="$4"
  local -a args=(-s -X "$method" "$BASE_URL$path")
  [ -n "$body" ]  && args+=(-H 'Content-Type: application/json' -d "$body")
  [ -n "$token" ] && args+=(-H "Authorization: Bearer $token")
  curl "${args[@]}"
}

wait_ready() {
  echo "等待服务就绪 ($BASE_URL/health) ..."
  for i in $(seq 1 60); do
    if curl -sf "$BASE_URL/health" >/dev/null 2>&1; then
      echo "服务已就绪"
      return 0
    fi
    sleep 3
  done
  echo "服务在超时时间内未就绪"
  return 1
}

# ---------- 清理 ----------
if [ "${1:-}" = "--cleanup" ]; then
  echo "关闭并清理 yama-prod 容器 ..."
  docker compose down
  exit 0
fi

# ---------- 启动栈 ----------
if [ -z "${E2E_SKIP_UP:-}" ]; then
  echo "启动 docker-compose（构建镜像并拉起服务）..."
  docker compose up -d --build
fi

if ! wait_ready; then
  echo "ABORT: 服务未就绪"
  exit 1
fi

# ---------- 1. 注册人生用户 ----------
echo ""
echo "== 1. 注册人生用户 =="
USERNAME="e2e_$(date +%s)"
PASSWORD="secret123"
REG=$(api POST /api/v1/life/register "{\"username\":\"$USERNAME\",\"password\":\"$PASSWORD\"}")
REG_CODE=$(echo "$REG" | extract code)
USER_ID=$(echo "$REG" | extract data.id)
LIFESPAN=$(echo "$REG" | extract data.lifespan)
IDENTITY=$(echo "$REG" | extract data.identity_name)
check "注册成功 (code=0, 获得用户ID与寿命)" "$([ "$REG_CODE" = "0" ] && [ -n "$USER_ID" ] && echo 0 || echo 1)" "resp=$REG"

# ---------- 2. 登录并查看寿命 ----------
echo ""
echo "== 2. 登录并查看寿命 =="
LLOGIN=$(api POST /api/v1/life/login "{\"username\":\"$USERNAME\",\"password\":\"$PASSWORD\"}")
LIFE_TOKEN=$(echo "$LLOGIN" | extract data.access_token)
LSP=$(api GET /api/v1/life/lifespan "" "$LIFE_TOKEN")
LSP_VAL=$(echo "$LSP" | extract data.lifespan)
check "登录成功且查到寿命=$LIFESPAN (身份=$IDENTITY)" "$([ "$LSP_VAL" = "$LIFESPAN" ] && echo 0 || echo 1)" "lifespan=$LSP_VAL expected=$LIFESPAN"

# ---------- 3. 阎王登录并调整寿命为 0 ----------
echo ""
echo "== 3. 阎王登录并调整寿命为 0 =="
ALOGIN=$(api POST /api/v1/admin/login '{"username":"yama","password":"admin123"}')
ADMIN_TOKEN=$(echo "$ALOGIN" | extract data.access_token)
ADJ=$(api PUT "/api/v1/admin/users/$USER_ID/lifespan" "{\"delta\":-$LIFESPAN,\"reason\":\"e2e-test\"}" "$ADMIN_TOKEN")
ADJ_AFTER=$(echo "$ADJ" | extract data.lifespan_after)
check "阎王将寿命调整为 0 (lifespan_after=0)" "$([ "$ADJ_AFTER" = "0" ] && echo 0 || echo 1)" "after=$ADJ_AFTER"

# ---------- 4. 小鬼登录、领取并完成任务 ----------
echo ""
echo "== 4. 小鬼登录、领取并完成任务 =="
GLOGIN=$(api POST /api/v1/ghost/login '{"username":"小鬼甲","password":"ghost123"}')
GHOST_TOKEN=$(echo "$GLOGIN" | extract data.access_token)
GMERIT_BEFORE=$(api GET /api/v1/ghost/merit "" "$GHOST_TOKEN" | extract data.total_merit)

TASKS=$(api GET /api/v1/ghost/tasks "" "$GHOST_TOKEN")
TASK_ID=$(echo "$TASKS" | find_task "$USER_ID")
check "找到该用户的待领取勾魂任务" "$([ -n "$TASK_ID" ] && echo 0 || echo 1)" "task_id=$TASK_ID"

CLAIM=$(api POST "/api/v1/ghost/tasks/$TASK_ID/claim" "" "$GHOST_TOKEN")
CLAIM_ST=$(echo "$CLAIM" | extract data.status)
check "领取任务成功 (status=claimed)" "$([ "$CLAIM_ST" = "claimed" ] && echo 0 || echo 1)" "status=$CLAIM_ST"

COMP=$(api POST "/api/v1/ghost/tasks/$TASK_ID/complete" "" "$GHOST_TOKEN")
COMP_ST=$(echo "$COMP" | extract data.status)
check "完成任务成功 (status=completed)" "$([ "$COMP_ST" = "completed" ] && echo 0 || echo 1)" "status=$COMP_ST"

# ---------- 5. 验证功德增加 + 日志 + 用户死亡 ----------
echo ""
echo "== 5. 验证功德增加 + 日志记录 + 用户死亡 =="
GMERIT_AFTER=$(api GET /api/v1/ghost/merit "" "$GHOST_TOKEN" | extract data.total_merit)
check "小鬼功德增加 (before=$GMERIT_BEFORE after=$GMERIT_AFTER)" "$([ "$GMERIT_AFTER" -gt "$GMERIT_BEFORE" ] 2>/dev/null && echo 0 || echo 1)" "before=$GMERIT_BEFORE after=$GMERIT_AFTER"

GLOGS=$(api GET /api/v1/ghost/merit-logs "" "$GHOST_TOKEN")
GLOG_TOTAL=$(echo "$GLOGS" | extract data.total)
check "功德变更日志已写入 (total>0)" "$([ "$GLOG_TOTAL" -gt 0 ] 2>/dev/null && echo 0 || echo 1)" "total=$GLOG_TOTAL"

PROFILE=$(api GET /api/v1/life/profile "" "$LIFE_TOKEN")
USTATUS=$(echo "$PROFILE" | extract data.status)
check "用户状态变为已死亡 (status=3)" "$([ "$USTATUS" = "3" ] && echo 0 || echo 1)" "status=$USTATUS"

# ---------- 报告 ----------
echo ""
echo "========== E2E 测试报告 =========="
echo "通过: $pass_count   失败: $fail_count"
if [ "$fail_count" -eq 0 ]; then
  echo "结果: ALL PASSED"
  exit 0
else
  echo "结果: FAILED"
  exit 1
fi
