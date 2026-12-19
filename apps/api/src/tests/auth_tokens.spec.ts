import assert from 'assert'
import { hashToken, issueRefreshToken, rotateRefreshToken, revokeRefreshToken } from '../utils/tokens'
import { prisma } from '../utils/prisma'
import { securityConfig } from '../config/security'

async function runTests() {
  console.log('🔒 Starting Auth & Token Security Spec Suite...\n')

  let passed = 0
  let failed = 0

  async function test(name: string, fn: () => Promise<void> | void) {
    try {
      await fn()
      console.log(` ✅ PASS: ${name}`)
      passed++
    } catch (e: any) {
      console.error(` ❌ FAIL: ${name}`)
      console.error(e)
      failed++
    }
  }

  // 1. Token Hashing Test
  await test('hashToken generates stable SHA-256 hex', () => {
    const raw = 'test_token_sample'
    const h1 = hashToken(raw)
    const h2 = hashToken(raw)
    assert.strictEqual(h1, h2)
    assert.strictEqual(h1.length, 64)
    assert.notStrictEqual(h1, raw)
  })

  // 2. Issue & Rotate Refresh Token (Single-Use Rotation)
  await test('issueRefreshToken & rotateRefreshToken provides single-use rotation', async () => {
    // Create a temporary user
    const tempUser = await prisma.user.create({
      data: {
        email: `test_token_user_${Date.now()}@radiohub.test`,
        name: 'Token Tester',
        password: 'hashed_password_123',
        role: 'OPERATOR',
      },
    })

    try {
      const rawRefreshToken = await issueRefreshToken(tempUser.id)
      assert.ok(rawRefreshToken, 'Raw refresh token should be issued')

      // Verify stored in DB as hash, NOT raw text
      const stored = await prisma.refreshToken.findUnique({
        where: { token: hashToken(rawRefreshToken) },
      })
      assert.ok(stored, 'Hashed token must exist in database')
      assert.strictEqual(stored?.userId, tempUser.id)

      // Rotate token
      const rotation = await rotateRefreshToken(rawRefreshToken)
      assert.ok(rotation, 'Rotation must succeed for valid token')
      assert.strictEqual(rotation?.user.id, tempUser.id)
      assert.notStrictEqual(rotation?.refreshToken, rawRefreshToken, 'Rotated token must be different')

      // REPLAY ATTACK TEST: Old token must be invalidated immediately
      const reuseAttempt = await rotateRefreshToken(rawRefreshToken)
      assert.strictEqual(reuseAttempt, null, 'Old refresh token must be rejected upon reuse')

      // Revocation test
      await revokeRefreshToken(rotation!.refreshToken)
      const afterRevoke = await rotateRefreshToken(rotation!.refreshToken)
      assert.strictEqual(afterRevoke, null, 'Revoked token must be rejected')
    } finally {
      // Cleanup
      await prisma.refreshToken.deleteMany({ where: { userId: tempUser.id } })
      await prisma.user.delete({ where: { id: tempUser.id } })
    }
  })

  // 3. Runtime directory check
  await test('Liquidsoap runtime directory is not located in public uploads', () => {
    assert.ok(
      !securityConfig.runtimeDir.includes('uploads'),
      'runtimeDir must not be inside uploads directory'
    )
  })

  console.log(`\n🏁 Auth Security Summary: ${passed} passed, ${failed} failed.\n`)
  if (failed > 0) process.exit(1)
}

runTests().catch((err) => {
  console.error('Test run failed:', err)
  process.exit(1)
})
