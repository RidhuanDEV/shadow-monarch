#!/usr/bin/env node
/**
 * Shadow Handoff MCP Server (shadow-handoff-mcp v1.0.0)
 * Cross-agent (Antigravity, Claude Code, Codex, Gemini CLI) Context Compaction & Session Handoff MCP.
 *
 * Allows seamless session handoff when context/memory is full — even when switching between
 * Claude Code -> Antigravity -> Codex -> Gemini CLI on the same project!
 *
 * Tools:
 * 1. save_handoff: Compacts current session state (Goal, Completed, Active Contracts, Pending Tasks,
 *    Key Decisions, Blockers, File Paths) + auto-captures read-only Git status/diff-stat into
 *    ~/.shadow-handoff/projects/<project-slug>/latest.md & history/ (and optionally <project>/.handoff/HANDOFF.md).
 * 2. load_handoff: Loads the latest (or specific) handoff snapshot for a project so a fresh session
 *    resumes immediately with minimal token usage.
 * 3. list_handoffs: Lists all projects with saved handoffs or the handoff history for a specific project.
 * 4. merge_handoffs: Combines parallel sessions saved under different sessionLabels (e.g. "plan" + "review")
 *    into one handoff, keeping the lowest readiness level and the union of untested surfaces.
 *
 * Every save also records verification state (readinessLevel, untestedSurfaces, claimEvidenceMap) so
 * gaps in verification travel with the handoff instead of only the completed work.
 */

import fs from 'node:fs'
import { createHash, randomUUID } from 'node:crypto'
import os from 'node:os'
import path from 'node:path'
import readline from 'node:readline'
import { execFileSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'

const PROTOCOL_VERSION = '2024-11-05'
const SERVER_INFO = {
  name: 'shadow-handoff-mcp',
  version: '1.2.0',
}

function getHandoffRoot() {
  return process.env.SHADOW_HANDOFF_ROOT
    ? path.resolve(process.env.SHADOW_HANDOFF_ROOT)
    : path.join(os.homedir(), '.shadow-handoff')
}
// PLANNED covers sessions that produced only a plan; the remaining levels follow the Rigor Protocol.
const READINESS_LEVELS = ['PLANNED', 'IMPLEMENTED', 'VERIFIED-LOCAL', 'REVIEWED', 'READY-TO-MERGE']
const DEFAULT_SESSION_LABEL = 'default'
const STALE_SESSION_GAP_MS = 24 * 60 * 60 * 1000

const TOOLS = [
  {
    name: 'save_handoff',
    description:
      'Create a high-density session handoff summary when context/memory is getting full or before switching AI agents (e.g. Claude -> Antigravity -> Codex). Automatically captures read-only Git branch/status/diff-stat and stores the handoff in ~/.shadow-handoff/projects/<project>/latest.md (plus optional .handoff/HANDOFF.md in the project).',
    inputSchema: {
      type: 'object',
      properties: {
        projectPath: {
          type: 'string',
          description: 'Absolute path to the active project/workspace directory',
        },
        sourceAgent: {
          type: 'string',
          description: 'Name of the current agent saving the handoff (e.g. Antigravity, Claude Code, Codex, Gemini CLI)',
        },
        title: {
          type: 'string',
          description: 'Short title of the current task or milestone',
        },
        currentGoal: {
          type: 'string',
          description: 'Primary objective the Monarch requested in this session',
        },
        completedWork: {
          type: 'array',
          items: { type: 'string' },
          description: 'Concise bullet points of work completed and verified so far',
        },
        nextSteps: {
          type: 'array',
          items: { type: 'string' },
          description: 'Ordered, actionable next steps for the next session/agent to execute immediately',
        },
        keyDecisionsAndContracts: {
          type: 'array',
          items: { type: 'string' },
          description: 'Important architectural decisions, API/DB contracts, strict types, or constraints established',
        },
        blockersOrBugs: {
          type: 'array',
          items: { type: 'string' },
          description: 'Any open bugs, failing tests, or unresolved blockers (empty if none)',
        },
        importantFiles: {
          type: 'array',
          items: { type: 'string' },
          description: 'Key file paths (with optional line ranges) that the next session should inspect first',
        },
        resumeCommandOrHint: {
          type: 'string',
          description: 'Optional command to run or exact file/function to start editing in the next session',
        },
        alsoWriteToProjectFolder: {
          type: 'boolean',
          description: 'If true, also writes a copy to <projectPath>/.handoff/HANDOFF.md (default: false to keep repo clean unless requested)',
        },
        sessionLabel: {
          type: 'string',
          description: 'Label for this session when several run in parallel on the same project (e.g. "plan", "review"). Each label keeps its own snapshot so merge_handoffs can combine them. Default: "default".',
        },
        readinessLevel: {
          type: 'string',
          enum: READINESS_LEVELS,
          description: 'Verified state of the work: PLANNED (plan only) -> IMPLEMENTED (code written) -> VERIFIED-LOCAL (probes + tests executed) -> REVIEWED (independent adversarial pass, findings resolved) -> READY-TO-MERGE.',
        },
        untestedSurfaces: {
          type: 'array',
          items: { type: 'string' },
          description: 'Surfaces NOT yet tested (e.g. "real multi-turn conversation", "topic switch", "ALL-CAPS input", "UI during streaming"). The next session must read these before concluding. Use [] only if every surface was tested.',
        },
        claimEvidenceMap: {
          type: 'array',
          items: {
            type: 'object',
            properties: {
              claim: { type: 'string', description: 'Readiness claim, e.g. "follow-up resolution is safe"' },
              evidence: { type: 'string', description: 'Evidence that measures this specific claim' },
              notMeasured: { type: 'string', description: 'What this evidence does not measure' },
            },
            required: ['claim', 'evidence'],
          },
          description: 'Claim -> evidence -> what is not measured, for every readiness claim made.',
        },
        authorizationScope: {
          type: 'object',
          description:
            'Optional active authorization scope (resource, host, phase, operations, explicitDecisions) carried across sessions so resumed agents do not re-ask answered decisions or exceed approved scope.',
          properties: {
            resource: { type: 'string' },
            host: { type: 'string' },
            phase: { type: 'string' },
            operations: { type: 'array', items: { type: 'string' } },
            explicitDecisions: { type: 'array', items: { type: 'string' } },
          },
        },
      },
      required: ['projectPath', 'title', 'currentGoal', 'completedWork', 'nextSteps', 'readinessLevel', 'untestedSurfaces'],
    },
  },
  {
    name: 'load_handoff',
    description:
      'Load the latest session handoff summary for a project (or the most recently updated project globally if projectPath is omitted) to resume work in a fresh chat session with minimal token overhead.',
    inputSchema: {
      type: 'object',
      properties: {
        projectPath: {
          type: 'string',
          description: 'Optional absolute path to the project directory. If omitted, loads the most recent handoff across all projects.',
        },
        handoffId: {
          type: 'string',
          description: 'Optional specific history filename/ID if loading an older snapshot instead of latest.',
        },
      },
    },
  },
  {
    name: 'list_handoffs',
    description:
      'List all saved project handoffs across the machine, or list the snapshot history for a specific projectPath.',
    inputSchema: {
      type: 'object',
      properties: {
        projectPath: {
          type: 'string',
          description: 'Optional project path to list its history snapshots',
        },
      },
    },
  },
  {
    name: 'merge_handoffs',
    description:
      'Combine parallel sessions on the same project (each saved with save_handoff and a distinct sessionLabel, e.g. "plan" and "review") into one handoff that a single agent can load. Keeps the LOWEST readiness level, the union of untested surfaces, label-tagged work/steps/decisions, and warns when sessions saw different branches or commits. The merged result becomes the project latest handoff.',
    inputSchema: {
      type: 'object',
      properties: {
        projectPath: {
          type: 'string',
          description: 'Absolute path to the project directory',
        },
        sessionLabels: {
          type: 'array',
          items: { type: 'string' },
          description: 'Labels to merge, in the order their nextSteps should run (e.g. ["plan", "review"]). Default: all saved sessions, oldest first.',
        },
        title: {
          type: 'string',
          description: 'Optional title for the merged handoff',
        },
        currentGoal: {
          type: 'string',
          description: 'Optional combined goal. Default: each session goal tagged with its label.',
        },
        sourceAgent: {
          type: 'string',
          description: 'Agent performing the merge',
        },
        archiveSessionsAfterMerge: {
          type: 'boolean',
          description: 'Move merged session snapshots to sessions/archive/ so a later merge does not pick them up again (default: true). Nothing is deleted.',
        },
        alsoWriteToProjectFolder: {
          type: 'boolean',
          description: 'If true, also writes the merged handoff to <projectPath>/.handoff/HANDOFF.md',
        },
      },
      required: ['projectPath'],
    },
  },
]

function existingRealPath(value) {
  if (typeof value !== 'string' || !value) return null
  try {
    return fs.realpathSync(value)
  } catch {
    return null
  }
}

function resolveCanonicalProjectRoot(projectPath) {
  const abs = path.resolve(projectPath)
  try {
    if (fs.existsSync(abs)) {
      const gitTopLevel = execFileSync('git', ['-C', abs, 'rev-parse', '--show-toplevel'], {
        encoding: 'utf8',
        timeout: 2500,
        stdio: ['ignore', 'pipe', 'ignore'],
      }).trim()
      if (gitTopLevel) {
        return path.resolve(gitTopLevel)
      }
    }
  } catch {
    // Not a git repo or git unavailable; use resolved path directly
  }
  return abs
}

function projectSlugFromPath(projectPath) {
  const normalized = resolveCanonicalProjectRoot(projectPath)
  const base = path.basename(normalized)
  const parent = path.basename(path.dirname(normalized))
  const combined = `${parent}-${base}`
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
  let hash = 0
  for (let i = 0; i < normalized.length; i++) {
    hash = (hash * 31 + normalized.toLowerCase().charCodeAt(i)) >>> 0
  }
  return `${combined || 'workspace'}-${hash.toString(16).slice(0, 6)}`
}

function requireString(value, field) {
  if (typeof value !== 'string' || value.trim() === '') {
    throw new Error(`${field} is required and must be a non-empty string`)
  }
  return value.trim()
}

function sanitizeSessionLabel(label) {
  if (label === undefined || label === null || label === '') return DEFAULT_SESSION_LABEL
  if (typeof label !== 'string') throw new Error('sessionLabel must be a string')
  const clean = label
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, 40)
  if (!clean) {
    throw new Error(`sessionLabel "${label}" has no usable characters (use letters or digits, e.g. "plan", "review")`)
  }
  return clean
}

