import { FastifyPluginAsync } from 'fastify'
import path from 'path'
import fs from 'fs'
import { prisma } from '../utils/prisma'
import { authenticate } from '../middleware/auth'
import { AIService } from '../services/ai'
import { checkStorageLimit } from '../middleware/limits'
import { saveValidatedUpload, UploadRejected } from '../utils/upload'

const UPLOAD_DIR = process.env.LOCAL_STORAGE_PATH || './uploads/tracks'

// Ensure upload directory exists
if (!fs.existsSync(UPLOAD_DIR)) {
  fs.mkdirSync(UPLOAD_DIR, { recursive: true })
}


export const trackRoutes: FastifyPluginAsync = async (fastify) => {
  fastify.addHook('preHandler', authenticate)

  // ── GET /tracks ──────────────────────────────────────────────────────────
  fastify.get('/', async (request, reply) => {
    const { radioId } = request.user
    const { search, genre, page = '1', limit = '50' } = request.query as {
      search?: string
      genre?: string
      page?: string
      limit?: string
    }

    const pageNum = parseInt(page)
    const limitNum = Math.min(parseInt(limit), 200)
    const skip = (pageNum - 1) * limitNum

    const where = {
      radioId: radioId!,
      isActive: true,
      ...(search && {
        // SQLite's LIKE is already case-insensitive for ASCII; `mode: 'insensitive'`
        // is Postgres-only and throws on SQLite. Re-add it when migrating to Postgres.
        OR: [
          { title: { contains: search } },
          { artist: { contains: search } },
          { album: { contains: search } },
        ],
      }),
      ...(genre && { genre }),
    }

    const [tracks, total] = await Promise.all([
      prisma.track.findMany({
        where,
        orderBy: { createdAt: 'desc' },
        skip,
        take: limitNum,
      }),
      prisma.track.count({ where }),
    ])

    return reply.send({
      data: tracks.map(t => ({ ...t, tags: t.tags ? t.tags.split(',') : [] })),
      pagination: {
        page: pageNum,
        limit: limitNum,
        total,
        totalPages: Math.ceil(total / limitNum),
      },
    })
  })

  // ── POST /tracks/upload ──────────────────────────────────────────────────
  fastify.post('/upload', { preHandler: [checkStorageLimit] }, async (request, reply) => {
    const { radioId } = request.user
    if (!radioId) {
      return reply.status(400).send({ error: 'Rádio não identificada.' })
    }

    const data = await request.file()
    if (!data) {
      return reply.status(400).send({ error: 'Nenhum arquivo enviado.' })
    }

    let saved
    try {
      saved = await saveValidatedUpload(data, 'audio', UPLOAD_DIR, radioId)
    } catch (err) {
      if (err instanceof UploadRejected) return reply.status(400).send({ error: err.userMessage })
      throw err
    }
    const uniqueName = saved.fileName

    // Extract title/artist from filename (basic parsing)
    const nameWithoutExt = path.basename(data.filename, path.extname(data.filename)).slice(0, 200)
    const parts = nameWithoutExt.split(' - ')
    const artist = parts.length > 1 ? parts[0].trim() : 'Artista Desconhecido'
    const title = parts.length > 1 ? parts[1].trim() : nameWithoutExt.trim()

    // TODO: Use ffprobe to extract real metadata and BPM
    // For now, create with basic info from filename
    const track = await prisma.track.create({
      data: {
        radioId,
        title,
        artist,
        fileUrl: `/uploads/tracks/${uniqueName}`,
        mimeType: saved.mime,
        fileSizeBytes: saved.sizeBytes,
        duration: 0, // Will be updated after ffprobe analysis
      },
    })

    // Classifica metadados com IA em segundo plano (OpenAI GPT-4o)
    AIService.classifyTrackMetadata(track.id).catch((e) => {
      console.error('Falha na autoclassificação de faixa com IA:', e.message)
    })

    return reply.status(201).send({
      message: 'Música enviada com sucesso!',
      track: {
        ...track,
        tags: []
      },
    })
  })

  // ── GET /tracks/:id ──────────────────────────────────────────────────────
  fastify.get('/:id', async (request, reply) => {
    const { id } = request.params as { id: string }
    const { radioId } = request.user

    const track = await prisma.track.findFirst({
      where: { id, radioId: radioId! },
    })

    if (!track) {
      return reply.status(404).send({ error: 'Música não encontrada.' })
    }

    return reply.send({
      ...track,
      tags: track.tags ? track.tags.split(',') : []
    })
  })

  // ── PATCH /tracks/:id ────────────────────────────────────────────────────
  fastify.patch('/:id', async (request, reply) => {
    const { id } = request.params as { id: string }
    const { radioId } = request.user

    const existing = await prisma.track.findFirst({
      where: { id, radioId: radioId! },
    })

    if (!existing) {
      return reply.status(404).send({ error: 'Música não encontrada.' })
    }

    const { title, artist, album, genre, year, tags } = request.body as {
      title?: string
      artist?: string
      album?: string
      genre?: string
      year?: number
      tags?: string[]
    }

    const track = await prisma.track.update({
      where: { id },
      data: {
        title,
        artist,
        album,
        genre,
        year,
        tags: tags ? tags.join(',') : undefined
      },
    })

    return reply.send({
      ...track,
      tags: track.tags ? track.tags.split(',') : []
    })
  })

  // ── DELETE /tracks/:id ───────────────────────────────────────────────────
  fastify.delete('/:id', async (request, reply) => {
    const { id } = request.params as { id: string }
    const { radioId } = request.user

    const existing = await prisma.track.findFirst({
      where: { id, radioId: radioId! },
    })

    if (!existing) {
      return reply.status(404).send({ error: 'Música não encontrada.' })
    }

    await prisma.track.update({
      where: { id },
      data: { isActive: false },
    })

    return reply.send({ message: 'Música removida com sucesso.' })
  })

  // ── POST /tracks/:id/play ─────────────────────────────────────────────────
  fastify.post('/:id/play', async (request, reply) => {
    const { id } = request.params as { id: string }
    const { radioId } = request.user

    const res = await prisma.track.updateMany({
      where: { id, radioId: radioId! },
      data: { playCount: { increment: 1 } },
    })
    if (res.count === 0) {
      return reply.status(404).send({ error: 'Música não encontrada.' })
    }
    await prisma.playHistory.create({
      data: { radioId: radioId!, trackId: id },
    })

    return reply.send({ success: true })
  })
}
