import { FastifyRequest, FastifyReply } from 'fastify'

export async function authenticate(
  request: FastifyRequest,
  reply: FastifyReply
) {
  // Bypass auth if route is marked with skipAuth
  const skipAuth = (request.routeOptions?.config as any)?.skipAuth || (request.context as any)?.config?.skipAuth
  if (skipAuth) {
    return
  }

  try {
    await request.jwtVerify()
    if (request.user.typ !== 'access') {
      return reply.status(401).send({
        error: 'Unauthorized',
        message: 'Token de tipo inválido. Token de acesso requerido.',
        statusCode: 401,
      })
    }
  } catch (err) {
    reply.status(401).send({
      error: 'Unauthorized',
      message: 'Token inválido ou expirado. Faça login novamente.',
      statusCode: 401,
    })
  }
}

export interface JWTPayload {
  userId: string
  email?: string
  role?: string
  radioId?: string
  typ?: string
}

declare module '@fastify/jwt' {
  interface FastifyJWT {
    payload: JWTPayload
    user: JWTPayload
  }
}
