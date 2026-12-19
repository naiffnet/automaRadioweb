/**
 * Seed script — populates the database with demo data for development
 * Run with: npm run db:seed
 */

import { PrismaClient } from '@prisma/client'
import bcrypt from 'bcryptjs'

const prisma = new PrismaClient()

async function main() {
  console.log('🌱 Seeding database...')

  // Clean up existing data
  await prisma.playHistory.deleteMany()
  await prisma.listenerSession.deleteMany()
  await prisma.programSchedule.deleteMany()
  await prisma.program.deleteMany()
  await prisma.adSpot.deleteMany()
  await prisma.advertiser.deleteMany()
  await prisma.playlistTrack.deleteMany()
  await prisma.playlist.deleteMany()
  await prisma.track.deleteMany()
  await prisma.message.deleteMany()
  await prisma.refreshToken.deleteMany()
  await prisma.radioMember.deleteMany()
  await prisma.radio.deleteMany()
  await prisma.user.deleteMany()

  // ─── Create demo user ────────────────────────────────────────────────────
  const hashedPassword = await bcrypt.hash('radiohub123', 12)

  const user = await prisma.user.create({
    data: {
      name: 'Admin RadioHub',
      email: 'admin@radiohub.com',
      password: hashedPassword,
      role: 'ADMIN',
    },
  })

  console.log('✅ Created user:', user.email)

  // ─── Create demo radio ───────────────────────────────────────────────────
  const radio = await prisma.radio.create({
    data: {
      name: 'Rádio Flash FM',
      slug: 'flash-fm',
      description: 'A melhor rádio web do Brasil!',
      plan: 'PRO',
      streamHost: 'stream.flashfm.com.br',
      streamPort: 8000,
      streamMount: '/live',
      streamBitrate: 128,
    },
  })

  console.log('✅ Created radio:', radio.name)

  // ─── Link user to radio ──────────────────────────────────────────────────
  await prisma.radioMember.create({
    data: {
      userId: user.id,
      radioId: radio.id,
      role: 'OWNER',
    },
  })

  // ─── Create demo tracks ──────────────────────────────────────────────────
  const tracks = await Promise.all([
    prisma.track.create({
      data: {
        radioId: radio.id,
        title: 'Blinding Lights',
        artist: 'The Weeknd',
        album: 'After Hours',
        genre: 'Pop',
        duration: 200,
        bpm: 171,
        energy: 0.73,
        mood: 'energetic',
        fileUrl: '/uploads/demo/blinding-lights.mp3',
        playCount: 47,
        year: 2019,
        tags: 'pop,synthwave,top40',
      },
    }),
    prisma.track.create({
      data: {
        radioId: radio.id,
        title: 'Flowers',
        artist: 'Miley Cyrus',
        album: 'Endless Summer Vacation',
        genre: 'Pop',
        duration: 200,
        bpm: 118,
        energy: 0.67,
        mood: 'happy',
        fileUrl: '/uploads/demo/flowers.mp3',
        playCount: 38,
        year: 2023,
        tags: 'pop,empowerment,top40',
      },
    }),
    prisma.track.create({
      data: {
        radioId: radio.id,
        title: 'Levitating',
        artist: 'Dua Lipa',
        album: 'Future Nostalgia',
        genre: 'Pop',
        duration: 203,
        bpm: 103,
        energy: 0.82,
        mood: 'energetic',
        fileUrl: '/uploads/demo/levitating.mp3',
        playCount: 65,
        year: 2020,
        tags: 'pop,dance,disco',
      },
    }),
    prisma.track.create({
      data: {
        radioId: radio.id,
        title: 'Easy On Me',
        artist: 'Adele',
        album: '30',
        genre: 'Soul',
        duration: 224,
        bpm: 80,
        energy: 0.24,
        mood: 'calm',
        fileUrl: '/uploads/demo/easy-on-me.mp3',
        playCount: 29,
        year: 2021,
        tags: 'soul,ballad,top40',
      },
    }),
    prisma.track.create({
      data: {
        radioId: radio.id,
        title: 'Shape of You',
        artist: 'Ed Sheeran',
        album: 'Divide',
        genre: 'Pop',
        duration: 234,
        bpm: 96,
        energy: 0.65,
        mood: 'happy',
        fileUrl: '/uploads/demo/shape-of-you.mp3',
        playCount: 82,
        year: 2017,
        tags: 'pop,tropical-house',
      },
    }),
  ])

  console.log(`✅ Created ${tracks.length} demo tracks`)

  // ─── Create demo programs ────────────────────────────────────────────────
  const programs = await Promise.all([
    prisma.program.create({
      data: {
        radioId: radio.id,
        title: 'Manhã Animada',
        host: 'Carlos Silva',
        category: 'Morning Show',
        description: 'Acorde bem-disposto com as melhores músicas da manhã!',
        schedules: {
          create: [
            { dayOfWeek: 1, startTime: '06:00', durationMin: 180, isRecurrent: true },
            { dayOfWeek: 2, startTime: '06:00', durationMin: 180, isRecurrent: true },
            { dayOfWeek: 3, startTime: '06:00', durationMin: 180, isRecurrent: true },
            { dayOfWeek: 4, startTime: '06:00', durationMin: 180, isRecurrent: true },
            { dayOfWeek: 5, startTime: '06:00', durationMin: 180, isRecurrent: true },
          ],
        },
      },
    }),
    prisma.program.create({
      data: {
        radioId: radio.id,
        title: 'Flash do Meio-Dia',
        host: 'Ana Oliveira',
        category: 'Notícias',
        description: 'As principais notícias do dia no horário do almoço.',
        schedules: {
          create: [
            { dayOfWeek: 1, startTime: '12:00', durationMin: 60 },
            { dayOfWeek: 2, startTime: '12:00', durationMin: 60 },
            { dayOfWeek: 3, startTime: '12:00', durationMin: 60 },
            { dayOfWeek: 4, startTime: '12:00', durationMin: 60 },
            { dayOfWeek: 5, startTime: '12:00', durationMin: 60 },
          ],
        },
      },
    }),
    prisma.program.create({
      data: {
        radioId: radio.id,
        title: 'Tarde Especial',
        host: 'Roberto Santos',
        category: 'Music',
        description: 'Os maiores hits da tarde com seus pedidos especiais.',
        schedules: {
          create: [
            { dayOfWeek: 1, startTime: '14:00', durationMin: 180 },
            { dayOfWeek: 2, startTime: '14:00', durationMin: 180 },
          ],
        },
      },
    }),
  ])

  console.log(`✅ Created ${programs.length} demo programs`)

  // ─── Create demo advertiser and spots ────────────────────────────────────
  const advertiser = await prisma.advertiser.create({
    data: {
      radioId: radio.id,
      name: 'Supermercado Bom Preço',
      cnpj: '12.345.678/0001-90',
      email: 'marketing@bompreco.com.br',
      phone: '(11) 3333-4444',
    },
  })

  await prisma.adSpot.create({
    data: {
      radioId: radio.id,
      advertiserId: advertiser.id,
      name: 'Promoção de Inverno',
      audioUrl: '/uploads/demo/spot-bompreco.mp3',
      durationSec: 30,
      timesPerHour: 2,
      isActive: true,
      totalPlays: 42,
      completedPlays: 38,
    },
  })

  console.log('✅ Created demo advertiser and ad spot')

  // ─── Create demo listener sessions ───────────────────────────────────────
  const now = new Date()
  for (let i = 0; i < 15; i++) {
    const hoursAgo = Math.random() * 24
    const connectedAt = new Date(now.getTime() - hoursAgo * 60 * 60 * 1000)
    const durationSec = Math.floor(Math.random() * 3600) + 60

    await prisma.listenerSession.create({
      data: {
        radioId: radio.id,
        sessionId: `demo-session-${i}`,
        country: 'BR',
        city: ['São Paulo', 'Rio de Janeiro', 'Belo Horizonte', 'Curitiba', 'Recife'][i % 5],
        device: ['mobile', 'desktop', 'mobile', 'tablet'][i % 4],
        connectedAt,
        disconnectedAt: new Date(connectedAt.getTime() + durationSec * 1000),
        durationSec,
      },
    })
  }

  // 3 currently active listeners
  for (let i = 0; i < 3; i++) {
    await prisma.listenerSession.create({
      data: {
        radioId: radio.id,
        sessionId: `live-session-${i}`,
        country: 'BR',
        city: ['São Paulo', 'Brasília', 'Fortaleza'][i],
        device: 'mobile',
        connectedAt: new Date(now.getTime() - Math.random() * 30 * 60 * 1000),
      },
    })
  }

  console.log('✅ Created demo listener sessions')

  // ─── Create demo play history ─────────────────────────────────────────────
  for (const track of tracks) {
    for (let i = 0; i < track.playCount; i++) {
      const hoursAgo = Math.random() * 72
      await prisma.playHistory.create({
        data: {
          radioId: radio.id,
          trackId: track.id,
          playedAt: new Date(now.getTime() - hoursAgo * 60 * 60 * 1000),
          durationSec: track.duration,
          source: ['manual', 'playlist', 'ai-suggestion'][Math.floor(Math.random() * 3)],
        },
      })
    }
  }

  console.log('✅ Created demo play history')

  // ─── Create demo messages ─────────────────────────────────────────────────
  await Promise.all([
    prisma.message.create({
      data: {
        radioId: radio.id,
        channel: 'whatsapp',
        from: '+5511999991234',
        fromName: 'João Listener',
        content: 'Toca Shape of You do Ed Sheeran pra mim!',
        type: 'MUSIC_REQUEST',
        trackRequest: 'Shape of You - Ed Sheeran',
      },
    }),
    prisma.message.create({
      data: {
        radioId: radio.id,
        channel: 'webchat',
        from: 'user-abc123',
        fromName: 'Maria Santos',
        content: 'Boa tarde! Adoro a programação de vocês!',
        type: 'SHOUTOUT',
      },
    }),
    prisma.message.create({
      data: {
        radioId: radio.id,
        channel: 'whatsapp',
        from: '+5521988887777',
        fromName: 'Pedro Alves',
        content: 'Parabéns ao Carlos Silva pelo programa da manhã!',
        type: 'GENERAL',
      },
    }),
  ])

  console.log('✅ Created demo messages')

  console.log('\n🎉 Seed completed successfully!')
  console.log('\n📋 Demo credentials:')
  console.log('   Email: admin@radiohub.com')
  console.log('   Password: radiohub123')
  console.log(`   Radio: ${radio.name} (/${radio.slug})`)
}

main()
  .then(async () => {
    await prisma.$disconnect()
  })
  .catch(async (e) => {
    console.error('❌ Seed failed:', e)
    await prisma.$disconnect()
    process.exit(1)
  })
