import assert from 'node:assert/strict'
import { generateDailyLog, GeneratorClock, GeneratorTrack } from '../services/log-generator'

function run() {
  console.log('\n📅 Starting Daily Log Generator Spec Suite (P3-5)...\n')

  const tracks: GeneratorTrack[] = []
  for (let i = 0; i < 60; i++) {
    tracks.push({
      id: `trk-${i}`,
      title: `Song ${i}`,
      artist: `Artist ${i}`,
      category: 'MUSIC',
      genre: i % 2 === 0 ? 'POP' : 'ROCK',
      duration: 200,
      fileUrl: `/uploads/song-${i}.mp3`,
    })
  }
  for (let j = 0; j < 6; j++) {
    tracks.push({
      id: `jng-${j}`,
      title: `Jingle ${j}`,
      artist: 'Station',
      category: 'JINGLE',
      duration: 10,
      fileUrl: `/uploads/jingle-${j}.mp3`,
    })
  }

  const clock: GeneratorClock = {
    id: 'clk-1',
    name: 'Main Clock',
    durationMin: 60,
    slots: [
      { minuteOffset: 0, durationSec: 10, category: 'JINGLE', isExactTiming: true },
      { minuteOffset: 1, durationSec: 200, category: 'MUSIC' },
      { minuteOffset: 5, durationSec: 200, category: 'MUSIC' },
      { minuteOffset: 10, durationSec: 200, category: 'MUSIC' },
      { minuteOffset: 20, durationSec: 200, category: 'MUSIC' },
      { minuteOffset: 30, durationSec: 200, category: 'MUSIC' },
      { minuteOffset: 45, durationSec: 200, category: 'MUSIC' },
    ],
  }

  const log = generateDailyLog({
    radioId: 'rad-test',
    date: '2026-12-14',
    clocks: [clock],
    tracks,
    separation: { artistSeparationMin: 60, titleSeparationMin: 180 },
    seed: 1234,
  })

  assert.equal(log.items.length, 24 * 7, 'Should generate 7 slots per hour for 24h')
  assert.equal(log.items[0].isExactTiming, true, 'First slot should be exact timing')
  assert.equal(log.items[0].timingMode, 'hard', 'Exact timing slot should map to hard timing')

  // Verify artist & title separation across all 24 hours
  const lastArtist = new Map<string, number>()
  const lastTitle = new Map<string, number>()
  for (const item of log.items) {
    if (item.category !== 'MUSIC') continue
    const prevA = lastArtist.get(item.artist)
    if (prevA !== undefined) {
      assert.ok(
        item.scheduledTimeSec - prevA >= 60 * 60,
        `Artist separation violated for ${item.artist}: ${item.scheduledTimeSec - prevA}s`
      )
    }
    const prevT = lastTitle.get(item.title)
    if (prevT !== undefined) {
      assert.ok(
        item.scheduledTimeSec - prevT >= 180 * 60,
        `Title separation violated for ${item.title}: ${item.scheduledTimeSec - prevT}s`
      )
    }
    lastArtist.set(item.artist, item.scheduledTimeSec)
    lastTitle.set(item.title, item.scheduledTimeSec)
  }

  console.log(' ✅ PASS: 24h log generated from clocks without violating artist/title separation')
  console.log('\n🏁 Daily Log Generator Summary: 1 passed, 0 failed.\n')
}

run()