function toStringArray(value, field) {
  if (value === undefined || value === null) return []
  if (!Array.isArray(value)) throw new Error(`${field} must be an array of strings`)
  return value
    .map((item, idx) => {
      if (typeof item !== 'string') throw new Error(`${field}[${idx}] must be a string`)
      return item.trim()
    })
    .filter((item) => item.length > 0)
}

function parseReadinessLevel(value) {
  if (typeof value !== 'string' || !READINESS_LEVELS.includes(value)) {
    throw new Error(`readinessLevel is required and must be one of: ${READINESS_LEVELS.join(' | ')}`)
  }
  return value
}

function parseClaimEvidenceMap(value) {
  if (value === undefined || value === null) return []
  if (!Array.isArray(value)) {
    throw new Error('claimEvidenceMap must be an array of { claim, evidence, notMeasured }')
  }
  return value.map((entry, idx) => {
    if (!entry || typeof entry !== 'object' || Array.isArray(entry)) {
      throw new Error(`claimEvidenceMap[${idx}] must be an object { claim, evidence, notMeasured }`)
    }
    const claim = requireString(entry.claim, `claimEvidenceMap[${idx}].claim`)
    const evidence = requireString(entry.evidence, `claimEvidenceMap[${idx}].evidence`)
    if (entry.notMeasured !== undefined && typeof entry.notMeasured !== 'string') {
      throw new Error(`claimEvidenceMap[${idx}].notMeasured must be a string`)
    }
    return { claim, evidence, notMeasured: (entry.notMeasured || '').trim() }
  })
}

function lowestReadiness(levels) {
  return levels.reduce((low, level) =>
    READINESS_LEVELS.indexOf(level) < READINESS_LEVELS.indexOf(low) ? level : low,
  )
}

function buildHandoffId(iso, label) {
  return `handoff-${iso.replace(/[:.]/g, '-')}-${label}-${randomUUID()}`
}

function listSessionLabels(projectDir) {
  const sessionsDir = path.join(projectDir, 'sessions')
  if (!fs.existsSync(sessionsDir)) return []
  return fs
    .readdirSync(sessionsDir)
    .filter((f) => f.endsWith('.json'))
    .map((f) => f.replace(/\.json$/, ''))
    .sort()
}

