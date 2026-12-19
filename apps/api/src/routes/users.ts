import { FastifyPluginAsync } from 'fastify'
import bcrypt from 'bcryptjs'
import { z } from 'zod'
import { prisma } from '../utils/prisma'
import { authenticate } from '../middleware/auth'

export const usersRoutes: FastifyPluginAsync = async (fastify) => {
  fastify.addHook('preHandler', authenticate)

  // ── GET /users/me ────────────────────────────────────────────────────────
  fastify.get('/me', async (request, reply) => {
    const { userId } = request.user
    const user = await prisma.user.findUnique({
      where: { id: userId },
      select: { id: true, name: true, email: true, role: true, avatar: true, createdAt: true },
    })
    if (!user) return reply.status(404).send({ error: 'Usuário não encontrado.' })
    return reply.send(user)
  })

  // ── PATCH /users/me ──────────────────────────────────────────────────────
  fastify.patch('/me', async (request, reply) => {
    const { userId } = request.user
    const schema = z.object({
      name: z.string().min(2).optional(),
      avatar: z.string().url().optional(),
    })
    const result = schema.safeParse(request.body)
    if (!result.success) {
      return reply.status(400).send({ error: result.error.errors[0].message })
    }
    const user = await prisma.user.update({
      where: { id: userId },
      data: result.data,
      select: { id: true, name: true, email: true, avatar: true },
    })
    return reply.send(user)
  })

  // ── PATCH /users/me/password ──────────────────────────────────────────────
  fastify.patch('/me/password', async (request, reply) => {
    const { userId } = request.user
    const schema = z.object({
      currentPassword: z.string(),
      newPassword: z.string().min(8),
    })
    const result = schema.safeParse(request.body)
    if (!result.success) {
      return reply.status(400).send({ error: result.error.errors[0].message })
    }

    const user = await prisma.user.findUnique({ where: { id: userId } })
    if (!user) return reply.status(404).send({ error: 'Usuário não encontrado.' })

    const valid = await bcrypt.compare(result.data.currentPassword, user.password)
    if (!valid) return reply.status(400).send({ error: 'Senha atual incorreta.' })

    const hashed = await bcrypt.hash(result.data.newPassword, 12)
    await prisma.user.update({ where: { id: userId }, data: { password: hashed } })

    return reply.send({ message: 'Senha atualizada com sucesso.' })
  })
}
