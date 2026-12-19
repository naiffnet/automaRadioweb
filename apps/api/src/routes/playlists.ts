import { FastifyPluginAsync } from 'fastify'
import { z } from 'zod'
import { prisma } from '../utils/prisma'
import { PlaylistCompiler } from '../services/playlist-compiler'
import { authenticate } from '../middleware/auth'

const createPlaylistSchema = z.object({
  name: z.string().min(1),
  rules: z.string().optional(),
})

const updateRulesSchema = z.object({
  rules: z.string(),
})

export const playlistRoutes: FastifyPluginAsync = async (fastify) => {
  fastify.addHook('preHandler', authenticate)

  /** Returns the playlist only if it belongs to the caller's station. */
  async function ownedPlaylist(id: string, radioId: string | undefined) {
    if (!radioId) return null
    return prisma.playlist.findFirst({ where: { id, radioId }, select: { id: true } })
  }

  // ── GET / ─────────────────────────────────────────────────────────────────
  fastify.get('/', async (request, reply) => {
    const { radioId } = request.user
    if (!radioId) {
      return reply.status(400).send({ error: 'Rádio não identificada.' })
    }

    const playlists = await prisma.playlist.findMany({
      where: { radioId },
      include: {
        _count: {
          select: { tracks: true }
        }
      }
    })

    return reply.send(playlists)
  })

  // ── POST / ────────────────────────────────────────────────────────────────
  fastify.post('/', async (request, reply) => {
    const { radioId } = request.user
    if (!radioId) {
      return reply.status(400).send({ error: 'Rádio não identificada.' })
    }

    const result = createPlaylistSchema.safeParse(request.body)
    if (!result.success) {
      return reply.status(400).send({ error: result.error.errors[0].message })
    }

    const playlist = await prisma.playlist.create({
      data: {
        radioId,
        name: result.data.name,
        rules: result.data.rules || null,
      }
    })

    return reply.send(playlist)
  })

  // ── GET /:id ──────────────────────────────────────────────────────────────
  fastify.get('/:id', async (request, reply) => {
    const { id } = request.params as { id: string }
    const playlist = await prisma.playlist.findFirst({
      where: { id, radioId: request.user.radioId ?? '__none__' },
      include: { tracks: { include: { track: true } } }
    })

    if (!playlist) {
      return reply.status(404).send({ error: 'Playlist não encontrada.' })
    }

    // Compile tracks dynamically if there are smart rules
    let tracks = playlist.tracks.map(pt => pt.track)
    if (playlist.rules) {
      try {
        tracks = await PlaylistCompiler.compileSmartPlaylist(playlist.id)
      } catch (err) {
        console.error('Failed to compile smart tracks:', err)
      }
    }

    return reply.send({
      ...playlist,
      compiledTracks: tracks,
    })
  })

  // ── PUT /:id/rules ────────────────────────────────────────────────────────
  fastify.put('/:id/rules', async (request, reply) => {
    const { id } = request.params as { id: string }
    if (!(await ownedPlaylist(id, request.user.radioId))) {
      return reply.status(404).send({ error: 'Playlist não encontrada.' })
    }
    const result = updateRulesSchema.safeParse(request.body)
    if (!result.success) {
      return reply.status(400).send({ error: result.error.errors[0].message })
    }

    // Verify parser
    try {
      JSON.parse(result.data.rules)
    } catch (e) {
      return reply.status(400).send({ error: 'Formato de regras JSON inválido.' })
    }

    const playlist = await prisma.playlist.update({
      where: { id },
      data: { rules: result.data.rules }
    })

    return reply.send(playlist)
  })

  // ── POST /:id/tracks ──────────────────────────────────────────────────────
  fastify.post('/:id/tracks', async (request, reply) => {
    const { id } = request.params as { id: string }
    const { trackId } = request.body as { trackId: string }

    if (!trackId) {
      return reply.status(400).send({ error: 'ID da faixa é obrigatório.' })
    }
    if (!(await ownedPlaylist(id, request.user.radioId))) {
      return reply.status(404).send({ error: 'Playlist não encontrada.' })
    }
    const track = await prisma.track.findFirst({ where: { id: trackId, radioId: request.user.radioId! }, select: { id: true } })
    if (!track) {
      return reply.status(404).send({ error: 'Faixa não encontrada.' })
    }

    // Get track count for position setting
    const count = await prisma.playlistTrack.count({
      where: { playlistId: id }
    })

    const playlistTrack = await prisma.playlistTrack.create({
      data: {
        playlistId: id,
        trackId,
        position: count + 1
      }
    })

    return reply.send(playlistTrack)
  })

  // ── DELETE /:id/tracks/:trackId ──────────────────────────────────────────
  fastify.delete('/:id/tracks/:trackId', async (request, reply) => {
    const { id, trackId } = request.params as { id: string; trackId: string }
    if (!(await ownedPlaylist(id, request.user.radioId))) {
      return reply.status(404).send({ error: 'Playlist não encontrada.' })
    }

    await prisma.playlistTrack.deleteMany({
      where: {
        playlistId: id,
        trackId
      }
    })

    return reply.send({ success: true })
  })

  // ── DELETE /:id ───────────────────────────────────────────────────────────
  fastify.delete('/:id', async (request, reply) => {
    const { id } = request.params as { id: string }

    const res = await prisma.playlist.deleteMany({
      where: { id, radioId: request.user.radioId ?? '__none__' }
    })
    if (res.count === 0) {
      return reply.status(404).send({ error: 'Playlist não encontrada.' })
    }

    return reply.send({ success: true })
  })
}
