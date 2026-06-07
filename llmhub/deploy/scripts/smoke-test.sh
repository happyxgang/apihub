#!/usr/bin/env bash
# Full-flow integration check against the deployed consolidated GA hub:
#   auth (virtual key + 401) · dynamic key issuance · metered billing ·
#   multi-tenant isolation (2 accounts → 2 wallets) · per-key RPM rate limit (429).
set -uo pipefail   # not -e: we tally failures and print a summary

NS="${NS:-llmhub}"
MODEL="${MODEL:-gpt-5.4}"
MASTER="${LITELLM_MASTER_KEY:-sk-hub-master-dev}"            # = ADMIN_KEY (control-plane)
KEY_A="${DEMO_KEY_A:-sk-hub-v1-demo-aaaaaaaaaaaaaaaaaaaa}"   # acct_demo,    rpm 60
KEY_B="${DEMO_KEY_B:-sk-hub-v1-demo-bbbbbbbbbbbbbbbbbbbb}"   # acct_team_b,  rpm 3

cleanup() { kill ${PF_GW:-} ${PF_BIL:-} ${PF_CP:-} 2>/dev/null || true; }
trap cleanup EXIT
kubectl -n "$NS" port-forward svc/gateway       14000:4000 >/dev/null 2>&1 & PF_GW=$!
kubectl -n "$NS" port-forward svc/billing-svc   18081:8000 >/dev/null 2>&1 & PF_BIL=$!
kubectl -n "$NS" port-forward svc/control-plane 18082:8000 >/dev/null 2>&1 & PF_CP=$!
sleep 5
GW=http://localhost:14000; BIL=http://localhost:18081; CP=http://localhost:18082

FAILS=0
ok()   { echo "    ✅ $1"; }
fail() { echo "    ❌ $1"; FAILS=$((FAILS+1)); }

chat() { # $1=key  -> prints http code; body to /tmp/chat_body
  curl -s -m 90 -o /tmp/chat_body -w '%{http_code}' "$GW/v1/chat/completions" \
    -H "Authorization: Bearer $1" -H "Content-Type: application/json" \
    -d "{\"model\":\"$MODEL\",\"messages\":[{\"role\":\"user\",\"content\":\"hi\"}],\"max_tokens\":16}"
}
wallet() { curl -s "$BIL/v1/wallets/$1" | jq -r '.balance_usd // "NA"'; }
events() { curl -s "$BIL/v1/usage?account_id=$1" | jq -r '.events // 0'; }

echo "==> [1] invalid key → 401"
code=$(chat "sk-bogus-nonexistent"); [ "$code" = "401" ] && ok "401 on invalid key" || fail "expected 401, got $code"

echo "==> [2] dynamic key issuance via control-plane"
ISSUED=$(curl -s "$CP/v1/keys" -X POST -H "Content-Type: application/json" \
  -H "X-Admin-Key: $MASTER" \
  -d '{"account_id":"acct_demo","alias":"smoke-issued","rpm_limit":60}')
NEWKEY=$(echo "$ISSUED" | jq -r '.api_key // empty')
[ -n "$NEWKEY" ] && ok "issued key ${NEWKEY:0:14}…" || fail "no key issued: $ISSUED"
if [ -n "$NEWKEY" ]; then
  code=$(chat "$NEWKEY"); [ "$code" = "200" ] && ok "issued key works (200)" || fail "issued key got $code"
fi

echo "==> [3] virtual key A → metered billing on acct_demo"
A0=$(wallet acct_demo); code=$(chat "$KEY_A")
[ "$code" = "200" ] && ok "KEY_A call 200" || fail "KEY_A got $code ($(head -c200 /tmp/chat_body))"
echo "       usage: $(jq -c '.usage//{}' /tmp/chat_body 2>/dev/null)"
for i in $(seq 1 12); do [ "$(events acct_demo)" -gt 0 ] && break; sleep 2; done
[ "$(events acct_demo)" -gt 0 ] && ok "acct_demo usage events recorded" || fail "no acct_demo events"
A1=$(wallet acct_demo)
python3 -c "import sys;a,b=float('$A0'),float('$A1');sys.exit(0 if b<a else 1)" \
  && ok "acct_demo wallet debited ($A0 → $A1)" || fail "acct_demo wallet not debited ($A0 → $A1)"

echo "==> [4] virtual key B → isolated billing on acct_team_b (multi-tenant)"
B0=$(wallet acct_team_b); code=$(chat "$KEY_B")
[ "$code" = "200" ] && ok "KEY_B call 200" || fail "KEY_B got $code"
for i in $(seq 1 12); do [ "$(events acct_team_b)" -gt 0 ] && break; sleep 2; done
B1=$(wallet acct_team_b)
[ "$(events acct_team_b)" -gt 0 ] && ok "acct_team_b usage events recorded" || fail "no acct_team_b events"
python3 -c "import sys;a,b=float('$B0'),float('$B1');sys.exit(0 if b<a else 1)" \
  && ok "acct_team_b wallet debited ($B0 → $B1)" || fail "acct_team_b wallet not debited"
# isolation: acct_team_b activity must not touch acct_demo's wallet
A2=$(wallet acct_demo)
[ "$A1" = "$A2" ] && ok "tenant isolation: acct_demo wallet untouched by acct_team_b" \
  || fail "isolation breach: acct_demo $A1 → $A2"

echo "==> [5] per-key RPM rate limit (KEY_B rpm=3) → 429s"
c429=0; c200=0
for i in $(seq 1 6); do
  code=$(curl -s -m 30 -o /dev/null -w '%{http_code}' "$GW/v1/chat/completions" \
    -H "Authorization: Bearer $KEY_B" -H "Content-Type: application/json" \
    -d "{\"model\":\"$MODEL\",\"messages\":[{\"role\":\"user\",\"content\":\"hi\"}],\"max_tokens\":8}")
  [ "$code" = "429" ] && c429=$((c429+1)); [ "$code" = "200" ] && c200=$((c200+1))
done
echo "       burst of 6: 200×$c200, 429×$c429"
[ "$c429" -ge 1 ] && ok "rate limit enforced (≥1 of 6 → 429)" || fail "no 429 under burst"

echo ""
if [ "$FAILS" -eq 0 ]; then
  echo "✅ FULL-FLOW SMOKE PASSED: auth · key issuance · metered billing · multi-tenant isolation · rate limit."
else
  echo "❌ SMOKE FAILED: $FAILS check(s) failed."; exit 1
fi