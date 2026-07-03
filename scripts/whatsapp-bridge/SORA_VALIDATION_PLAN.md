# SORA_VALIDATION_PLAN — WhatsApp Bridge npm Audit Fix

**Date:** 2026-06-20
**Agent:** Sora (QA/release validator)
**Type:** Pre-patch baseline → Post-patch validation

---

## CURRENT STATE (Baseline captured)

| Item | Value |
|------|-------|
| Gateway PID | 28703 (`python -m hermes_cli.main gateway run --replace`) |
| Bridge PID | 28713 (`node bridge.js --port 3000 --session ... --mode bot`) |
| Bridge path | `/home/hermes/.hermes/hermes-agent/scripts/whatsapp-bridge/` |
| Node version | v22.22.3 |
| Python version | 3.11.15 |
| Syntax check | ✅ Pass (node -c bridge.js returns no errors) |
| Custom marker | ✅ `HERMES_WA_RECORD_TEE_HOOK` at lines 287–343 |
| Pre-patch vulns | 5 total: 2 moderate, 2 high, 1 critical |
| Vulnerabilities | `baileys` (critical — NO FIX), `protobufjs` (high — fixable), `qs` (moderate — fixable), `ws` (high — fixable) |
| Backup exists? | ❌ No — must be created before patching |
| package-lock valid | To be verified |
| bridge.js total | 808 lines, 30636 bytes |
| package.json | Dependencies: baileys (git SHA pin), express ^4.21.0, qrcode-terminal ^0.12.0, pino ^9.0.0. Overrides: protobufjs ^7.5.5 |

### Vulnerabilities that `npm audit fix` will affect

| Package | Severity | Fix available? | After fix expected |
|---------|----------|----------------|-------------------|
| protobufjs | high | ✅ | Updated to ≥7.6.3 |
| qs (via express/body-parser) | moderate | ✅ | Updated |
| ws | high | ✅ | Updated to ≥8.20.2 |
| baileys | critical | ❌ No fix — unaffected by fix | Stays as git SHA pin |

---

## TEST_MATRIX

| ID | Test | Expected | How to Verify |
|----|------|----------|---------------|
| **V1** | Gateway process running | PID 28703 active, process name: `python -m hermes_cli.main gateway run` | `ps aux \| grep 'gateway run' \| grep -v grep` — expect 1 line |
| **V2** | Bridge process running | PID 28713 active, process name: `node bridge.js --port 3000` | `ps aux \| grep 'bridge.js' \| grep -v grep` — expect 1 line |
| **V3** | Bridge syntax | No syntax errors | `node -c bridge.js` — expect exit code 0, no stderr |
| **V4** | Custom marker intact | `HERMES_WA_RECORD_TEE_HOOK` present at lines 287 and 343 | `grep -n HERMES_WA_RECORD_TEE_HOOK bridge.js` — expect 2 matches |
| **V5** | npm audit count reduced | Pre-patch count 5 → post-patch ≤ 4 (baileys critical is unfixable, other 4 should resolve) | `cd /home/hermes/.hermes/hermes-agent/scripts/whatsapp-bridge && npm audit` — count critical vulns only for baileys, verify protobufjs/qs/ws are fixed |
| **V6** | package-lock.json valid | Valid JSON, parseable | `python3 -m json.tool package-lock.json` — exit code 0, no parse errors |
| **V7** | Rollback works | `git checkout -- package-lock.json && npm install` or manual restore from backup restores original state | Diff package-lock.json vs backup — expect identical (0 diff) |
| **V8** | Bridge responds on port 3000 | HTTP 200 or connection accepted on localhost:3000 | `curl -s -o /dev/null -w "%{http_code}" http://localhost:3000/` — expect 200, 404, or connection accepted (bridge may not serve HTTP on root — adjust to known endpoint if available) |

### V8 — Send/receive message test

| ID | Test | Expected | How to Verify |
|----|------|----------|---------------|
| **V8a** | Bridge health endpoint | Bridge responds on port 3000 | `curl -s http://localhost:3000/` — no connection refused |
| **V8b** | Gateway can reach bridge | Gateway log shows no bridge connection errors | `journalctl -u hermes-gateway --no-pager -n 20` or check gateway stdout — no "bridge connection failed" errors |
| **V8c** | Hermes spool directory accessible | Spool dir exists and writable | Check `$HERMES_WHATSAPP_SPOOL_DIR` or default `/mnt/hermes-shared/whatsapp-spool` exists |

> **Note:** Full message roundtrip test (send WA → receive) is excluded from the mandatory pass/fail threshold because it requires an active WhatsApp session with a valid QR code. V8a–V8c serve as a connectivity smoke test.

---

## PASS_THRESHOLD

**6 out of 7 mandatory tests must pass (V1–V7).**

| Tests | Mandatory? | Notes |
|-------|-----------|-------|
| V1–V4 | ✅ Yes | Core process + integrity |
| V5 | ✅ Yes | This is the whole point of the patch |
| V6 | ✅ Yes | Lock file consistency |
| V7 | ✅ Yes | Rollback must be verified |
| V8a–V8c | ❌ Informational | Functional smoke test; bridge port accessibility is expected but full e2e requires WhatsApp session state |

