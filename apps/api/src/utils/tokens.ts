import crypto from 'crypto'
import type { FastifyInstance } from 'fastify'
import { prisma } from './prisma'
import { securityConfig } from '../config/security'

/**
 * Token helpers.
 *
 * - Access tokens: short-lived JWTs carrying `typ: 'access'`. The auth
 *   middleware rejects any JWT without this claim, so a leaked refresh token
 *   can no longer be used as an access token.
 * - Refresh tokens: opaque random strings (not JWTs). Only their SHA-256 hash
 *   is stored, and every use rotates the token (old one is deleted).
 */

export interface AccessClaims {
  userId: string
  email?: string
  role?: string
  radioId?: string
}

export function signAccessToken(fastify: FastifyInstance, claims: AccessClaims): string {
  return fastify.jwt.sign({ ...claims, typ: 'access' })
}

export function hashToken(raw: string): string {
  return crypto.createHash('sha256').update(raw).digest('hex')
}

export async function issueRefreshToken(userId: string): Promise<string> {
  const raw = crypto.randomBytes(48).toString('base64url')
  await prisma.refreshToken.create({
    data: {
      token: hashToken(raw),
      userId,
      expiresAt: new Date(Date.now() + securityConfig.refreshTokenTtlDays * 24 * 60 * 60 * 1000),
    },
  })
  return raw
}

/**
 * Validates and rotates a refresh token. Returns the owning user (with
 * memberships) and a brand-new refresh token, or null if invalid/expired.
 */
export async function rotateRefreshToken(raw: string) {
  const hashed = hashToken(raw)
  const stored = await prisma.refreshToken.findUnique({
    where: { token: hashed },
    include: { user: { include: { radioMemberships: true } } },
  })

  if (!stored) return null

  // Single use: an atomic deleteMany guarantees that only ONE concurrent request
  // can consume the token (the loser sees count === 0 and is rejected).
  const consumed = await prisma.refreshToken.deleteMany({ where: { id: stored.id } })
  if (consumed.count === 0) return null

  if (stored.expiresAt < new Date()) return null

  const newRefreshToken = await issueRefreshToken(stored.userId)
  return { user: stored.user, refreshToken: newRefreshToken }
}

export async function revokeRefreshToken(raw: string): Promise<void> {
  await prisma.refreshToken.deleteMany({ where: { token: hashToken(raw) } })
}
