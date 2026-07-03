# Garda Security Review — WhatsApp Bridge npm Audit

**Date:** 2026-06-20  
**Reviewer:** Garda  
**Target:** `/home/hermes/.hermes/hermes-agent/scripts/whatsapp-bridge`

---

## npm Audit Summary

| Package | Severity | Vulnerability | Fix Available |
|---------|----------|--------------|:-------------:|
| baileys 7.x | **CRITICAL** | Message upsert / hist sync spoofing & app state corruption (GHSA-qvv5-jq5g-4cgg) | ❌ No fix |
| protobufjs <=7.6.2 | **HIGH** | DoS via unbounded recursive JSON descriptor expansion (GHSA-jggg-4jg4-v7c6) | ✅ ^7.5.5→7.6.4 |
| protobufjs <=7.6.2 | **HIGH** | Schema-derived names shadow runtime-significant properties (GHSA-f38q-mgvj-vph7) | ✅ ^7.5.5→7.6.4 |
| protobufjs <=7.6.2 | **HIGH** | DoS via unbounded Any expansion during JSON conversion (GHSA-wcpc-wj8m-hjx6) | ✅ ^7.5.5→7.6.4 |
| ws 8.0.0–8.20.1 | **HIGH** | Uninitialized memory disclosure (GHSA-58qx-3vcg-4xpx) | ✅ npm audit fix |
| ws 8.0.0–8.20.1 | **HIGH** | Memory exhaustion DoS from tiny fragments (GHSA-96hv-2xvq-fx4p) | ✅ npm audit fix |
| qs 6.11.1–6.15.1 | **MODERATE** | Remotely triggerable DoS in qs.stringify (GHSA-q8mj-m7cp-5q26) | ✅ npm audit fix |

**Installed versions:** protobufjs 7.5.6, ws 8.20.0, express 4.22.1

---

## 1. Redaction Check — Are there secrets in the audit output?

**PASS** — No tokens, API keys, secrets, credentials, or sensitive configuration data in the npm audit output. The output contains only CVE/GHSA identifiers, package names, version ranges, and severity levels.

Source code inspection of bridge.js (808 lines), allowlist.js (88 lines), package.json, and package-lock.json found:
- No hardcoded API keys or tokens
- No .env files committed
- No hardcoded credentials
- Secrets managed exclusively via environment variables at runtime (`WHATSAPP_ALLOWED_USERS`, etc.)

---

## 2. Exploitability in Deployment Context

**Deployment characteristics:**
- Runs in an **Incus container** (isolated, no public network exposure)
- HTTP server binds **only to 127.0.0.1** (loopback)
- Host-header validation defends against DNS rebinding
- WebSocket connection is **outbound-only** to `wss://web.whatsapp.com`
- No incoming HTTP from the internet reaches this bridge