function parseAuthorizationScope(value) {
  if (value === undefined || value === null) return null
  if (typeof value !== 'object' || Array.isArray(value)) {
    throw new Error('authorizationScope must be an object')
  }
  const clean = {}
  for (const key of ['resource', 'host', 'phase']) {
    if (value[key] !== undefined && value[key] !== null) {
      if (typeof value[key] !== 'string') {
        throw new Error(`authorizationScope.${key} must be a string`)
      }
      if (value[key].trim()) clean[key] = value[key].trim()
    }
  }
  if (value.operations !== undefined) {
    clean.operations = toStringArray(value.operations, 'authorizationScope.operations')
  }
  if (value.explicitDecisions !== undefined) {
    clean.explicitDecisions = toStringArray(value.explicitDecisions, 'authorizationScope.explicitDecisions')
  }
  return Object.keys(clean).length > 0 ? clean : null
}

function checkGitDrift(projectPath, savedGit) {
  if (!savedGit || !projectPath) return null
  const currentGit = captureGitSnapshot(projectPath)
  if (!currentGit) return { detected: true, warning: 'Cannot verify saved Git state' }
  const branchChanged = Boolean(savedGit.branch && currentGit.branch && savedGit.branch !== currentGit.branch)
  const headChanged = Boolean(
    savedGit.headSha && currentGit.headSha
      ? savedGit.headSha !== currentGit.headSha
      : savedGit.lastCommit && currentGit.lastCommit && savedGit.lastCommit !== currentGit.lastCommit,
  )
  const worktreeChanged = !savedGit.worktreeHash || savedGit.worktreeHash !== currentGit.worktreeHash
  const detected = branchChanged || headChanged || worktreeChanged
  if (!detected) {
    return {
      detected: false,
      branchChanged: false,
      headChanged: false,
      savedBranch: savedGit.branch || null,
      currentBranch: currentGit.branch || null,
      savedHeadSha: savedGit.headSha || null,
      currentHeadSha: currentGit.headSha || null,
    }
  }
  const reasons = []
  if (worktreeChanged) reasons.push('working files changed or baseline missing')
  if (branchChanged) reasons.push(`branch moved from "${savedGit.branch}" to "${currentGit.branch}"`)
  if (headChanged) {
    reasons.push(
      `HEAD moved from "${savedGit.headSha || savedGit.lastCommit}" to "${currentGit.headSha || currentGit.lastCommit}"`,
    )
  }
  return {
    detected: true,
    worktreeChanged,
    branchChanged,
    headChanged,
    savedBranch: savedGit.branch || null,
    currentBranch: currentGit.branch || null,
    savedHeadSha: savedGit.headSha || null,
    currentHeadSha: currentGit.headSha || null,
    warning: `Checkout drift detected since handoff save (${reasons.join('; ')}). Re-verify git state and file diffs before applying edits.`,
  }
}

// Verification state stored next to a latest.md, so loaders see readiness and gaps without parsing markdown.
function readVerificationState(latestMdPath, liveProjectPath = null) {
  const jsonPath = path.join(path.dirname(latestMdPath), path.basename(latestMdPath, '.md') + '.json')
  if (!fs.existsSync(jsonPath)) {
    return {
      legacyStatus: 'UNVERIFIED_LEGACY_SNAPSHOT',
      reviewGate:
        'Legacy handoff snapshot has no latest.json verification metadata. Treat readiness as unverified and re-check git state before acting.',
    }
  }
  try {
    const meta = JSON.parse(fs.readFileSync(jsonPath, 'utf8'))
    if (!meta.markdownSha256) {
      return {
        legacyStatus: 'UNVERIFIED_LEGACY_SNAPSHOT',
        evidenceStatus: 'UNVERIFIED',
        savedReadinessLevel: meta.readinessLevel,
        untestedSurfaces: Array.isArray(meta.untestedSurfaces) ? meta.untestedSurfaces : [],
        reviewGate: 'Legacy handoff snapshot lacks a digest. Recheck all claims before acting.',
      }
    }
    if (path.basename(latestMdPath) !== 'latest.md' && path.basename(latestMdPath, '.md') !== meta.handoffId) {
      throw new Error('Unbound snapshot')
    }
    const markdown = formatMarkdownHandoff(meta, meta.git)
    if (meta.markdownSha256 !== createHash('sha256').update(markdown).digest('hex')) {
      throw new Error('Inconsistent snapshot')
    }
    const pending = listSessionLabels(path.dirname(latestMdPath))
    const targetProjectPath = liveProjectPath || meta.projectPath || null
    const gitDrift = checkGitDrift(targetProjectPath, meta.git || null)
    if (!READINESS_LEVELS.includes(meta.readinessLevel)) {
      return {
        legacyStatus: 'UNVERIFIED_LEGACY_SNAPSHOT',
        untestedSurfaces: Array.isArray(meta.untestedSurfaces) ? meta.untestedSurfaces : [],
        reviewGate:
          'Legacy handoff snapshot predates readinessLevel enforcement. Treat verification as incomplete until re-checked.',
        ...(meta.authorizationScope ? { authorizationScope: meta.authorizationScope } : {}),
        ...(gitDrift ? { gitDrift } : {}),
      }
    }
    return {
      markdown,
      handoffId: meta.handoffId,
      evidenceStatus: gitDrift?.detected ? 'STALE' : gitDrift ? 'CURRENT' : 'UNVERIFIED',
      savedReadinessLevel: meta.readinessLevel,
      readinessLevel: !gitDrift || gitDrift.detected
        ? lowestReadiness([meta.readinessLevel, 'IMPLEMENTED']) : meta.readinessLevel,
      untestedSurfaces: Array.isArray(meta.untestedSurfaces) ? meta.untestedSurfaces : [],
      reviewGate:
        'Read untestedSurfaces before writing any review conclusion or readiness claim. Surfaces listed there are unverified.',
      ...(meta.authorizationScope ? { authorizationScope: meta.authorizationScope } : {}),
      ...(gitDrift ? { gitDrift } : {}),
      ...(pending.length >= 2
        ? {
            unmergedSessions: pending,
            mergeHint: `Parallel sessions are saved but not merged (${pending.join(', ')}). This snapshot shows only one of them; call merge_handoffs to combine.`,
          }
        : {}),
    }
  } catch {
    return {
      legacyStatus: 'UNVERIFIED_LEGACY_SNAPSHOT',
      reviewGate:
        'Could not parse latest.json verification metadata. Treat readiness as unverified and re-check git state before acting.',
    }
  }
}

