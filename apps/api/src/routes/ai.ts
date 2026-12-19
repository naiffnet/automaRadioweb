import { FastifyPluginAsync } from 'fastify'
import { z } from 'zod'
import { AIService } from '../services/ai'
import { authenticate } from '../middleware/auth'
import { prisma } from '../utils/prisma'

const scriptSchema = z.object({
  promptType: z.string(),
  customVibe: z.string().optional(),
})

const speechSchema = z.object({
  text: z.string().min(2),
  voiceId: z.string().optional(),
})

const suggestionSchema = z.object({
  currentTrackId: z.string(),
})

export const aiRoutes: FastifyPluginAsync = async (fastify) => {
  fastify.addHook('preHandler', authenticate)

  // ── POST /script ──────────────────────────────────────────────────────────
  fastify.post('/script', async (request, reply) => {
    const result = scriptSchema.safeParse(request.body)
    if (!result.success) {
      return reply.status(400).send({ error: result.error.errors[0].message })
    }
    const { promptType, customVibe } = result.data
    const script = await AIService.generateScript(promptType, customVibe)
    return reply.send({ script })
  })

  // ── POST /generate-speech ─────────────────────────────────────────────────
  fastify.post('/generate-speech', async (request, reply) => {
    const result = speechSchema.safeParse(request.body)
    if (!result.success) {
      return reply.status(400).send({ error: result.error.errors[0].message })
    }
    const { text, voiceId } = result.data
    const speech = await AIService.generateSpeech(text, voiceId)
    return reply.send(speech)
  })

  // ── POST /suggest-track ───────────────────────────────────────────────────
  fastify.post('/suggest-track', async (request, reply) => {
    const { radioId } = request.user
    if (!radioId) {
      return reply.status(400).send({ error: 'Rádio não identificada.' })
    }
    const result = suggestionSchema.safeParse(request.body)
    if (!result.success) {
      return reply.status(400).send({ error: result.error.errors[0].message })
    }
    const suggestion = await AIService.suggestNextTrack(radioId, result.data.currentTrackId)
    if (!suggestion) {
      return reply.status(404).send({ error: 'Não há faixas candidatas para sugestão.' })
    }
    return reply.send(suggestion)
  })

  // ── POST /classify-track/:id ─────────────────────────────────────────────
  fastify.post('/classify-track/:id', async (request, reply) => {
    const { id } = request.params as { id: string }
    const owned = await prisma.track.findFirst({
      where: { id, radioId: request.user.radioId ?? '__none__' },
      select: { id: true },
    })
    if (!owned) {
      return reply.status(404).send({ error: 'Faixa não encontrada.' })
    }
    const updatedTrack = await AIService.classifyTrackMetadata(id)
    if (!updatedTrack) {
      return reply.status(404).send({ error: 'Faixa não encontrada.' })
    }
    return reply.send({ data: updatedTrack })
  })

  // ── GET /providers ───────────────────────────────────────────────────────
  fastify.get('/providers', async (request, reply) => {
    const providers = await AIService.getProviders()
    return reply.send(providers)
  })

  // ── POST /generate-news-block ────────────────────────────────────────────
  fastify.post('/generate-news-block', async (request, reply) => {
    const body = (request.body as any) || {}
    const stationName = body.stationName || 'RadioHub'
    const voiceId = body.voiceId
    const block = await AIService.generateNewsBlock(stationName, voiceId)
    return reply.send(block)
  })

  // ── POST /generate-weather-block ─────────────────────────────────────────
  fastify.post('/generate-weather-block', async (request, reply) => {
    const body = (request.body as any) || {}
    const city = body.city || 'São Paulo'
    const stationName = body.stationName || 'RadioHub'
    const voiceId = body.voiceId
    const block = await AIService.generateWeatherBlock(city, stationName, voiceId)
    return reply.send(block)
  })
}

