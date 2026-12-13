import { mkdirSync, readFileSync, writeFileSync } from "node:fs"
import { homedir } from "node:os"
import { join } from "node:path"

const INTERNAL_AGENTS = new Set(["title", "summary", "compaction"])

function defaultStateDir(): string {
  const xdg = process.env.XDG_CONFIG_HOME?.trim()
  const base = xdg ? xdg : join(homedir(), ".config")
  return join(base, "opencode", "state", "model-lock")
}

/**
 * Record the initial model for a session on first turn, or return an error
 * message when a later turn attempts to switch provider, model, or variant.
 */
export function checkOrLockModel(
  sessionID: string,
  modelKey: string,
  stateDir = defaultStateDir()
): string | null {
  const safeId = sessionID.replace(/[^a-zA-Z0-9._-]/g, "_")
  const lockFile = join(stateDir, safeId)

  let locked = ""
  try {
    locked = readFileSync(lockFile, "utf8").trim()
  } catch {
    locked = ""
  }

  if (!locked) {
    mkdirSync(stateDir, { recursive: true })
    writeFileSync(lockFile, `${modelKey}\n`, "utf8")
    return null
  }

  if (locked === modelKey) return null

  return (
    `Blocked: model or variant changed mid-session (${locked} -> ${modelKey}). ` +
    `Switching breaks the prompt prefix cache; switch back to ${locked} or start a new session.`
  )
}

function handlePromptEvent(event: any): void {
  const agent = typeof event?.agent === "string" ? event.agent : ""
  if (INTERNAL_AGENTS.has(agent)) return

  const sessionID = typeof event?.sessionID === "string" ? event.sessionID.trim() : ""
  const providerID = typeof event?.model?.providerID === "string" ? event.model.providerID.trim() : ""
  const modelID = typeof event?.model?.modelID === "string" ? event.model.modelID.trim() : ""
  const variant =
    typeof event?.model?.variant === "string"
      ? event.model.variant.trim()
      : typeof event?.variant === "string"
        ? event.variant.trim()
        : ""

  if (!sessionID || !providerID || !modelID) return

  const modelKey = variant ? `${providerID}/${modelID}#${variant}` : `${providerID}/${modelID}`
  const err = checkOrLockModel(sessionID, modelKey)
  if (err) throw new Error(err)
}

/**
 * OpenCode 2.x (and 1.x fallback) plugin that locks each session to its
 * initial provider/model/variant to preserve the prompt prefix cache.
 */
const ModelLockPlugin = {
  id: "model-lock",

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

export default ModelLockPlugin
export { ModelLockPlugin }