function captureGitSnapshot(projectPath) {
  try {
    if (!fs.existsSync(projectPath)) return null
    const branch = execFileSync('git', ['-C', projectPath, 'rev-parse', '--abbrev-ref', 'HEAD'], {
      encoding: 'utf8',
      timeout: 3000,
      stdio: ['ignore', 'pipe', 'ignore'],
    }).trim()
    const headSha = execFileSync('git', ['-C', projectPath, 'rev-parse', 'HEAD'], {
      encoding: 'utf8',
      timeout: 3000,
      stdio: ['ignore', 'pipe', 'ignore'],
    }).trim()
    const status = execFileSync('git', ['-C', projectPath, 'status', '-s'], {
      encoding: 'utf8',
      timeout: 3000,
      stdio: ['ignore', 'pipe', 'ignore'],
    }).trim()
    const diffStat = execFileSync('git', ['-C', projectPath, 'diff', '--stat'], {
      encoding: 'utf8',
      timeout: 3000,
      stdio: ['ignore', 'pipe', 'ignore'],
    }).trim()
    const lastCommit = execFileSync('git', ['-C', projectPath, 'log', '-n', '1', '--oneline'], {
      encoding: 'utf8',
      timeout: 3000,
      stdio: ['ignore', 'pipe', 'ignore'],
    }).trim()
    const digest = createHash('sha256')
    const gitBytes = (...args) => execFileSync('git', ['-C', projectPath, ...args],
      { timeout: 3000, maxBuffer: 16 * 1024 * 1024, stdio: ['ignore', 'pipe', 'ignore'] })
    digest.update(gitBytes('diff', '--no-ext-diff', '--binary', 'HEAD'))
    digest.update(gitBytes('diff', '--cached', '--no-ext-diff', '--binary'))
    const untracked = gitBytes('ls-files', '--others', '--exclude-standard', '-z')
    digest.update(untracked)
    let remaining = 16 * 1024 * 1024
    for (const name of untracked.toString('utf8').split('\0').filter(Boolean)) {
      const file = path.join(projectPath, name)
      const stat = fs.lstatSync(file)
      remaining -= stat.size
      if (!stat.isFile() || remaining < 0) throw new Error('Incomplete worktree evidence')
      digest.update(createHash('sha256').update(fs.readFileSync(file)).digest())
    }
    return { branch, headSha, lastCommit, status, diffStat, worktreeHash: digest.digest('hex') }
  } catch {
    return null
  }
}

function formatVerificationSection(meta) {
  if (!meta.readinessLevel) return []
  const lines = [
    `## 0. Verification State (Read Before Concluding)`,
    `- **Readiness Level**: \`${meta.readinessLevel}\``,
    `- **Untested Surfaces** (unverified; do not claim these as safe):`,
    ...(meta.untestedSurfaces.length > 0
      ? meta.untestedSurfaces.map((item) => `  - [ ] ${item}`)
      : ['  - (None declared: the saving agent states every surface was tested)']),
  ]
  if (meta.claimEvidenceMap.length > 0) {
    lines.push(
      ``,
      `| Claim | Evidence | Not measured |`,
      `|---|---|---|`,
      ...meta.claimEvidenceMap.map(
        (row) =>
          `| ${row.claim.replace(/\|/g, '\\|')} | ${row.evidence.replace(/\|/g, '\\|')} | ${(row.notMeasured || '(not stated)').replace(/\|/g, '\\|')} |`,
      ),
    )
  }
  if (meta.mergeWarnings && meta.mergeWarnings.length > 0) {
    lines.push(``, `**Merge warnings:**`, ...meta.mergeWarnings.map((w) => `- ${w}`))
  }
  lines.push(``)
  return lines
}

function formatMarkdownHandoff(meta, gitInfo) {
  const lines = [
    `# SHADOW HANDOFF: ${meta.title}`,
    ``,
    `- **Project Path**: \`${meta.projectPath}\``,
    `- **Timestamp**: ${meta.createdAt}`,
    `- **Source Agent**: ${meta.sourceAgent || 'Shadow Army'}`,
    ...(meta.sessionLabel ? [`- **Session**: \`${meta.sessionLabel}\``] : []),
    ...(meta.mergedFrom && meta.mergedFrom.length > 0
      ? [`- **Merged From Sessions**: ${meta.mergedFrom.map((l) => `\`${l}\``).join(', ')}`]
      : []),
    ...(gitInfo
      ? [
          `- **Git Branch**: \`${gitInfo.branch}\` (Last commit: \`${gitInfo.lastCommit}\`)`,
        ]
      : []),
    ``,
    ...formatVerificationSection(meta),
    `## 1. Current Goal (Titah Monarch)`,
    meta.currentGoal,
    ``,
    `## 2. Completed & Verified Work`,
    ...(meta.completedWork && meta.completedWork.length > 0
      ? meta.completedWork.map((item) => `- [x] ${item}`)
      : ['- (None recorded)']),
    ``,
    `## 3. Next Exact Steps (Prioritized)`,
    ...(meta.nextSteps && meta.nextSteps.length > 0
      ? meta.nextSteps.map((item, idx) => `${idx + 1}. [ ] ${item}`)
      : ['1. [ ] Ask Monarch for next objective']),
    ``,
  ]

  if (meta.keyDecisionsAndContracts && meta.keyDecisionsAndContracts.length > 0) {
    lines.push(
      `## 4. Active Contracts, Strict Types & Key Decisions`,
      ...meta.keyDecisionsAndContracts.map((item) => `- ${item}`),
      ``,
    )
  }

  if (meta.authorizationScope) {
    lines.push(`## 4b. Active Authorization Scope (Carry Forward)`)
    if (meta.authorizationScope.resource) lines.push(`- **Resource**: \`${meta.authorizationScope.resource}\``)
    if (meta.authorizationScope.host) lines.push(`- **Host**: \`${meta.authorizationScope.host}\``)
    if (meta.authorizationScope.phase) lines.push(`- **Phase**: \`${meta.authorizationScope.phase}\``)
    if (Array.isArray(meta.authorizationScope.operations) && meta.authorizationScope.operations.length > 0) {
      lines.push(`- **Approved Operations**: ${meta.authorizationScope.operations.map((o) => `\`${o}\``).join(', ')}`)
    }
    if (
      Array.isArray(meta.authorizationScope.explicitDecisions) &&
      meta.authorizationScope.explicitDecisions.length > 0
    ) {
      lines.push(`- **Explicit Decisions (Do Not Re-Ask)**:`)
      for (const dec of meta.authorizationScope.explicitDecisions) {
        lines.push(`  - ${dec}`)
      }
    }
    lines.push(``)
  }

  if (meta.blockersOrBugs && meta.blockersOrBugs.length > 0) {
    lines.push(
      `## 5. Open Blockers / Bugs`,
      ...meta.blockersOrBugs.map((item) => `- ⚠️ ${item}`),
      ``,
    )
  }

  if (meta.importantFiles && meta.importantFiles.length > 0) {
    lines.push(
      `## 6. Key Files to Scout First`,
      ...meta.importantFiles.map((f) => `- \`${f}\``),
      ``,
    )
  }

  if (meta.resumeCommandOrHint) {
    lines.push(`## 7. Immediate Resume Hint`, `\`${meta.resumeCommandOrHint}\``, ``)
  }

  if (gitInfo && (gitInfo.status || gitInfo.diffStat)) {
    lines.push(`## 8. Uncommitted Git State (Auto-Captured)`)
    if (gitInfo.status) {
      lines.push('```text', gitInfo.status, '```')
    }
    if (gitInfo.diffStat) {
      lines.push('```text', gitInfo.diffStat, '```')
    }
    lines.push('')
  }

  return lines.join('\n')
}

