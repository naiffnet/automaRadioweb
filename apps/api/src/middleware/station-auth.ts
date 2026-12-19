import crypto from 'crypto'
import type { FastifyInstance, FastifyRequest } from 'fastify'
import { prisma } from '../utils/prisma'
import { hashToken } from '../utils/tokens'

/**
 * Station-scoped authorization helpers.
 *
 * Two kinds of principals can act on a station:
 *  - Users: access JWT (`typ: 'access'`) + a RadioMember row for that station.
 *  - Playout agents: opaque token sent in `X-Agent-Token`; only its SHA-256
 *    hash is stored in `Agent.tokenHash`, and the agent is bound to ONE radioId.
 */

export const ROLE_RANK: Record<string, number> = {
  VIEWER: 0,
  OPERATOR: 1,
  PRODUCER: 2,
  ADMIN: 3,
  OWNER: 4,
}

export type Principal =
  | { kind: 'user'; userId: string; radioId: string; role: string }
  | { kind: 'agent'; agentId: string; radioId: string }

/** Generates a new agent token. Returns the raw token (shown once) and its hash. */
export function generateAgentToken(): { raw: string; hash: string } {
  const raw = `rh_agent_${crypto.randomBytes(32).toString('base64url')}`
  return { raw, hash: hashToken(raw) }
}

/** Resolves an agent from a raw token. Returns null when invalid. */
export async function resolveAgent(rawToken: string | undefined | null) {
  if (!rawToken || typeof rawToken !== 'string' || rawToken.length < 20) return null
  const agent = await prisma.agent.findUnique({ where: { tokenHash: hashToken(rawToken) } })
  return agent ? { agentId: agent.id, radioId: agent.radioId } : null
}

/** Returns the membership role of a user in a station, or null if not a member. */
export async function getMembershipRole(userId: string, radioId: string): Promise<string | null> {
  const membership = await prisma.radioMember.findUnique({
    where: { userId_radioId: { userId, radioId } },
    select: { role: true },
  })
  return membership?.role ?? null
}

/** Verifies a raw access JWT. Returns the userId or null. */
export function verifyAccessJwt(fastify: FastifyInstance, raw: string | undefined | null): string | null {
  if (!raw) return null
  try {
    const decoded = fastify.jwt.verify(raw) as { userId?: string; typ?: string }
    if (decoded.typ !== 'access' || !decoded.userId) return null
    return decoded.userId
  } catch {
    return null
  }
}

function bearerFrom(request: FastifyRequest): string | null {
  const header = request.headers.authorization
  if (!header || !header.startsWith('Bearer ')) return null
  return header.slice('Bearer '.length).trim()
}

/**
 * Authorizes a request to act on `radioId` either as the station's agent
 * (X-Agent-Token) or as a member user with at least `minRole`.
 */
export async function authorizeStationActor(
  fastify: FastifyInstance,
  request: FastifyRequest,
  radioId: string,
  minRole: keyof typeof ROLE_RANK = 'OPERATOR'
): Promise<Principal | null> {
  const agentToken = request.headers['x-agent-token']
  if (typeof agentToken === 'string' && agentToken) {
    const agent = await resolveAgent(agentToken)
    if (agent && agent.radioId === radioId) return { kind: 'agent', ...agent }
    return null
  }

  const userId = verifyAccessJwt(fastify, bearerFrom(request))
  if (!userId) return null
  const role = await getMembershipRole(userId, radioId)
  if (!role || (ROLE_RANK[role] ?? -1) < ROLE_RANK[minRole]) return null
  return { kind: 'user', userId, radioId, role }
}