### baileys CRITICAL — App state corruption via protocol messages
- **Exploitation path:** A malicious peer (or MitM on the WhatsApp WebSocket) sends crafted protocolMessage payloads.
- **Context assessment:** The WebSocket connection is to official WhatsApp servers (`wss://web.whatsapp.com`). Exploitation requires either:
  a) WhatsApp infrastructure sending malicious payloads (unlikely — this would affect all users)
  b) A MitM on the outbound connection (requires compromising the container's network path)
- **Risk in context:** LOW — plausible for state corruption if WhatsApp changes protocol, but not exploitable by external attackers. No remote code execution vector.

### protobufjs HIGH — DoS via unbounded expansion
- **Exploitation path:** Crafted protobuf messages cause CPU/memory exhaustion during parsing.
- **Context assessment:** Inbound messages from WhatsApp are parsed through protobufjs. A DoS could render the bridge unresponsive but is contained within the Incus container (cgroups prevent host impact).
- **Risk in context:** LOW-MODERATE — could affect bridge availability but not data confidentiality/integrity.

### ws HIGH — Uninitialized memory / DoS
- **Exploitation path:** Crafted WebSocket frames from the peer.
- **Context assessment:** Same as baileys — requires malicious WhatsApp server or MitM.
- **Risk in context:** LOW — uninitialized memory disclosure could leak heap data, but the attack surface is the WhatsApp server only.

### qs MODERATE — DoS in qs.stringify
- **Exploitation path:** HTTP query string crafted to cause crash.
- **Context assessment:** Endpoint is localhost-only with Host-header validation. The Python gateway adapter is the only consumer.
- **Risk in context:** NEGLIGIBLE — not reachable from outside the container.

---

## 3. Patch Safety — Is `npm audit fix` Safe?

| Concern | Assessment |
|---------|-----------|
| Changes package-lock.json? | **Yes** — updates resolved versions |
| Changes node_modules? | **Yes** — replaces protobufjs, ws, qs |
| Needs bridge restart? | **Yes** — Node.js loads modules at process start; in-memory modules don't update |
| Rollback capability? | **Yes** — backup `package.json` + `package-lock.json` before fix; revert via `git checkout` |
| Semver compatibility of updates | protobufjs 7.5.6→7.6.4 (patch level, safe), ws 8.20.0→latest 8.x (minor, safe), qs (patch, safe) |
| Baileys affected? | **No** — no fix available, won't be touched |

**Assessment: CONDITIONALLY SAFE** — Safe to run with these conditions:
- **Backup first** (`cp package.json package.json.bak && cp package-lock.json package-lock.json.bak`)
- **Schedule during maintenance window** (bridge will be unavailable briefly during restart)
- **Verify after restart** (hit `/health` endpoint to confirm bridge reconnects)

---

## 4. `--force` Flag Risk

**Assessment: DANGEROUS — DO NOT USE**

`npm audit fix --force` would:
1. **Attempt to force-update baileys** — Since baileys has no fix and is pinned to a specific git commit, `--force` cannot patch it. But it could cause unnecessary semver-major bumps on other deps.
2. **Potentially break Express** — Could force Express beyond `^4.21.0` caret range, pulling in v5.x which has breaking API changes (different middleware signatures, removed APIs).
3. **Break pinning** — The baileys dependency is deliberately pinned by commit hash; `--force` may try to rewrite this.
4. **Unpredictable tree resolution** — npm's `--force` bypasses semver range checks and peer dependency validation, which can produce a broken `node_modules` tree.

There is **no benefit** to `--force` here — all fixable vulnerabilities (protobufjs, ws, qs) are addressed by standard `npm audit fix` without forcing.

---

## 5. Rollback Adequacy

**YES** — backups are sufficient rollback strategy:
- `package.json` backup preserves dependency declarations
- `package-lock.json` backup preserves exact resolved versions
- Restore: `cp package.json.bak package.json && cp package-lock.json.bak package-lock.json && npm ci`
- Full rollback is `git checkout -- package.json package-lock.json && npm ci` (if versioned)

The bridge's auth state (WhatsApp session credentials) lives in `~/.hermes/whatsapp/session/` and is unaffected by npm operations — no risk of auth loss.

---

## Final Review Output

```
GARDA_REVIEW:
  REDACTION_PASS: PASS
  SECRET_EXPOSURE_RISK: No secrets exposed. All credentials managed via runtime env vars.
    No .env files, no hardcoded tokens, no API keys in source or audit output.
  EXPLOITABILITY_IN_CONTEXT: LOW. Bridge is containerized, loopback-bound, with
    outbound-only WebSocket to official WhatsApp infra. No public network exposure.
    baileys critical requires malicious WhatsApp server or MitM. protobufjs/ws DoS
    could impact bridge availability but is container-contained. qs moderate is
    localhost-only and negligible.
  PATCH_SAFETY: CONDITIONAL — safe with backup, maintenance window, and post-restart
    verification. All fixable vulns are semver-compatible (protobufjs 7.5.6→7.6.4,
    ws 8.20.0→latest 8.x, qs patch bump).
  FORCE_FLAG_RISK: DANGEROUS — must NOT use --force. Could break Express pinning,
    disrupt baileys commit pinning, and produce broken dependency tree with no
    benefit (all fixable vulns fixed by standard npm audit fix).
  ROLLBACK_ADEQUACY: YES — package.json + package-lock.json backups plus git restore
    provide full rollback. Auth state unaffected.
  OVERALL_VERDICT: APPROVED (conditional)
  CONDITIONS:
    1. Backup package.json and package-lock.json before running npm audit fix
    2. Run during maintenance window (brief bridge restart required)
    3. Verify bridge reconnects after restart via /health endpoint
    4. Do NOT use --force under any circumstances
    5. Accept remaining baileys critical risk (no fix available; low exploitability
       in current deployment context)
    6. Monitor WhatsApp security advisories for baileys fix release
```
