/**
 * Authenticated envelope encryption for sensitive radio credentials (AES-256-GCM).
 * Protects stream passwords, API keys, and edge agent secrets at rest.
 */

import crypto from 'node:crypto'

const ALGORITHM = 'aes-256-gcm'
const IV_LENGTH = 12 // 96 bits standard for GCM
const PREFIX = 'enc:v1:'

function getEncryptionKey(): Buffer {
  // STORAGE_ENCRYPTION_KEY is accepted as a legacy alias (older compose files).
  const envKey = process.env.ENCRYPTION_KEY || process.env.STORAGE_ENCRYPTION_KEY

  if (envKey) {
    if (envKey.length === 64) {
      // 64-char hex string
      return Buffer.from(envKey, 'hex')
    }
    // Hash arbitrary length string to guaranteed 32-byte key
    return crypto.createHash('sha256').update(envKey).digest()
  }

  if (process.env.NODE_ENV === 'production') {
    throw new Error(
      'FATAL: ENCRYPTION_KEY is required in production environments to secure stored credentials.'
    )
  }

  // Development/test fallback derived from JWT_SECRET or static seed
  const fallbackSeed = process.env.JWT_SECRET || 'dev-radiohub-secret-encryption-seed'
  return crypto.createHash('sha256').update(`radiohub-at-rest:${fallbackSeed}`).digest()
}

/**
 * Checks if a stored string is an encrypted envelope.
 */
export function isEncryptedSecret(value: string | null | undefined): boolean {
  if (!value) return false
  return value.startsWith(PREFIX)
}

/**
 * Encrypts a plain text secret using AES-256-GCM.
 * Output format: `enc:v1:<iv_hex>:<tag_hex>:<ciphertext_hex>`
 */
export function encryptSecret(plainText: string | null | undefined): string | null {
  if (plainText === null || plainText === undefined) {
    return null
  }

  if (typeof plainText !== 'string' || plainText.length === 0) {
    return plainText
  }

  // Already encrypted
  if (isEncryptedSecret(plainText)) {
    return plainText
  }

  const key = getEncryptionKey()
  const iv = crypto.randomBytes(IV_LENGTH)
  const cipher = crypto.createCipheriv(ALGORITHM, key, iv)

  const ciphertext = Buffer.concat([
    cipher.update(plainText, 'utf8'),
    cipher.final(),
  ])
  const tag = cipher.getAuthTag()

  return `${PREFIX}${iv.toString('hex')}:${tag.toString('hex')}:${ciphertext.toString('hex')}`
}

/**
 * Decrypts an AES-256-GCM envelope.
 * If the string does not match the envelope format, returns it unmodified
 * to allow seamless backward compatibility with legacy unencrypted records.
 */
export function decryptSecret(envelope: string | null | undefined): string | null {
  if (envelope === null || envelope === undefined) {
    return null
  }

  if (typeof envelope !== 'string' || envelope.length === 0) {
    return envelope
  }

  if (!isEncryptedSecret(envelope)) {
    // Unencrypted legacy value
    return envelope
  }

  const parts = envelope.slice(PREFIX.length).split(':')
  if (parts.length !== 3) {
    throw new Error('Malformed encrypted secret envelope')
  }

  const [ivHex, tagHex, cipherHex] = parts
  const key = getEncryptionKey()
  const iv = Buffer.from(ivHex, 'hex')
  const tag = Buffer.from(tagHex, 'hex')
  const ciphertext = Buffer.from(cipherHex, 'hex')

  const decipher = crypto.createDecipheriv(ALGORITHM, key, iv)
  decipher.setAuthTag(tag)

  const decrypted = Buffer.concat([
    decipher.update(ciphertext),
    decipher.final(),
  ])

  return decrypted.toString('utf8')
}
