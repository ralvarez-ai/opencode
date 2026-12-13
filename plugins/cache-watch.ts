import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs"
import { homedir } from "node:os"
import { join } from "node:path"

const INTERNAL_AGENTS = new Set(["title", "summary", "compaction"])
const DEFAULT_TTL_SECONDS = 1800

type CacheWatchConfig = {
  default_plan?: string
  default_ttl_seconds?: number
  plans?: Record<string, { anthropic_ttl_seconds?: number }>
  providers?: Record<string, number>
}

function opencodeConfigDir(): string {
  const xdg = process.env.XDG_CONFIG_HOME?.trim()
  return join(xdg ? xdg : join(homedir(), ".config"), "opencode")
}

function loadConfig(cfgDir: string): CacheWatchConfig {
  try {
    return JSON.parse(readFileSync(join(cfgDir, "cache-watch.json"), "utf8"))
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

/**
 * Resolve the expected prompt-cache TTL (in seconds) from env overrides,
 * active plan (for Anthropic/Claude), or provider defaults in cache-watch.json.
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
    "max"
  )
    .trim()
    .toLowerCase()

  const p = providerID.toLowerCase()
  const m = modelID.toLowerCase()
  if (p === "anthropic" || m.includes("claude")) {
    const configured = cfg.plans?.[plan]?.anthropic_ttl_seconds
    if (typeof configured === "number" && Number.isFinite(configured)) return configured
    return plan === "pro" || plan === "api" ? 300 : 3600
  }

  const providerTtl = cfg.providers?.[providerID] ?? cfg.providers?.[p]
  if (typeof providerTtl === "number" && Number.isFinite(providerTtl)) return providerTtl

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
  const safeId = sessionID.replace(/[^a-zA-Z0-9._-]/g, "_")
  const stateDir = join(cfgDir, "state", "cache-watch")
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

  const episodeFile = join(stateDir, `block-${safeId}-${lastStamp}`)
  if (existsSync(episodeFile)) {
    writeFileSync(stateFile, `${nowSeconds}\n`, "utf8")
    return null
  }

  writeFileSync(episodeFile, "", "utf8")
  const idleMin = Math.floor(idle / 60)
  const ttlMin = Math.floor(ttl / 60)
  return (
    `Cache likely expired (${idleMin}m idle, TTL ${ttlMin}m for ${providerID}/${modelID}). ` +
    `Prompt was not sent: run /clear to start clean, or resend to continue and rebuild.`
  )
}

function handlePromptEvent(event: any): void {
  const agent = typeof event?.agent === "string" ? event.agent : ""
  if (INTERNAL_AGENTS.has(agent)) return

  const sessionID = typeof event?.sessionID === "string" ? event.sessionID.trim() : ""
  const providerID = typeof event?.model?.providerID === "string" ? event.model.providerID.trim() : ""
  const modelID = typeof event?.model?.modelID === "string" ? event.model.modelID.trim() : ""
  if (!sessionID || !providerID || !modelID) return

  const err = checkCacheIdle(sessionID, providerID, modelID)
  if (err) throw new Error(err)
}

/**
 * OpenCode 2.x (and 1.x fallback) plugin that predicts prompt-cache expiry
 * from plan/provider TTL constants and blocks once per expired idle episode.
 */
const CacheWatchPlugin = {
  id: "cache-watch",

  async setup(ctx: any) {
    await ctx?.session?.hook?.("prompt", async (event: any) => {
      handlePromptEvent(event)
    })
  },

  async server() {
    return {
      "chat.message": async (input: any) => {
        handlePromptEvent(input)
      },
    }
  },
}

export default CacheWatchPlugin
export { CacheWatchPlugin }