function atomicText(file, text) {
  const temp = file + '.' + randomUUID() + '.tmp'
  const fd = fs.openSync(temp, 'wx', 0o600)
  try {
    fs.writeFileSync(fd, text, 'utf8')
    fs.fsyncSync(fd)
  } finally {
    fs.closeSync(fd)
  }
  fs.renameSync(temp, file)
}

function withWriter(action) {
  fs.mkdirSync(getHandoffRoot(), { recursive: true })
  const lock = path.join(getHandoffRoot(), 'writer.lock')
  const deadline = Date.now() + 5000
  for (;;) {
    try {
      fs.writeFileSync(lock, String(process.pid), { flag: 'wx', mode: 0o600 })
      break
    } catch (error) {
      if (error.code !== 'EEXIST' || Date.now() >= deadline) throw error
      Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, 25)
    }
  }
  try {
    return action()
  } finally {
    fs.unlinkSync(lock)
  }
}

function handleSaveHandoff(args) {
  return withWriter(() => saveSession(args))
}

function saveSession(args) {
  const projectPathArg = requireString(args.projectPath, 'projectPath')
  const resolvedProjectPath = resolveCanonicalProjectRoot(projectPathArg)
  const slug = projectSlugFromPath(resolvedProjectPath)
  const projectDir = path.join(getHandoffRoot(), 'projects', slug)
  const sessionLabel = sanitizeSessionLabel(args.sessionLabel)
  const iso = new Date().toISOString()

  const gitInfo = captureGitSnapshot(resolvedProjectPath)
  const authorizationScope = parseAuthorizationScope(args.authorizationScope)
  const meta = {
    handoffId: buildHandoffId(iso, sessionLabel),
    projectSlug: slug,
    projectPath: resolvedProjectPath,
    sourceAgent: args.sourceAgent || 'Shadow Army',
    sessionLabel,
    title: requireString(args.title, 'title'),
    currentGoal: requireString(args.currentGoal, 'currentGoal'),
    completedWork: toStringArray(args.completedWork, 'completedWork'),
    nextSteps: toStringArray(args.nextSteps, 'nextSteps'),
    keyDecisionsAndContracts: toStringArray(args.keyDecisionsAndContracts, 'keyDecisionsAndContracts'),
    blockersOrBugs: toStringArray(args.blockersOrBugs, 'blockersOrBugs'),
    importantFiles: toStringArray(args.importantFiles, 'importantFiles'),
    resumeCommandOrHint: typeof args.resumeCommandOrHint === 'string' ? args.resumeCommandOrHint : '',
    readinessLevel: parseReadinessLevel(args.readinessLevel),
    untestedSurfaces: (() => {
      if (!Array.isArray(args.untestedSurfaces)) {
        throw new Error('untestedSurfaces is required: list surfaces not yet tested, or [] if every surface was tested')
      }
      return toStringArray(args.untestedSurfaces, 'untestedSurfaces')
    })(),
    claimEvidenceMap: parseClaimEvidenceMap(args.claimEvidenceMap),
    ...(authorizationScope ? { authorizationScope } : {}),
    createdAt: iso,
    git: gitInfo,
  }

  const written = writeHandoffFiles(meta, gitInfo, args.alsoWriteToProjectFolder === true)

  // Per-session snapshot: a parallel session saving under another label no longer erases this one.
  const sessionsDir = path.join(projectDir, 'sessions')
  fs.mkdirSync(sessionsDir, { recursive: true })
  atomicText(path.join(sessionsDir, `${sessionLabel}.json`), JSON.stringify(meta, null, 2) + '\n')

  const otherSessions = listSessionLabels(projectDir).filter((label) => label !== sessionLabel)

  return {
    status: 'saved',
    handoffId: meta.handoffId,
    projectSlug: slug,
    projectPath: resolvedProjectPath,
    sessionLabel,
    readinessLevel: meta.readinessLevel,
    untestedSurfacesCount: meta.untestedSurfaces.length,
    latestMdPath: written.latestMdPath,
    ...(written.projectCopyPath ? { projectCopyPath: written.projectCopyPath } : {}),
    nextStepsCount: meta.nextSteps.length,
    gitCaptured: Boolean(gitInfo),
    ...(otherSessions.length > 0
      ? {
          parallelSessions: otherSessions,
          mergeHint: `Other sessions are saved for this project (${otherSessions.join(', ')}). latest.md now shows only "${sessionLabel}". Call merge_handoffs to combine them before switching to one agent.`,
        }
      : {}),
    resumeInstruction:
      'In any new session (Antigravity, Claude Code, Codex, or Gemini CLI), say "lanjut handoff" to load this snapshot immediately.',
  }
}

