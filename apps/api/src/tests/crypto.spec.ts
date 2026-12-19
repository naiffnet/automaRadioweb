import assert from 'node:assert'
import { encryptSecret, decryptSecret, isEncryptedSecret } from '../utils/crypto'

async function runTests() {
  console.log('--- Testing AES-256-GCM Envelope Encryption ---')

  // 1. Basic roundtrip
  const original = 'SuperSecretIcecastPass123!@#'
  const encrypted = encryptSecret(original)
  assert(encrypted !== null, 'Encrypted secret should not be null')
  assert(encrypted !== original, 'Ciphertext must differ from original')
  assert(encrypted.startsWith('enc:v1:'), 'Envelope must start with enc:v1:')
  assert(isEncryptedSecret(encrypted), 'isEncryptedSecret must return true')

  const decrypted = decryptSecret(encrypted)
  assert.strictEqual(decrypted, original, 'Decrypted value must equal original')
  console.log('✓ Roundtrip encryption and decryption matches')

  // 2. Idempotency on already encrypted string
  const doubleEncrypted = encryptSecret(encrypted)
  assert.strictEqual(doubleEncrypted, encrypted, 'Encrypting an already encrypted envelope should be a no-op')
  console.log('✓ Re-encryption idempotency verified')

  // 3. Backward compatibility: unencrypted legacy string passes through decryptSecret
  const legacyValue = 'plain_legacy_password'
  assert.strictEqual(isEncryptedSecret(legacyValue), false, 'Legacy value is not encrypted')
  const legacyDecrypted = decryptSecret(legacyValue)
  assert.strictEqual(legacyDecrypted, legacyValue, 'Legacy value should pass through unchanged')
  console.log('✓ Legacy unencrypted string backward compatibility verified')

  // 4. Null & undefined handling
  assert.strictEqual(encryptSecret(null), null)
  assert.strictEqual(decryptSecret(null), null)
  assert.strictEqual(encryptSecret(undefined), null)
  assert.strictEqual(decryptSecret(undefined), null)
  console.log('✓ Null/undefined handling verified')

  // 5. Tampered ciphertext detection
  const parts = encrypted.slice('enc:v1:'.length).split(':')
  // Tamper with ciphertext by flipping characters in the ciphertext hex
  const tamperedCipher = parts[2].slice(0, -2) + (parts[2].endsWith('a') ? 'b' : 'a')
  const tamperedEnvelope = `enc:v1:${parts[0]}:${parts[1]}:${tamperedCipher}`
  assert.throws(
    () => decryptSecret(tamperedEnvelope),
    /Unsupported state or unable to authenticate data|bad decrypt/i,
    'Tampered ciphertext must fail authentication'
  )
  console.log('✓ Tampered ciphertext authentication failure verified')

  // 6. Tampered auth tag detection
  const tamperedTag = parts[1].slice(0, -2) + (parts[1].slice(-2) === 'aa' ? 'bb' : 'aa')
  const tamperedTagEnvelope = `enc:v1:${parts[0]}:${tamperedTag}:${parts[2]}`
  assert.throws(
    () => decryptSecret(tamperedTagEnvelope),
    /Unsupported state or unable to authenticate data|bad decrypt/i,
    'Tampered auth tag must fail authentication'
  )
  console.log('✓ Tampered auth tag authentication failure verified')

  console.log('All AES-256-GCM crypto tests passed successfully!')
}

runTests().catch((err) => {
  console.error('Crypto tests failed:', err)
  process.exit(1)
})
