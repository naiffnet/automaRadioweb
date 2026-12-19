import crypto from 'crypto'
import fs from 'fs'
import path from 'path'

/**
 * Centralized security configuration.
 *
 * Fail-fast in production: the server refuses to boot with a missing or weak
 * JWT secret instead of silently falling back to a hardcoded value.
 * In development an ephemeral random secret is generated (sessions are lost
 * on restart, which is acceptable and safer than a well-known default).
 */

const KNOWN_WEAK_SECRETS = new Set([
  'radiohub-dev-secret-change-me',
  'your-super-secret-jwt-key-change-this-in-production',
  'secret',
  'changeme',
])

export const isProduction = process.env.NODE_ENV === 'production'

function resolveJwtSecret(): string {
  const secret = process.env.JWT_SECRET
  const isStrong = !!secret && secret.length >= 32 && !KNOWN_WEAK_SECRETS.has(secret)

  if (isStrong) return secret!

  if (isProduction) {
    throw new Error(
      '[security] JWT_SECRET ausente ou fraco. Defina um segredo com no mínimo 32 caracteres ' +
        "(ex.: node -e \"console.log(require('crypto').randomBytes(64).toString('hex'))\")."
    )
  }

  console.warn(
    '\n⚠️  [security] JWT_SECRET ausente/fraco — usando segredo EFÊMERO de desenvolvimento.\n' +
      '    As sessões serão invalidadas a cada reinício. Configure backend/.env para persistir.\n'
  )
  return crypto.randomBytes(48).toString('hex')
}

export const securityConfig = {
  jwtSecret: resolveJwtSecret(),
  accessTokenTtl: process.env.JWT_EXPIRES_IN || '15m',
  refreshTokenTtlDays: Number(process.env.REFRESH_TOKEN_TTL_DAYS) || 30,
  /** Liquidsoap configs contain credentials — must NEVER live under a public static dir. */
  runtimeDir: process.env.RUNTIME_DIR || 'runtime',
}

/**
 * Absolute path inside the PRIVATE runtime directory (never served over HTTP).
 * Use it for anything containing secrets or personal data: webhook configs,
 * push subscriptions, generated e-mails, Liquidsoap configs.
 * The parent directory is created on demand.
 */
export function runtimePath(...segments: string[]): string {
  const base = path.resolve(process.cwd(), securityConfig.runtimeDir)
  const full = path.resolve(base, ...segments)
  if (!full.startsWith(base)) throw new Error('[security] runtimePath escaped the runtime directory')
  const dir = segments.length && path.extname(full) ? path.dirname(full) : full
  fs.mkdirSync(dir, { recursive: true })
  return full
}