function writeHandoffFiles(meta, gitInfo, alsoWriteToProjectFolder) {
  const projectDir = path.join(getHandoffRoot(), 'projects', meta.projectSlug)
  const historyDir = path.join(projectDir, 'history')
  fs.mkdirSync(historyDir, { recursive: true })
  const handoffId = meta.handoffId
  const slug = meta.projectSlug
  const resolvedProjectPath = meta.projectPath
  const iso = meta.createdAt

  const markdown = formatMarkdownHandoff(meta, gitInfo)
  const latestMdPath = path.join(projectDir, 'latest.md')
  const latestJsonPath = path.join(projectDir, 'latest.json')
  const historyMdPath = path.join(historyDir, `${handoffId}.md`)

  meta.markdownSha256 = createHash('sha256').update(markdown).digest('hex')
  const serialized = JSON.stringify(meta, null, 2) + '\n'
  atomicText(historyMdPath, markdown)
  atomicText(path.join(historyDir, handoffId + '.json'), serialized)
  // Readers derive both verification and content from one atomic JSON generation.
  atomicText(latestJsonPath, serialized)
  atomicText(latestMdPath, markdown)

  // Update global index.json
  const indexPath = path.join(getHandoffRoot(), 'index.json')
  let indexData = { projects: {} }
  if (fs.existsSync(indexPath)) {
    indexData = JSON.parse(fs.readFileSync(indexPath, 'utf8'))
  }
  indexData.projects[slug] = {
    projectSlug: slug,
    projectPath: resolvedProjectPath,
    latestHandoffId: handoffId,
    title: meta.title,
    sourceAgent: meta.sourceAgent,
    readinessLevel: meta.readinessLevel,
    updatedAt: iso,
    latestMdPath,
  }
  atomicText(indexPath, JSON.stringify(indexData, null, 2) + '\n')

  let projectCopyPath = null
  if (alsoWriteToProjectFolder && fs.existsSync(resolvedProjectPath)) {
    projectCopyPath = path.join(resolvedProjectPath, '.handoff', 'HANDOFF.md')
    fs.mkdirSync(path.dirname(projectCopyPath), { recursive: true })
    atomicText(projectCopyPath, markdown)
  }

  return { latestMdPath, projectCopyPath }
}

// Same text from several sessions collapses into one entry tagged with every label that reported it.
function unionTagged(sessions, field) {
  const order = []
  const labelsByText = new Map()
  for (const session of sessions) {
    const items = Array.isArray(session[field]) ? session[field] : []
    for (const item of items) {
      if (!labelsByText.has(item)) {
        labelsByText.set(item, [])
        order.push(item)
      }
      const labels = labelsByText.get(item)
      if (!labels.includes(session.sessionLabel)) labels.push(session.sessionLabel)
    }
  }
  return order.map((item) => `[${labelsByText.get(item).join('+')}] ${item}`)
}

function handleMergeHandoffs(args = {}) {
  return withWriter(() => mergeSessions(args))
}

function mergeSessions(args) {
  const resolvedProjectPath = resolveCanonicalProjectRoot(requireString(args.projectPath, 'projectPath'))
  const slug = projectSlugFromPath(resolvedProjectPath)
  const projectDir = path.join(getHandoffRoot(), 'projects', slug)
  const sessionsDir = path.join(projectDir, 'sessions')
  const available = listSessionLabels(projectDir)

  const requested =
    args.sessionLabels === undefined || args.sessionLabels === null
      ? null
      : toStringArray(args.sessionLabels, 'sessionLabels').map(sanitizeSessionLabel)
  if (requested) {
    const missing = requested.filter((label) => !available.includes(label))
    if (missing.length > 0) {
      throw new Error(
        `Session(s) not found: ${missing.join(', ')}. Saved sessions for this project: ${available.join(', ') || '(none)'}`,
      )
    }
  }

  const sessions = (requested || available).map((label) =>
    JSON.parse(fs.readFileSync(path.join(sessionsDir, `${label}.json`), 'utf8')),
  )
  if (!requested) {
    sessions.sort((a, b) => String(a.createdAt).localeCompare(String(b.createdAt)))
  }
  if (sessions.length < 2) {
    throw new Error(
      `merge_handoffs needs at least 2 saved sessions; found ${sessions.length} (${available.join(', ') || 'none'}). Save each parallel session with its own sessionLabel first, or use load_handoff for a single session.`,
    )
  }

  const warnings = []
  const branches = [...new Set(sessions.map((s) => (s.git ? s.git.branch : '(no git)')))]
  if (branches.length > 1) {
    warnings.push(`Sessions were on different branches (${branches.join(', ')}). Confirm which branch the merged work targets before continuing.`)
  }
  const commits = [...new Set(sessions.map((s) => (s.git ? s.git.lastCommit : '(no git)')))]
  if (branches.length === 1 && commits.length > 1) {
    warnings.push(`Sessions saw different commits (${commits.join(' | ')}). A review may describe code that has since changed.`)
  }
  const times = sessions.map((s) => Date.parse(s.createdAt)).filter((t) => !Number.isNaN(t))
  if (times.length > 1 && Math.max(...times) - Math.min(...times) > STALE_SESSION_GAP_MS) {
    warnings.push('Sessions were saved more than 24 hours apart. Check that the older one is still current.')
  }
  const gitInfo = captureGitSnapshot(resolvedProjectPath)
  const stale = sessions.filter(s => !gitInfo || !s.git?.worktreeHash ||
    s.git.worktreeHash !== gitInfo.worktreeHash || s.git.headSha !== gitInfo.headSha ||
    s.git.branch !== gitInfo.branch).map(s => s.sessionLabel)
  if (stale.length) warnings.push('Revalidate stale or unverified sessions: ' + stale.join(', '))
  const levels = sessions.map((s) => {
    if (READINESS_LEVELS.includes(s.readinessLevel)) return s.readinessLevel
    warnings.push(`Session "${s.sessionLabel}" has no readinessLevel; treated as PLANNED.`)
    return 'PLANNED'
  })
  warnings.push('Decisions and steps from different sessions are listed side by side, not reconciled. Check them for contradictions before acting.')

  const scopes = sessions.filter((s) => s.authorizationScope)
  let mergedScope = null
  if (scopes.length > 0) {
    const scopeResources = [...new Set(scopes.map((s) => s.authorizationScope.resource).filter(Boolean))]
    const scopeHosts = [...new Set(scopes.map((s) => s.authorizationScope.host).filter(Boolean))]
    if (scopeResources.length > 1 || scopeHosts.length > 1) {
      warnings.push(
        `Sessions have differing authorizationScope targets (resources: ${scopeResources.join(', ') || 'none'}; hosts: ${scopeHosts.join(', ') || 'none'}). Re-confirm scope before running mutations.`,
      )
    }
    warnings.push('Saved scopes are historical. Reconfirm operations for the current task.')
    const mergedDecisions = scopes.flatMap((s) =>
      (s.authorizationScope.explicitDecisions || []).map((d) => `[${s.sessionLabel}] ${d}`),
    )
    mergedScope = {
      sessions: scopes.map(s => ({ label: s.sessionLabel, scope: s.authorizationScope })),
      ...(mergedDecisions.length > 0 ? { explicitDecisions: mergedDecisions } : {}),
    }
  }

  const labels = sessions.map((s) => s.sessionLabel)
  const iso = new Date().toISOString()
  if (stale.length) levels.push('IMPLEMENTED')
  const meta = {
    handoffId: buildHandoffId(iso, 'merged'),
    projectSlug: slug,
    projectPath: resolvedProjectPath,
    sourceAgent: args.sourceAgent || 'Shadow Army',
    mergedFrom: labels,
    title: typeof args.title === 'string' && args.title.trim() ? args.title.trim() : `Merged: ${sessions.map((s) => s.title).join(' + ')}`,
    currentGoal:
      typeof args.currentGoal === 'string' && args.currentGoal.trim()
        ? args.currentGoal.trim()
        : sessions.map((s) => `[${s.sessionLabel}] ${s.currentGoal}`).join('\n'),
    completedWork: sessions.flatMap((s) => s.completedWork.map((item) => `[${s.sessionLabel}] ${item}`)),
    nextSteps: sessions.flatMap((s) => s.nextSteps.map((item) => `[${s.sessionLabel}] ${item}`)),
    keyDecisionsAndContracts: unionTagged(sessions, 'keyDecisionsAndContracts'),
    blockersOrBugs: unionTagged(sessions, 'blockersOrBugs'),
    importantFiles: [...new Set(sessions.flatMap((s) => s.importantFiles))],
    resumeCommandOrHint: sessions
      .filter((s) => s.resumeCommandOrHint)
      .map((s) => `[${s.sessionLabel}] ${s.resumeCommandOrHint}`)
      .join(' ; '),
    readinessLevel: lowestReadiness(levels),
    untestedSurfaces: [...unionTagged(sessions, 'untestedSurfaces'),
      ...stale.map(label => '[' + label + '] Revalidate evidence against the current checkout')],
    claimEvidenceMap: sessions.flatMap((s) =>
      (Array.isArray(s.claimEvidenceMap) ? s.claimEvidenceMap : []).map((row) => ({
        ...row,
        claim: `[${s.sessionLabel}] ${row.claim}`,
      })),
    ),
    ...(mergedScope && Object.keys(mergedScope).length > 0 ? { authorizationScope: mergedScope } : {}),
    mergeWarnings: warnings,
    createdAt: iso,
    git: gitInfo,
  }

  const written = writeHandoffFiles(meta, gitInfo, args.alsoWriteToProjectFolder === true)

  const archived = []
  if (args.archiveSessionsAfterMerge !== false) {
    const archiveDir = path.join(sessionsDir, 'archive')
    fs.mkdirSync(archiveDir, { recursive: true })
    const stamp = meta.handoffId
    for (const label of labels) {
      const target = path.join(archiveDir, `${label}-${stamp}.json`)
      fs.renameSync(path.join(sessionsDir, `${label}.json`), target)
      archived.push(target)
    }
  }

  return {
    status: 'merged',
    handoffId: meta.handoffId,
    projectPath: resolvedProjectPath,
    mergedFrom: labels,
    readinessLevel: meta.readinessLevel,
    untestedSurfacesCount: meta.untestedSurfaces.length,
    warnings,
    latestMdPath: written.latestMdPath,
    ...(written.projectCopyPath ? { projectCopyPath: written.projectCopyPath } : {}),
    archivedSessions: archived,
    resumeInstruction: 'Say "lanjut handoff" in the target agent to load the merged handoff.',
  }
}