---

## ROLLBACK_TRIGGERS

| Trigger Condition | Which tests fail | Action |
|-------------------|------------------|--------|
| **Bridge crash after patch** | V2, V3, V8a | Immediate rollback — restore package-lock.json + node_modules from backup, restart bridge |
| **Syntax error introduced** | V3 | Hard stop — rollback. npm audit fix must never modify bridge.js itself, but verify anyway. |
| **Custom marker removed** | V4 | Hard stop — rollback. This breaks the Hermes recording spool. |
| **package-lock corrupted** | V6 | Immediate rollback — restore from backup |
| **npm audit count NOT reduced** | V5 | Warning — rollback advisory. Evaluate if acceptable (if only unfixable baileys vuln remains, it's expected). |
| **Gateway/bridge both dead** | V1 + V2 | Full service restart required after rollback |

**Rollback procedure:**
1. `cp package-lock.json.bak package-lock.json`
2. `cp -r node_modules.bak node_modules` (if node_modules was backed up)
3. `kill <bridge_pid>` then restart bridge
4. Verify V1 + V2 pass after rollback
5. Confirm `npm audit` returns to pre-patch state (5 vulns)

---

## PREREQUISITES (must be true before patching)

| # | Prerequisite | Verification command | Status |
|---|--------------|---------------------|--------|
| P1 | Gateway running | `ps aux \| grep 'gateway run'` | ✅ Verified (PID 28703) |
| P2 | Bridge running | `ps aux \| grep 'bridge.js'` | ✅ Verified (PID 28713) |
| P3 | Bridge syntax valid | `node -c bridge.js` | ✅ Verified |
| P4 | Custom marker present | `grep -c HERMES_WA_RECORD_TEE_HOOK bridge.js` | ✅ Verified (2 matches) |
| P5 | package-lock.json valid | `python3 -m json.tool package-lock.json` | ⚠️ To verify |
| P6 | **Backup exists** | `ls package-lock.json.bak` | ❌ **MUST CREATE** — no backup found |
| P7 | node_modules backed up | `ls -d node_modules.bak` | ⚠️ Recommended but optional (recreatable via `npm install`) |
| P8 | Git repo (if available) | `git status` | ⚠️ Check if bridge dir is a git repo |
| P9 | npm cache clean | Optional — speeds up fix | `npm cache clean --force` (optional) |

---

## VALIDATION_NOTES

### Edge cases and caveats

1. **Baileys critical vuln has no fix.** The `npm audit fix` will NOT resolve the `baileys` advisory (GHSA-qvv5-jq5g-4cgg). Post-patch, expect 1 remaining critical vulnerability from baileys. This is expected and acceptable — the baileys package is pinned to a specific git commit SHA.

2. **Override for protobufjs already in package.json.** The `overrides` field pins protobufjs to `^7.5.5`. If `npm audit fix` bumps this, verify the override block in package.json is preserved or updated correctly.

3. **Bridge restart is NOT required for package-only changes.** `npm audit fix` only modifies `node_modules/` and `package-lock.json`. The bridge process loads modules at startup and won't pick up changes until restarted. However, the bridge is currently running with pre-patch modules. After patch:
   - Existing bridge process (PID 28713) still uses old modules in memory
   - New bridge process would use new modules
   - For full validation of fix effectiveness, the bridge must be restarted AFTER the fix
   - But for validation plan purposes, V1–V7 can be verified without restart

4. **Rollback must preserve node_modules too.** If `npm audit fix` changes `node_modules/`, a simple `npm install` from the backed-up `package-lock.json` may not restore exact byte-level parity. Best practice: backup both `package-lock.json` AND `node_modules/` before patching.

5. **Bridge port 3000 health check.** The bridge runs `--mode bot` and may not serve an HTTP response on `GET /`. Check bridge.js for any health endpoint or fall back to TCP port check: `nc -z localhost 3000`.

6. **Process PIDs may change** if the gateway or bridge is restarted between pre-patch capture and post-patch validation. Verify by process name match, not PID comparison alone.

7. **The spool directory** (`/mnt/hermes-shared/whatsapp-spool` or `$HERMES_WHATSAPP_SPOOL_DIR`) must be writable post-patch. If a dependency update changes filesystem behavior, verify spool files can still be created.

---

## EXECUTION SEQUENCE (recommended)

```
Step 1:  [PRE-FLIGHT]  Verify all PREREQUISITES (P1–P9)
Step 2:  [BACKUP]      cp package-lock.json package-lock.json.bak
                        cp -r node_modules node_modules.bak
                        cp package.json package.json.bak
Step 3:  [BASELINE]     Record pre-patch npm audit output to file
Step 4:  [PATCH]        npm audit fix
Step 5:  [VALIDATE]     Run V1–V6 (mandatory tests)
Step 6:  [SMOKE]        Run V8a–V8c (informational connectivity test)
Step 7:  [DECIDE]       If PASS_THRESHOLD met → ✅ Accept
                        If ROLLBACK_TRIGGER hit → ❌ Execute rollback procedure
Step 8:  [REPORT]       Document result
```

---

*Generated by Sora (QA/release validator)*
