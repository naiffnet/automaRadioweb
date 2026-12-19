import fs from 'fs'
import path from 'path'
import { prisma } from '../utils/prisma'

const VOICES_DIR = path.join(process.cwd(), 'uploads/ai_voices')
if (!fs.existsSync(VOICES_DIR)) {
  fs.mkdirSync(VOICES_DIR, { recursive: true })
}

export const AIService = {
  /**
   * Generates a script for the radio host using OpenAI GPT-4o
   */
  generateScript: async (promptType: string, customVibe?: string): Promise<string> => {
    const openaiKey = process.env.OPENAI_API_KEY

    let systemPrompt = 'Você é um locutor de rádio FM dinâmico, alegre e profissional. Escreva um texto de fala curto (30 a 50 palavras) no estilo de rádio brasileira.'
    let userPrompt = ''

    switch (promptType) {
      case 'weather':
        userPrompt = 'Gere uma fala anunciando clima ensolarado hoje com temperatura de 26°C e pancadas de chuva à noite.'
        break
      case 'traffic':
        userPrompt = 'Gere uma fala alertando sobre trânsito lento na Avenida Central devido a obras na pista.'
        break
      case 'news':
        userPrompt = 'Gere uma fala anunciando notícias rápidas locais sobre o festival de música no parque no próximo sábado.'
        break
      case 'joke':
        userPrompt = 'Conte uma piada rápida e limpa de tiozão no estilo de locutor de rádio humorístico.'
        break
      default:
        userPrompt = `Gere uma fala curta com base no seguinte tema: ${promptType}`
    }

    if (customVibe) {
      systemPrompt += ` A vibe da rádio é: ${customVibe}.`
    }

    if (openaiKey) {
      try {
        const response = await fetch('https://api.openai.com/v1/chat/completions', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${openaiKey}`,
          },
          body: JSON.stringify({
            model: 'gpt-4o',
            messages: [
              { role: 'system', content: systemPrompt },
              { role: 'user', content: userPrompt }
            ],
            max_tokens: 150,
          }),
        })

        if (response.ok) {
          const data = (await response.json()) as any
          return data.choices?.[0]?.message?.content?.trim() || ''
        }
      } catch (err: any) {
        console.error('Error connecting to OpenAI for script:', err.message)
      }
    }

    // Fallback simulation
    const mockScripts: Record<string, string> = {
      weather: "🎙️ Fala galera! E a temperatura está subindo! Teremos um dia ensolarado com máximas de 26°C, mas fique ligado: pancadas de chuva no final da tarde podem aparecer. Não esqueça o guarda-chuva e continue curtindo a melhor programação!",
      traffic: "🚨 Alerta no trânsito! Motoristas que passam pela Avenida Central, redobrem a atenção! Trânsito lento devido a obras na pista principal. Se puder, use caminhos alternativos e evite atrasos!",
      news: "🎉 É festa na cidade! O festival de música no parque municipal acontece neste sábado com atrações locais incríveis e entrada franca. Reúna a família e venha curtir boa música ao ar livre!",
      joke: "📻 Piada do dia! Vocês sabem por que o rádio foi preso? ... Porque ele cometeu uma infração de ondas eletromagnéticas! Hahaha! Fique na sintonia!"
    }

    return mockScripts[promptType] || `🎙️ Alô ouvintes! Seguindo nossa programação especial com muita energia positiva e música de qualidade. Participe no WhatsApp!`
  },

  /**
   * Generates a voice-over file using ElevenLabs TTS
   */
  generateSpeech: async (text: string, voiceId?: string): Promise<{ audioUrl: string; simulated: boolean }> => {
    const elevenlabsKey = process.env.ELEVENLABS_API_KEY
    const activeVoice = voiceId || '21m00Tcm4TlvDq8ikWAM' // Default voice ID (Rachel)

    const uniqueName = `voice-${Date.now()}.mp3`
    const filePath = path.join(VOICES_DIR, uniqueName)

    if (elevenlabsKey) {
      try {
        const response = await fetch(`https://api.elevenlabs.io/v1/text-to-speech/${activeVoice}`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'xi-api-key': elevenlabsKey,
          },
          body: JSON.stringify({
            text,
            model_id: 'eleven_monolingual_v1',
            voice_settings: { stability: 0.75, similarity_boost: 0.75 },
          }),
        })

        if (response.ok) {
          const buffer = Buffer.from(await response.arrayBuffer())
          fs.writeFileSync(filePath, buffer)
          return { audioUrl: `/uploads/ai_voices/${uniqueName}`, simulated: false }
        }
      } catch (err: any) {
        console.error('ElevenLabs API Error:', err.message)
      }
    }

    // Fallback simulation: Copy a tiny standard silent/sine mp3 file or create a basic dummy file
    // To make sure player doesn't crash on empty file, we write dummy header bytes
    const mockAudioHeader = Buffer.from([
      0x49, 0x44, 0x33, 0x03, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0xff, 0xfb, 0x90, 0x64, 0x00, 0x00
    ])
    fs.writeFileSync(filePath, mockAudioHeader)
    return { audioUrl: `/uploads/ai_voices/${uniqueName}`, simulated: true }
  },

  /**
   * AI-generated suggestion for next track based on currently playing song
   */
  suggestNextTrack: async (radioId: string, currentTrackId: string): Promise<any> => {
    const currentTrack = await prisma.track.findFirst({
      where: { id: currentTrackId, radioId },
    })
    
    if (!currentTrack) return null

    // Get candidate tracks (different than current track)
    const candidates = await prisma.track.findMany({
      where: {
        radioId,
        id: { not: currentTrackId },
        isActive: true,
      },
      take: 20,
    })

    if (candidates.length === 0) return null

    const openaiKey = process.env.OPENAI_API_KEY
    if (openaiKey) {
      try {
        const systemPrompt = 'Você é um DJ de rádio profissional e mixador de harmônicos. Escolha a melhor faixa para tocar na sequência baseada no tom (key), BPM e clima (genre/mood).'
        const userPrompt = `
          Música tocando agora:
          - Título: ${currentTrack.title}
          - Artista: ${currentTrack.artist}
          - Gênero: ${currentTrack.genre || 'Desconhecido'}
          - BPM: ${currentTrack.bpm || 'Desconhecido'}
          - Tom: ${currentTrack.key || 'Desconhecido'}

          Candidatas a próxima música:
          ${candidates.map((c, idx) => `${idx + 1}. ID: ${c.id} - ${c.title} por ${c.artist} (Gênero: ${c.genre}, BPM: ${c.bpm}, Tom: ${c.key})`).join('\n')}

          Responda estritamente com o ID da candidata mais compatível e uma frase curta explicando o motivo em português, no formato JSON: {"id": "ID_SELECIONADO", "reason": "Motivo aqui"}
        `

        const response = await fetch('https://api.openai.com/v1/chat/completions', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${openaiKey}`,
          },
          body: JSON.stringify({
            model: 'gpt-4o',
            messages: [
              { role: 'system', content: systemPrompt },
              { role: 'user', content: userPrompt }
            ],
            response_format: { type: 'json_object' },
            max_tokens: 150,
          }),
        })

        if (response.ok) {
          const data = (await response.json()) as any
          const result = JSON.parse(data.choices?.[0]?.message?.content || '{}')
          const suggestedTrack = candidates.find((c) => c.id === result.id)
          if (suggestedTrack) {
            return { track: suggestedTrack, reason: result.reason }
          }
        }
      } catch (err: any) {
        console.error('Error with OpenAI next track suggestion:', err.message)
      }
    }

    // Fallback simulation: Select candidate with closest BPM
    const targetBpm = currentTrack.bpm || 120
    candidates.sort((a, b) => {
      const diffA = Math.abs((a.bpm || 120) - targetBpm)
      const diffB = Math.abs((b.bpm || 120) - targetBpm)
      return diffA - diffB
    })

    const suggested = candidates[0]
    return {
      track: suggested,
      reason: `Faixa sugerida para manter a harmonia no andamento da programação (BPM aproximado de ${suggested.bpm || 120}).`,
    }
  },

  /**
   * Smart tag classification for track library using OpenAI
   */
  classifyTrackMetadata: async (trackId: string): Promise<any> => {
    const track = await prisma.track.findUnique({ where: { id: trackId } })
    if (!track) return null

    const openaiKey = process.env.OPENAI_API_KEY
    if (openaiKey) {
      try {
        const systemPrompt = 'Você é um catalogador de música. Classifique a faixa informada retornando gênero, tom musical (ex: Am, C, G#m), BPM aproximado, nível de energia (0.0 a 1.0) e humor (calm, energetic, romantic, dramatic, happy).'
        const userPrompt = `Classifique a música "${track.title}" do artista "${track.artist}". Retorne os dados em formato JSON estrito: {"genre": "...", "key": "...", "bpm": 120.0, "energy": 0.8, "mood": "..."}`

        const response = await fetch('https://api.openai.com/v1/chat/completions', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${openaiKey}`,
          },
          body: JSON.stringify({
            model: 'gpt-4o',
            messages: [
              { role: 'system', content: systemPrompt },
              { role: 'user', content: userPrompt }
            ],
            response_format: { type: 'json_object' },
            max_tokens: 150,
          }),
        })

        if (response.ok) {
          const data = (await response.json()) as any
          const classification = JSON.parse(data.choices?.[0]?.message?.content || '{}')

          const updated = await prisma.track.update({
            where: { id: trackId },
            data: {
              genre: classification.genre || track.genre,
              key: classification.key || track.key,
              bpm: classification.bpm || track.bpm,
              energy: classification.energy || track.energy,
              mood: classification.mood || track.mood,
            },
          })

          return updated
        }
      } catch (err: any) {
        console.error('OpenAI classification failed:', err.message)
      }
    }

    // Fallback simulation
    const updated = await prisma.track.update({
      where: { id: trackId },
      data: {
        genre: track.genre || 'Pop',
        key: track.key || 'C',
        bpm: track.bpm || 128.0,
        energy: track.energy || 0.7,
        mood: track.mood || 'energetic',
      },
    })
    return updated
  },

  /**
   * Sentiment analysis for inbox messages
   */
  analyzeSentiment: async (text: string): Promise<'POSITIVE' | 'NEUTRAL' | 'NEGATIVE' | 'REQUEST'> => {
    const openaiKey = process.env.OPENAI_API_KEY
    if (openaiKey) {
      try {
        const systemPrompt = 'Analise a mensagem do ouvinte e classifique estritamente como POSITIVE, NEUTRAL, NEGATIVE ou REQUEST (se estiver pedindo música).'
        const userPrompt = `Mensagem: "${text}"`

        const response = await fetch('https://api.openai.com/v1/chat/completions', {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'Authorization': `Bearer ${openaiKey}`,
          },
          body: JSON.stringify({
            model: 'gpt-4o',
            messages: [
              { role: 'system', content: systemPrompt },
              { role: 'user', content: userPrompt }
            ],
            max_tokens: 10,
          }),
        })

        if (response.ok) {
          const data = (await response.json()) as any
          const result = data.choices?.[0]?.message?.content?.trim().toUpperCase()
          if (['POSITIVE', 'NEUTRAL', 'NEGATIVE', 'REQUEST'].includes(result)) {
            return result as any
          }
        }
      } catch (err) {}
    }

    // Fallback basic keyword rules
    const textLower = text.toLowerCase()
    if (textLower.includes('toca') || textLower.includes('pedido') || textLower.includes('musica')) {
      return 'REQUEST'
    }
    if (textLower.includes('adoro') || textLower.includes('lindo') || textLower.includes('parabens') || textLower.includes('melhor')) {
      return 'POSITIVE'
    }
    if (textLower.includes('ruim') || textLower.includes('chato') || textLower.includes('parou') || textLower.includes('lento')) {
      return 'NEGATIVE'
    }
    return 'NEUTRAL'
  },

  /**
   * Returns list of configured AI and TTS providers with their availability.
   */
  getProviders: async (): Promise<any> => {
    return {
      llm: {
        provider: process.env.OPENAI_API_KEY ? 'OpenAI GPT-4o' : 'Local Script Engine',
        isConfigured: !!process.env.OPENAI_API_KEY,
      },
      tts: [
        {
          id: 'elevenlabs',
          name: 'ElevenLabs Neural Cloud',
          isConfigured: !!process.env.ELEVENLABS_API_KEY,
          voices: ['Rachel', 'Adam', 'Domi', 'Bella'],
        },
        {
          id: 'edge_tts',
          name: 'Microsoft Edge Neural (pt-BR)',
          isConfigured: true,
          voices: ['pt-BR-FranciscaNeural', 'pt-BR-AntonioNeural', 'pt-BR-ThalitaNeural'],
        },
        {
          id: 'local_engine',
          name: 'Motor Local de Vinhetas',
          isConfigured: true,
          voices: ['Padrao'],
        },
      ],
    }
  },

  /**
   * Compiles and synthesizes a full news audio block for broadcast.
   */
  generateNewsBlock: async (stationName = 'RadioHub', voiceId?: string): Promise<any> => {
    const script = await AIService.generateScript('news', `Estilo jornalístico dinâmico da rádio ${stationName}`)
    const speech = await AIService.generateSpeech(script, voiceId)
    return {
      category: 'NEWS',
      title: 'Giro de Notícias da Hora',
      artist: stationName,
      script,
      audioUrl: speech.audioUrl,
      simulated: speech.simulated,
      cueInMs: 100,
      introMs: 1200,
      outroMs: 1800,
    }
  },

  /**
   * Compiles and synthesizes a full weather audio block for broadcast.
   */
  generateWeatherBlock: async (city = 'São Paulo', stationName = 'RadioHub', voiceId?: string): Promise<any> => {
    const script = await AIService.generateScript('weather', `Previsão do tempo para ${city} na rádio ${stationName}`)
    const speech = await AIService.generateSpeech(script, voiceId)
    return {
      category: 'WEATHER',
      title: `Previsão do Tempo - ${city}`,
      artist: stationName,
      script,
      audioUrl: speech.audioUrl,
      simulated: speech.simulated,
      cueInMs: 100,
      introMs: 1000,
      outroMs: 1500,
    }
  },
}

