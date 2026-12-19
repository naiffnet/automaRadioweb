import { FastifyPluginAsync } from 'fastify'
import bcrypt from 'bcryptjs'
import { z } from 'zod'
import { prisma } from '../utils/prisma'
import { authenticate } from '../middleware/auth'
import {
  signAccessToken,
  issueRefreshToken,
  rotateRefreshToken,
  revokeRefreshToken,
} from '../utils/tokens'

const registerSchema = z.object({
  name: z.string().min(2, 'Nome deve ter ao menos 2 caracteres'),
  email: z.string().email('Email inválido'),
  password: z.string().min(8, 'Senha deve ter ao menos 8 caracteres'),
  radioName: z.string().min(2, 'Nome da rádio deve ter ao menos 2 caracteres'),
})

const loginSchema = z.object({
  email: z.string().email(),
  password: z.string().min(1),
})

function generateSlug(name: string): string {
  return name
    .toLowerCase()
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .replace(/[^a-z0-9\s-]/g, '')
    .replace(/\s+/g, '-')
    .replace(/-+/g, '-')
    .trim()
}

export const authRoutes: FastifyPluginAsync = async (fastify) => {
  // ── POST /auth/register ──────────────────────────────────────────────────
  fastify.post('/register', async (request, reply) => {
    const result = registerSchema.safeParse(request.body)
    if (!result.success) {
      return reply.status(400).send({
        error: 'Validation Error',
        message: result.error.errors[0].message,
        statusCode: 400,
      })
    }

    const { name, email, password, radioName } = result.data

    // Check if email already exists
    const existingUser = await prisma.user.findUnique({ where: { email } })
    if (existingUser) {
      return reply.status(409).send({
        error: 'Conflict',
        message: 'Este email já está cadastrado.',
        statusCode: 409,
      })
    }

    const hashedPassword = await bcrypt.hash(password, 12)

    // Generate unique slug for the radio
    let slug = generateSlug(radioName)
    const slugExists = await prisma.radio.findUnique({ where: { slug } })
    if (slugExists) {
      slug = `${slug}-${Date.now()}`
    }

    // Create user + radio + membership in a transaction
    const { user, radio } = await prisma.$transaction(async (tx) => {
      const user = await tx.user.create({
        data: {
          name,
          email,
          password: hashedPassword,
          // Global role stays minimal; station privileges come from RadioMember (OWNER below).
          role: 'OPERATOR',
        },
      })

      const radio = await tx.radio.create({
        data: {
          name: radioName,
          slug,
        },
      })

      await tx.radioMember.create({
        data: {
          userId: user.id,
          radioId: radio.id,
          role: 'OWNER',
        },
      })

      return { user, radio }
    })

    // Generate tokens with typed claims and hashed refresh token
    const accessToken = signAccessToken(fastify, {
      userId: user.id,
      email: user.email,
      role: user.role,
      radioId: radio.id,
    })

    const refreshToken = await issueRefreshToken(user.id)

    return reply.status(201).send({
      accessToken,
      refreshToken,
      user: {
        id: user.id,
        name: user.name,
        email: user.email,
        role: user.role,
      },
      radio: {
        id: radio.id,
        name: radio.name,
        slug: radio.slug,
      },
    })
  })

  // ── POST /auth/login ─────────────────────────────────────────────────────
  fastify.post('/login', async (request, reply) => {
    const result = loginSchema.safeParse(request.body)
    if (!result.success) {
      return reply.status(400).send({
        error: 'Validation Error',
        message: 'Email ou senha inválidos.',
        statusCode: 400,
      })
    }

    const { email, password } = result.data

    const user = await prisma.user.findUnique({
      where: { email },
      include: {
        radioMemberships: {
          include: { radio: true },
        },
      },
    })

    if (!user) {
      return reply.status(401).send({
        error: 'Unauthorized',
        message: 'Email ou senha incorretos.',
        statusCode: 401,
      })
    }

    const validPassword = await bcrypt.compare(password, user.password)
    if (!validPassword) {
      return reply.status(401).send({
        error: 'Unauthorized',
        message: 'Email ou senha incorretos.',
        statusCode: 401,
      })
    }

    const primaryMembership = user.radioMemberships[0]
    const radioId = primaryMembership?.radioId

    const accessToken = signAccessToken(fastify, {
      userId: user.id,
      email: user.email,
      role: user.role,
      radioId,
    })

    const refreshToken = await issueRefreshToken(user.id)

    return reply.send({
      accessToken,
      refreshToken,
      user: {
        id: user.id,
        name: user.name,
        email: user.email,
        role: user.role,
        avatar: user.avatar,
      },
      radios: user.radioMemberships.map((m) => ({
        id: m.radio.id,
        name: m.radio.name,
        slug: m.radio.slug,
        logo: m.radio.logo,
        role: m.role,
      })),
    })
  })

  // ── POST /auth/refresh ───────────────────────────────────────────────────
  fastify.post('/refresh', async (request, reply) => {
    const { refreshToken } = request.body as { refreshToken?: string }

    if (!refreshToken) {
      return reply.status(400).send({ error: 'Refresh token required' })
    }

    const rotated = await rotateRefreshToken(refreshToken)
    if (!rotated) {
      return reply.status(401).send({ error: 'Refresh token inválido ou expirado' })
    }

    const { user, refreshToken: newRefreshToken } = rotated
    const radioId = user.radioMemberships[0]?.radioId

    const newAccessToken = signAccessToken(fastify, {
      userId: user.id,
      email: user.email,
      role: user.role,
      radioId,
    })

    return reply.send({
      accessToken: newAccessToken,
      refreshToken: newRefreshToken,
    })
  })

  // ── POST /auth/logout ────────────────────────────────────────────────────
  fastify.post('/logout', async (request, reply) => {
    const { refreshToken } = request.body as { refreshToken?: string }

    if (refreshToken) {
      await revokeRefreshToken(refreshToken)
    }

    return reply.send({ message: 'Logout realizado com sucesso.' })
  })

  // ── GET /auth/me ─────────────────────────────────────────────────────────
  fastify.get(
    '/me',
    { preHandler: [authenticate] },
    async (request, reply) => {
      const { userId } = request.user

      const user = await prisma.user.findUnique({
        where: { id: userId },
        include: {
          radioMemberships: {
            include: { radio: true },
          },
        },
      })

      if (!user) {
        return reply.status(404).send({ error: 'Usuário não encontrado' })
      }

      return reply.send({
        id: user.id,
        name: user.name,
        email: user.email,
        role: user.role,
        avatar: user.avatar,
        radios: user.radioMemberships.map((m) => ({
          id: m.radio.id,
          name: m.radio.name,
          slug: m.radio.slug,
          logo: m.radio.logo,
          plan: m.radio.plan,
          role: m.role,
        })),
      })
    }
  )
}
