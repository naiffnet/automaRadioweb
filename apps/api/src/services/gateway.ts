/**
 * Realtime Playout Gateway for Web Studio & Playout Agents.
 * Standardizes bi-directional WebSocket communication for:
 * - Telemetry: VU Meter levels (10 Hz), Now Playing, Playback State
 * - Remote Control: Play, Pause, Seek, Volume, Ducking, Cartridge triggers
 */

import type { WebSocket } from 'ws'

export type ClientRole = 'OPERATOR' | 'STUDIO' | 'AGENT' | 'LISTENER'

/** Who may send what: commands come from the studio, events come from the agent. */
const CAN_SEND_COMMANDS: ReadonlySet<ClientRole> = new Set(['OPERATOR', 'STUDIO'])
const CAN_SEND_EVENTS: ReadonlySet<ClientRole> = new Set(['AGENT'])
const MAX_MESSAGE_BYTES = 64 * 1024

export interface ClientConnection {
  id: string
  radioId: string
  userId?: string
  role: ClientRole
  ws: WebSocket
  isAlive: boolean
}

export class RealtimeGateway {
  private static instance: RealtimeGateway
  private clients: Map<string, ClientConnection> = new Map()
  private stationRooms: Map<string, Set<string>> = new Map() // radioId -> Set<clientId>
  private heartbeatInterval: NodeJS.Timeout | null = null

  private constructor() {
    this.startHeartbeat()
  }

  public static getInstance(): RealtimeGateway {
    if (!RealtimeGateway.instance) {
      RealtimeGateway.instance = new RealtimeGateway()
    }
    return RealtimeGateway.instance
  }

  /**
   * Registers a new WebSocket connection to a station room.
   */
  public registerClient(
    id: string,
    radioId: string,
    role: ClientRole,
    ws: WebSocket,
    userId?: string
  ): ClientConnection {
    const client: ClientConnection = {
      id,
      radioId,
      userId,
      role,
      ws,
      isAlive: true,
    }

    this.clients.set(id, client)

    if (!this.stationRooms.has(radioId)) {
      this.stationRooms.set(radioId, new Set())
    }
    this.stationRooms.get(radioId)!.add(id)

    ws.on('pong', () => {
      client.isAlive = true
    })

    ws.on('close', () => {
      this.removeClient(id)
    })

    ws.on('error', (err: any) => {
      console.error(`[Gateway] WebSocket error on client ${id}:`, err)
      this.removeClient(id)
    })

    // Send initial connection ACK
    this.sendToClient(client, {
      type: 'evt.system.connected',
      stationId: radioId,
      clientId: id,
      timestamp: new Date().toISOString(),
    })

    return client
  }

  public removeClient(id: string) {
    const client = this.clients.get(id)
    if (!client) return

    const room = this.stationRooms.get(client.radioId)
    if (room) {
      room.delete(id)
      if (room.size === 0) {
        this.stationRooms.delete(client.radioId)
      }
    }

    this.clients.delete(id)
  }

  /**
   * Broadcasts a message to all connected clients in a station room.
   * Can exclude a sender (e.g. echo prevention).
   */
  public broadcastToStation(radioId: string, payload: any, excludeClientId?: string) {
    const room = this.stationRooms.get(radioId)
    if (!room || room.size === 0) return

    const messageStr = typeof payload === 'string' ? payload : JSON.stringify(payload)

    for (const clientId of room) {
      if (excludeClientId && clientId === excludeClientId) continue
      const client = this.clients.get(clientId)
      if (client && client.ws.readyState === client.ws.OPEN) {
        client.ws.send(messageStr)
      }
    }
  }

  /**
   * Sends a typed payload to a specific client.
   */
  public sendToClient(client: ClientConnection, payload: any) {
    if (client.ws.readyState === client.ws.OPEN) {
      const messageStr = typeof payload === 'string' ? payload : JSON.stringify(payload)
      client.ws.send(messageStr)
    }
  }

  /**
   * Handles incoming message from a client or agent.
   */
  public handleMessage(client: ClientConnection, rawMessage: string) {
    if (rawMessage.length > MAX_MESSAGE_BYTES) return
    try {
      const parsed = JSON.parse(rawMessage)
      const msgType = typeof parsed?.type === 'string' ? parsed.type : ''

      // Commands (cmd.*) only from studio/operators; never from listeners or agents.
      if (msgType.startsWith('cmd.')) {
        if (!CAN_SEND_COMMANDS.has(client.role)) {
          this.sendToClient(client, { type: 'evt.system.error', code: 'FORBIDDEN', message: 'Role cannot send commands' })
          return
        }
        // Station is always the connection's station — never trust the payload.
        this.broadcastToStation(client.radioId, { ...parsed, stationId: client.radioId, issuedBy: client.userId }, client.id)
      }
      // Events/telemetry (evt.*) only from the station's playout agent.
      else if (msgType.startsWith('evt.')) {
        if (!CAN_SEND_EVENTS.has(client.role)) return
        this.broadcastToStation(client.radioId, { ...parsed, stationId: client.radioId }, client.id)
      }
      // Heartbeat ping
      else if (msgType === 'ping') {
        this.sendToClient(client, { type: 'pong', timestamp: new Date().toISOString() })
      }
    } catch (err) {
      console.error(`[Gateway] Error parsing message from client ${client.id}:`, err)
    }
  }

  /**
   * Ping/Pong liveness heartbeat
   */
  private startHeartbeat() {
    this.heartbeatInterval = setInterval(() => {
      for (const [id, client] of this.clients.entries()) {
        if (!client.isAlive) {
          try {
            client.ws.terminate()
          } catch {}
          this.removeClient(id)
          continue
        }

        client.isAlive = false
        if (client.ws.readyState === client.ws.OPEN) {
          try {
            client.ws.ping()
          } catch {}
        }
      }
    }, 30000)
  }

  public getStats() {
    let agents = 0
    let studios = 0
    let operators = 0
    let listeners = 0

    for (const client of this.clients.values()) {
      if (client.role === 'AGENT') agents++
      else if (client.role === 'STUDIO') studios++
      else if (client.role === 'OPERATOR') operators++
      else if (client.role === 'LISTENER') listeners++
    }

    return {
      totalClients: this.clients.size,
      totalRooms: this.stationRooms.size,
      agents,
      studios,
      operators,
      listeners,
    }
  }

  public shutdown() {
    if (this.heartbeatInterval) {
      clearInterval(this.heartbeatInterval)
      this.heartbeatInterval = null
    }
    for (const client of this.clients.values()) {
      try {
        client.ws.close()
      } catch {}
    }
    this.clients.clear()
    this.stationRooms.clear()
  }
}

