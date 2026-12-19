import { FastifyPluginAsync } from 'fastify'
import { z } from 'zod'
import { prisma } from '../utils/prisma'
import { authenticate } from '../middleware/auth'

const programSchema = z.object({
  title: z.string().min(2),
  description: z.string().optional(),
  host: z.string().optional(),
  category: z.string().optional(),
})

const scheduleSchema = z.object({
  dayOfWeek: z.number().min(0).max(6),
  startTime: z.string().regex(/^\d{2}:\d{2}$/),
  durationMin: z.number().min(1),
  isRecurrent: z.boolean().default(true),
})

export const programRoutes: FastifyPluginAsync = async (fastify) => {
  fastify.addHook('preHandler', authenticate)

  // ── GET /programs ────────────────────────────────────────────────────────
  fastify.get('/', async (request, reply) => {
    const { radioId } = request.user
    const programs = await prisma.program.findMany({
      where: { radioId: radioId!, isActive: true },
      include: { schedules: true },
      orderBy: { createdAt: 'desc' },
    })
    return reply.send({ data: programs })
  })

  // ── POST /programs ───────────────────────────────────────────────────────
  fastify.post('/', async (request, reply) => {
    const { radioId } = request.user
    const result = programSchema.safeParse(request.body)
    if (!result.success) {
      return reply.status(400).send({ error: result.error.errors[0].message })
    }

    const program = await prisma.program.create({
      data: { ...result.data, radioId: radioId! },
      include: { schedules: true },
    })

    return reply.status(201).send(program)
  })

  // ── POST /programs/:id/schedules ─────────────────────────────────────────
  fastify.post('/:id/schedules', async (request, reply) => {
    const { id } = request.params as { id: string }
    const { radioId } = request.user

    const program = await prisma.program.findFirst({
      where: { id, radioId: radioId! },
    })
    if (!program) return reply.status(404).send({ error: 'Programa não encontrado.' })

    const result = scheduleSchema.safeParse(request.body)
    if (!result.success) {
      return reply.status(400).send({ error: result.error.errors[0].message })
    }

    const schedule = await prisma.programSchedule.create({
      data: { ...result.data, programId: id },
    })

    return reply.status(201).send(schedule)
  })

  // ── DELETE /programs/:id ─────────────────────────────────────────────────
  fastify.delete('/:id', async (request, reply) => {
    const { id } = request.params as { id: string }
    const { radioId } = request.user

    const program = await prisma.program.findFirst({
      where: { id, radioId: radioId! },
    })
    if (!program) return reply.status(404).send({ error: 'Programa não encontrado.' })

    await prisma.program.update({ where: { id }, data: { isActive: false } })
    return reply.send({ message: 'Programa removido.' })
  })

  // ── GET /programs/agenda/today ───────────────────────────────────────────
  // Returns today's programs sorted by time (for the dashboard)
  fastify.get('/agenda/today', async (request, reply) => {
    const { radioId } = request.user
    const dayOfWeek = new Date().getDay()

    const programs = await prisma.program.findMany({
      where: {
        radioId: radioId!,
        isActive: true,
        schedules: { some: { dayOfWeek } },
      },
      include: {
        schedules: { where: { dayOfWeek } },
      },
    })

    // Sort by start time
    programs.sort((a, b) => {
      const timeA = a.schedules[0]?.startTime || '00:00'
      const timeB = b.schedules[0]?.startTime || '00:00'
      return timeA.localeCompare(timeB)
    })

    return reply.send({ data: programs })
  })
}
