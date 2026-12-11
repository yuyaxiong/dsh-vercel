#!/usr/bin/env bash
# 把 dsh-vercel 推到 GitHub，等 Pages 发出索引。
# 用法：./scripts/push-and-wait.sh
set -euo pipefail
cd "$(dirname "$0")/.."

REPO_URL="git@github.com:yuyaxiong/dsh-vercel.git"
INDEX_URL="https://yuyaxiong.github.io/dsh-vercel/index.json"

echo "== 推送 main =="
git remote remove origin 2>/dev/null || true
git remote add origin "$REPO_URL"
git push -u origin main

SHA=$(git rev-parse HEAD)
echo "== 已推送 commit $SHA =="

echo "== 等待 Pages 索引 =="
for i in $(seq 1 60); do
  code=$(curl -s -o /tmp/index-live.json -w '%{http_code}' --max-time 30 "$INDEX_URL" || echo 000)
  if [ "$code" = "200" ]; then
    echo "索引已上线：$INDEX_URL"
    python3 - <<'PY'
import json
d = json.load(open('/tmp/index-live.json'))
p = d['plugins'][0]
print('  插件:', p['name'], p['title']['zh'])
print('  版本:', p['versions'][0]['version'], '→ commit', p['versions'][0]['source']['commit'][:12])
PY
    exit 0
  fi
  echo "  [$i] HTTP $code，60 秒后再试"
  sleep 60
done
echo "索引未上线，稍后手动检查：$INDEX_URL" >&2
exit 1