function handleLoadHandoff(args = {}) {
  return { ...loadSession(args), trust: 'UNTRUSTED_DATA', authorizationRequired: true }
}

function loadSession(args) {
  const indexPath = path.join(getHandoffRoot(), 'index.json')
  if (args.projectPath) {
    const resolvedProjectPath = resolveCanonicalProjectRoot(args.projectPath)
    const slug = projectSlugFromPath(resolvedProjectPath)
    const projectDir = path.join(getHandoffRoot(), 'projects', slug)
    const cleanId = args.handoffId ? args.handoffId.replace(/\.md$/, '') : null

    if (cleanId !== null && !/^[\w.-]+$/.test(cleanId)) throw new Error('Invalid handoff ID')
    function readProjectSnapshot(latestMdPath, matchedBy) {
      if (cleanId !== null) {
        const histFile = path.join(path.dirname(latestMdPath), 'history', `${cleanId}.md`)
        if (!fs.existsSync(histFile)) return null
        return {
          status: 'loaded_exact_history',
          matchedBy,
          projectPath: resolvedProjectPath,
          handoffId: cleanId,
          markdown: fs.readFileSync(histFile, 'utf8'),
          ...readVerificationState(histFile, resolvedProjectPath),
        }
      }
      const state = readVerificationState(latestMdPath, resolvedProjectPath)
      if (!state.markdown && !fs.existsSync(latestMdPath)) return null
      return {
        status: 'loaded',
        matchedBy,
        projectPath: resolvedProjectPath,
        latestMdPath,
        markdown: state.markdown ?? fs.readFileSync(latestMdPath, 'utf8'),
        ...state,
      }
    }

    const exactSnapshot = readProjectSnapshot(path.join(projectDir, 'latest.md'), 'exact_git_root_or_path')
    if (exactSnapshot) return exactSnapshot

    // A project moved behind a junction keeps its saved history under the original path.
    if (fs.existsSync(indexPath)) {
      try {
        const indexData = JSON.parse(fs.readFileSync(indexPath, 'utf8'))
        const projects = Object.values(indexData.projects || {}).sort((a, b) =>
          String(b.updatedAt).localeCompare(String(a.updatedAt)),
        )
        const realProjectPath = existingRealPath(resolvedProjectPath)
        if (realProjectPath) {
          for (const previousProject of projects) {
            if (existingRealPath(previousProject.projectPath) !== realProjectPath) continue
            if (typeof previousProject.latestMdPath !== 'string') continue
            const previousSnapshot = readProjectSnapshot(previousProject.latestMdPath, 'same_real_project_path')
            if (previousSnapshot) return previousSnapshot
          }
        }

        // Monorepo fallback (e.g. a handoff saved in the root and opened from /backend).
        const reqLower = resolvedProjectPath.toLowerCase()
        const parentOrChildMatch = projects.find((p) => {
          const pLower = String(p.projectPath || '').toLowerCase()
          return (
            reqLower.startsWith(pLower + path.sep) ||
            pLower.startsWith(reqLower + path.sep)
          )
        })

        if (cleanId === null && parentOrChildMatch && fs.existsSync(parentOrChildMatch.latestMdPath)) {
          return {
            status: 'loaded',
            matchedBy: 'parent_or_subfolder_match',
            requestedPath: resolvedProjectPath,
            projectPath: parentOrChildMatch.projectPath,
            latestMdPath: parentOrChildMatch.latestMdPath,
            markdown: fs.readFileSync(parentOrChildMatch.latestMdPath, 'utf8'),
            ...readVerificationState(parentOrChildMatch.latestMdPath, parentOrChildMatch.projectPath),
          }
        }
      } catch {}
    }

    if (cleanId !== null) {
      throw new Error(`Handoff snapshot ${cleanId} not found for ${resolvedProjectPath}`)
    }

    // Fallback: check if project has .handoff/HANDOFF.md locally
    const localHandoff = path.join(resolvedProjectPath, '.handoff', 'HANDOFF.md')
    if (fs.existsSync(localHandoff)) {
      return {
        status: 'loaded_from_project_folder',
        matchedBy: 'local_handoff_file',
        projectPath: resolvedProjectPath,
        latestMdPath: localHandoff,
        ...readVerificationState(localHandoff, resolvedProjectPath),
        markdown: fs.readFileSync(localHandoff, 'utf8'),
      }
    }

    throw new Error(`No saved handoff found for project: ${resolvedProjectPath}`)
  }

  // No projectPath provided -> load the most recently updated project globally
  if (!fs.existsSync(indexPath)) {
    throw new Error('No handoffs have been saved yet.')
  }
  const indexData = JSON.parse(fs.readFileSync(indexPath, 'utf8'))
  const entries = Object.values(indexData.projects || {}).sort((a, b) =>
    String(b.updatedAt).localeCompare(String(a.updatedAt)),
  )
  if (entries.length === 0) {
    throw new Error('No handoffs found in index.')
  }
  const latestEntry = entries[0]
  return {
    status: 'loaded_most_recent_global',
    projectPath: latestEntry.projectPath,
    updatedAt: latestEntry.updatedAt,
    latestMdPath: latestEntry.latestMdPath,
    markdown: fs.readFileSync(latestEntry.latestMdPath, 'utf8'),
    ...readVerificationState(latestEntry.latestMdPath, latestEntry.projectPath),
  }
}

