import { mkdirSync, readFileSync, writeFileSync } from "node:fs"
import { join } from "node:path"
import {
  createPromptPlugin,
  opencodeConfigDir,
  sanitizeId,
  stateDirFor,
} from "../lib/plugin-common.ts"

const MODEL_LOCK_SUBDIR = "model-lock"

/**
 * Record the initial model for a session on first turn, or return an error
 * message when a later turn attempts to switch provider, model, or variant.
 */
export function checkOrLockModel(
  sessionID: string,
  modelKey: string,
  stateDir = stateDirFor(opencodeConfigDir(), MODEL_LOCK_SUBDIR)
): string | null {
  const lockFile = join(stateDir, sanitizeId(sessionID))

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

const ModelLockPlugin = createPromptPlugin("model-lock", ({ sessionID, providerID, modelID, variant }) => {
  const modelKey = variant ? `${providerID}/${modelID}#${variant}` : `${providerID}/${modelID}`
  const err = checkOrLockModel(sessionID, modelKey)
  if (err) throw new Error(err)
})

export default ModelLockPlugin
export { ModelLockPlugin }
