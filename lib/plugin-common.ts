import { homedir } from "node:os"
import { join } from "node:path"

export const OPENCODE_DIRNAME = "opencode"
export const STATE_DIRNAME = "state"
export const INTERNAL_AGENTS = new Set(["title", "summary", "compaction"])
export const DEFAULT_PLAN = "max"
export const DEFAULT_TTL_SECONDS = 1800
export const PRO_FALLBACK_TTL_SECONDS = 300
export const MAX_FALLBACK_TTL_SECONDS = 3600
export const SECONDS_PER_MINUTE = 60
export const EPISODE_PREFIX = "block-"
export const CACHE_CONFIG_FILENAME = "cache-watch.json"

export type PromptContext = {
  sessionID: string
  providerID: string
  modelID: string
  variant: string
}

export function opencodeConfigDir(): string {
  const xdg = process.env.XDG_CONFIG_HOME?.trim()
  return join(xdg ? xdg : join(homedir(), ".config"), OPENCODE_DIRNAME)
}

export function stateDirFor(cfgDir: string, subdir: string): string {
  return join(cfgDir, STATE_DIRNAME, subdir)
}

export function sanitizeId(raw: string): string {
  return raw.replace(/[^a-zA-Z0-9._-]/g, "_")
}

export function parsePromptEvent(event: any): PromptContext | null {
  const agent = typeof event?.agent === "string" ? event.agent : ""
  if (INTERNAL_AGENTS.has(agent)) return null

  const sessionID = typeof event?.sessionID === "string" ? event.sessionID.trim() : ""
  const providerID = typeof event?.model?.providerID === "string" ? event.model.providerID.trim() : ""
  const modelID = typeof event?.model?.modelID === "string" ? event.model.modelID.trim() : ""
  if (!sessionID || !providerID || !modelID) return null

  const variant =
    typeof event?.model?.variant === "string"
      ? event.model.variant.trim()
      : typeof event?.variant === "string"
        ? event.variant.trim()
        : ""

  return { sessionID, providerID, modelID, variant }
}

/**
 * Build a dual OpenCode 2.x (`setup`) and 1.x (`server`) plugin wrapper around
 * a prompt-admission handler.
 */
export function createPromptPlugin(id: string, handler: (ctx: PromptContext) => void) {
  const run = (event: any) => {
    const parsed = parsePromptEvent(event)
    if (parsed) handler(parsed)
  }

  return {
    id,

    async setup(ctx: any) {
      await ctx?.session?.hook?.("prompt", async (event: any) => {
        run(event)
      })
    },

    async server() {
      return {
        "chat.message": async (input: any) => {
          run(input)
        },
      }
    },
  }
}