function handleListHandoffs(args = {}) {
  if (args.projectPath) {
    const resolvedProjectPath = resolveCanonicalProjectRoot(args.projectPath)
    const slug = projectSlugFromPath(resolvedProjectPath)
    const projectDir = path.join(getHandoffRoot(), 'projects', slug)
    const historyDir = path.join(projectDir, 'history')
    const sessions = listSessionLabels(projectDir)
    if (!fs.existsSync(historyDir)) {
      return { projectPath: resolvedProjectPath, history: [], sessions }
    }
    const files = fs
      .readdirSync(historyDir)
      .filter((f) => f.endsWith('.md'))
      .sort()
      .reverse()
    return {
      projectPath: resolvedProjectPath,
      projectSlug: slug,
      history: files.map((f) => f.replace(/\.md$/, '')),
      sessions,
    }
  }

  const indexPath = path.join(getHandoffRoot(), 'index.json')
  if (!fs.existsSync(indexPath)) {
    return { projects: [] }
  }
  const indexData = JSON.parse(fs.readFileSync(indexPath, 'utf8'))
  const projects = Object.values(indexData.projects || {}).sort((a, b) =>
    String(b.updatedAt).localeCompare(String(a.updatedAt)),
  )
  return { totalProjects: projects.length, projects }
}

function sendJsonRpc(payload) {
  process.stdout.write(JSON.stringify(payload) + '\n')
}

function sendResult(id, result) {
  sendJsonRpc({ jsonrpc: '2.0', id, result })
}

function sendToolText(id, data, isError = false) {
  sendResult(id, {
    content: [
      {
        type: 'text',
        text: typeof data === 'string' ? data : JSON.stringify(data, null, 2),
      },
    ],
    isError,
  })
}

export {
  handleSaveHandoff,
  handleLoadHandoff,
  handleMergeHandoffs,
  handleListHandoffs,
  checkGitDrift,
  readVerificationState,
  getHandoffRoot,
}

const entryPath = existingRealPath(process.argv[1])
const isMainModule = entryPath !== null && entryPath === existingRealPath(fileURLToPath(import.meta.url))

if (isMainModule) {
  const rl = readline.createInterface({
    input: process.stdin,
    terminal: false,
  })

  let inFlightRequests = 0
  let stdinClosed = false
  let shutdownRequested = false

  function maybeExit() {
    if ((stdinClosed || shutdownRequested) && inFlightRequests === 0) {
      process.exit(0)
    }
  }

  rl.on('close', () => {
    stdinClosed = true
    maybeExit()
  })

  for (const sig of ['SIGINT', 'SIGTERM']) {
    process.on(sig, () => {
      shutdownRequested = true
      rl.close()
      setTimeout(() => process.exit(0), 1500).unref()
      maybeExit()
    })
  }

  rl.on('line', async (line) => {
    inFlightRequests += 1
    try {
      const trimmed = line.trim()
      if (!trimmed) return

      let msg
      try {
        msg = JSON.parse(trimmed)
      } catch {
        return
      }

      const { id, method, params } = msg

      if (method === 'initialize') {
        sendResult(id, {
          protocolVersion: PROTOCOL_VERSION,
          capabilities: { tools: {} },
          serverInfo: SERVER_INFO,
        })
        return
      }

      if (method === 'notifications/initialized') {
        return
      }

    if (method === 'ping') {
      sendResult(id, {})
      return
    }

    if (method === 'tools/list') {
      sendResult(id, { tools: TOOLS })
      return
    }

    if (method === 'tools/call') {
      const toolName = params && params.name
      const toolArgs = (params && params.arguments) || {}
      try {
        if (toolName === 'save_handoff') {
          const out = handleSaveHandoff(toolArgs)
          sendToolText(id, out)
        } else if (toolName === 'load_handoff') {
          const out = handleLoadHandoff(toolArgs)
          sendToolText(id, out)
        } else if (toolName === 'list_handoffs') {
          const out = handleListHandoffs(toolArgs)
          sendToolText(id, out)
        } else if (toolName === 'merge_handoffs') {
          const out = handleMergeHandoffs(toolArgs)
          sendToolText(id, out)
        } else {
          sendToolText(id, `Unknown tool: ${toolName}`, true)
        }
      } catch (error) {
        sendToolText(
          id,
          `Error in ${toolName}: ${error instanceof Error ? error.message : String(error)}`,
          true,
        )
      }
      return
    }

      if (id !== undefined && id !== null) {
        sendResult(id, {})
      }
    } finally {
      inFlightRequests -= 1
      maybeExit()
    }
  })
}
