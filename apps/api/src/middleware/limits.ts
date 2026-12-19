import { FastifyReply, FastifyRequest } from 'fastify'
import { prisma } from '../utils/prisma'

const LIMITS = {
  STARTER: {
    storageBytes: 50 * 1024 * 1024, // 50MB
    maxMembers: 2,
    planName: 'Starter'
  },
  PRO: {
    storageBytes: 5 * 1024 * 1024 * 1024, // 5GB
    maxMembers: 10,
    planName: 'Pro'
  },
  ENTERPRISE: {
    storageBytes: Infinity,
    maxMembers: Infinity,
    planName: 'Enterprise'
  }
}

export async function checkStorageLimit(request: FastifyRequest, reply: FastifyReply) {
  const { radioId } = request.user
  if (!radioId) {
    return reply.status(400).send({ error: 'Rádio não identificada.' })
  }

  const radio = await prisma.radio.findUnique({
    where: { id: radioId }
  })

  if (!radio) {
    return reply.status(404).send({ error: 'Rádio não encontrada.' })
  }

  const plan = (radio.plan as keyof typeof LIMITS) || 'STARTER'
  const config = LIMITS[plan]

  // Calculate current storage consumption (sum of track file sizes)
  const aggregate = await prisma.track.aggregate({
    where: { radioId },
    _sum: { fileSizeBytes: true }
  })
  
  const currentBytes = aggregate._sum.fileSizeBytes || 0

  if (currentBytes >= config.storageBytes) {
    return reply.status(403).send({
      error: 'Quota Exceeded',
      message: `Sua rádio atingiu o limite de armazenamento do plano ${config.planName} (${(config.storageBytes / (1024 * 1024)).toFixed(0)}MB). Faça o upgrade para continuar enviando músicas.`,
      limitBytes: config.storageBytes,
      currentBytes
    })
  }
}
