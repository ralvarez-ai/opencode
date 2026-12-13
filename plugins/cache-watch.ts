import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs"
import { join } from "node:path"
import {
  CACHE_CONFIG_FILENAME,
  DEFAULT_PLAN,
  DEFAULT_TTL_SECONDS,
  EPISODE_PREFIX,
  MAX_FALLBACK_TTL_SECONDS,
  PRO_FALLBACK_TTL_SECONDS,
  SECONDS_PER_MINUTE,
  createPromptPlugin,
  opencodeConfigDir,
  sanitizeId,
  stateDirFor,
} from "../lib/plugin-common.ts"

const CACHE_WATCH_SUBDIR = "cache-watch"
const PLAN_PROVIDERS = new Set(["anthropic"])
const PLAN_MODEL_TOKEN = "claude"

type ProviderRule = number | { ttl_seconds?: number; uses_plan?: boolean }

type CacheWatchConfig = {
  default_plan?: string
  default_ttl_seconds?: number
  plans?: Record<string, { ttl_seconds?: number }>
  providers?: Record<string, ProviderRule>
}

function loadConfig(cfgDir: string): CacheWatchConfig {
  try {
    return JSON.parse(readFileSync(join(cfgDir, CACHE_CONFIG_FILENAME), "utf8"))
  } catch {
    return {}
  }
}

function parseIntEnv(value: string | undefined): number | null {
  if (!value) return null
  const trimmed = value.trim()
  if (!/^\d+$/.test(trimmed)) return null
  return Number.parseInt(trimmed, 10)
}

function resolvePlanTtl(cfg: CacheWatchConfig, plan: string): number {
  const configured = cfg.plans?.[plan]?.ttl_seconds
  if (typeof configured === "number" && Number.isFinite(configured)) return configured
  return plan === "pro" || plan === "api" ? PRO_FALLBACK_TTL_SECONDS : MAX_FALLBACK_TTL_SECONDS
}

/**
 * Resolve the expected prompt-cache TTL (in seconds) from env overrides,
 * active plan, or provider rules in cache-watch.json.
 */
export function resolveCacheTtlSeconds(
  providerID: string,
  modelID: string,
  cfgDir = opencodeConfigDir()
): number {
  const envOverride =
    parseIntEnv(process.env.OPENCODE_CACHE_TTL_SECONDS) ??
    parseIntEnv(process.env.CACHE_TTL_SECONDS)
  if (envOverride !== null) return envOverride

  const cfg = loadConfig(cfgDir)
  const plan = (
    process.env.OPENCODE_PLAN ??
    process.env.CLAUDE_PLAN ??
    cfg.default_plan ??
    DEFAULT_PLAN
  )
    .trim()
    .toLowerCase()

  const p = providerID.toLowerCase()
  const rule = cfg.providers?.[providerID] ?? cfg.providers?.[p]
  if (typeof rule === "number" && Number.isFinite(rule)) return rule
  if (rule && typeof rule === "object") {
    if (rule.uses_plan) return resolvePlanTtl(cfg, plan)
    if (typeof rule.ttl_seconds === "number" && Number.isFinite(rule.ttl_seconds)) {
      return rule.ttl_seconds
    }
  }

  if (PLAN_PROVIDERS.has(p) || modelID.toLowerCase().includes(PLAN_MODEL_TOKEN)) {
    return resolvePlanTtl(cfg, plan)
  }

  if (typeof cfg.default_ttl_seconds === "number" && Number.isFinite(cfg.default_ttl_seconds)) {
    return cfg.default_ttl_seconds
  }
  return DEFAULT_TTL_SECONDS
}

/**
 * Block once per expired idle episode (`now - lastTurn > ttl`) so the user can
 * run `/clear` or resend deliberately to accept the cold rebuild.
 */
export function checkCacheIdle(
  sessionID: string,
  providerID: string,
  modelID: string,
  cfgDir = opencodeConfigDir(),
  nowSeconds = Math.floor(Date.now() / 1000)
): string | null {
  const safeId = sanitizeId(sessionID)
  const stateDir = stateDirFor(cfgDir, CACHE_WATCH_SUBDIR)
  const stateFile = join(stateDir, safeId)

  let rawStamp = ""
  try {
    rawStamp = readFileSync(stateFile, "utf8").trim()
  } catch {
    rawStamp = ""
  }

  if (!/^\d+$/.test(rawStamp)) {
    mkdirSync(stateDir, { recursive: true })
    writeFileSync(stateFile, `${nowSeconds}\n`, "utf8")
    return null
  }

  const lastStamp = Number.parseInt(rawStamp, 10)
  const ttl = resolveCacheTtlSeconds(providerID, modelID, cfgDir)
  const idle = nowSeconds - lastStamp
  if (idle <= ttl) {
    writeFileSync(stateFile, `${nowSeconds}\n`, "utf8")
    return null
  }

  const episodeFile = join(stateDir, `${EPISODE_PREFIX}${safeId}-${lastStamp}`)
  if (existsSync(episodeFile)) {
    writeFileSync(stateFile, `${nowSeconds}\n`, "utf8")
    return null
  }

  writeFileSync(episodeFile, "", "utf8")
  const idleMin = Math.floor(idle / SECONDS_PER_MINUTE)
  const ttlMin = Math.floor(ttl / SECONDS_PER_MINUTE)
  return (
    `Cache likely expired (${idleMin}m idle, TTL ${ttlMin}m for ${providerID}/${modelID}). ` +
    `Prompt was not sent: run /clear to start clean, or resend to continue and rebuild.`
  )
}

const CacheWatchPlugin = createPromptPlugin("cache-watch", ({ sessionID, providerID, modelID }) => {
  const err = checkCacheIdle(sessionID, providerID, modelID)
  if (err) throw new Error(err)
})

export default CacheWatchPlugin
export { CacheWatchPlugin }
