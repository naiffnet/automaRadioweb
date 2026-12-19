import fs from 'fs'
import path from 'path'
import crypto from 'crypto'
import type { MultipartFile } from '@fastify/multipart'

/**
 * Safe upload handling.
 *
 * The file type is decided by its MAGIC BYTES, never by the client's filename
 * or Content-Type. The stored extension is derived from the detected type, so
 * an `.html`/`.svg` payload can never be written (and later served) from the
 * public uploads directory.
 */

export type UploadKind = 'audio' | 'image'

interface Detected {
  ext: string
  mime: string
}

export function detectFileType(head: Buffer): Detected | null {
  const ascii = (start: number, len: number) => head.subarray(start, start + len).toString('latin1')

  // ── Audio ──
  if (ascii(0, 4) === 'fLaC') return { ext: '.flac', mime: 'audio/flac' }
  if (ascii(0, 4) === 'OggS') return { ext: '.ogg', mime: 'audio/ogg' }
  if (ascii(0, 4) === 'RIFF' && ascii(8, 4) === 'WAVE') return { ext: '.wav', mime: 'audio/wav' }
  if (ascii(0, 3) === 'ID3') return { ext: '.mp3', mime: 'audio/mpeg' }
  if (ascii(4, 4) === 'ftyp') return { ext: '.m4a', mime: 'audio/mp4' }
  if (head.length >= 2 && head[0] === 0xff) {
    if ((head[1] & 0xf6) === 0xf0) return { ext: '.aac', mime: 'audio/aac' } // ADTS
    if ((head[1] & 0xe0) === 0xe0) return { ext: '.mp3', mime: 'audio/mpeg' } // MPEG frame sync
  }

  // ── Images ──
  if (head.length >= 8 && head.subarray(0, 8).equals(Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]))) {
    return { ext: '.png', mime: 'image/png' }
  }
  if (head.length >= 3 && head[0] === 0xff && head[1] === 0xd8 && head[2] === 0xff) {
    return { ext: '.jpg', mime: 'image/jpeg' }
  }
  if (ascii(0, 4) === 'RIFF' && ascii(8, 4) === 'WEBP') return { ext: '.webp', mime: 'image/webp' }
  if (ascii(0, 4) === 'GIF8') return { ext: '.gif', mime: 'image/gif' }

  return null
}

/** Public subfolders of /uploads and the only extensions they may serve. */
const PUBLIC_UPLOAD_DIRS = new Set(['tracks', 'ads', 'logos', 'ai_voices', 'demo'])
const PUBLIC_UPLOAD_EXTS = new Set(['.mp3', '.aac', '.m4a', '.ogg', '.flac', '.wav', '.png', '.jpg', '.jpeg', '.webp', '.gif'])

/**
 * Allowlist for the static `/uploads/` route: only media files inside the
 * known public subfolders. Anything else (root-level JSON, `emails/`,
 * `liquidsoap/`, `whatsapp_sent/`, dotfiles, `.part` temp files, HTML/SVG)
 * answers 404, even if a stray file ends up on disk.
 */
export function isPublicUploadPath(pathname: string): boolean {
  let decoded: string
  try {
    decoded = decodeURIComponent(pathname)
  } catch {
    return false
  }
  const parts = decoded.replace(/\\/g, '/').split('/').filter(Boolean)
  if (parts.length < 2) return false
  if (parts.some((p) => p === '..' || p === '.' || p.startsWith('.'))) return false
  if (!PUBLIC_UPLOAD_DIRS.has(parts[0])) return false
  return PUBLIC_UPLOAD_EXTS.has(path.extname(parts[parts.length - 1]).toLowerCase())
}

export class UploadRejected extends Error {
  constructor(public readonly userMessage: string) {
    super(userMessage)
  }
}

/**
 * Streams the multipart file to `destDir`, validates its magic bytes against
 * `kind`, and renames it with the detected extension. Invalid or truncated
 * uploads are deleted and an `UploadRejected` is thrown.
 */
export async function saveValidatedUpload(
  file: MultipartFile,
  kind: UploadKind,
  destDir: string,
  prefix: string
): Promise<{ fileName: string; filePath: string; mime: string; sizeBytes: number }> {
  fs.mkdirSync(destDir, { recursive: true })
  const safePrefix = prefix.replace(/[^a-zA-Z0-9_-]/g, '')
  const tmpPath = path.join(destDir, `.${safePrefix}-${crypto.randomBytes(8).toString('hex')}.part`)

  await new Promise<void>((resolve, reject) => {
    const ws = fs.createWriteStream(tmpPath)
    file.file.pipe(ws)
    ws.on('finish', resolve)
    ws.on('error', reject)
    file.file.on('error', reject)
  })

  const cleanup = () => fs.promises.unlink(tmpPath).catch(() => {})

  if (file.file.truncated) {
    await cleanup()
    throw new UploadRejected('Arquivo excede o tamanho máximo permitido.')
  }

  const fd = await fs.promises.open(tmpPath, 'r')
  const head = Buffer.alloc(16)
  try {
    await fd.read(head, 0, 16, 0)
  } finally {
    await fd.close()
  }

  const detected = detectFileType(head)
  if (!detected || !detected.mime.startsWith(kind === 'audio' ? 'audio/' : 'image/')) {
    await cleanup()
    throw new UploadRejected(
      kind === 'audio'
        ? 'Formato não suportado. Envie MP3, AAC, M4A, OGG, FLAC ou WAV.'
        : 'Formato não suportado. Envie PNG, JPG, WEBP ou GIF.'
    )
  }

  const fileName = `${safePrefix}-${Date.now()}-${crypto.randomBytes(4).toString('hex')}${detected.ext}`
  const filePath = path.join(destDir, fileName)
  await fs.promises.rename(tmpPath, filePath)
  const { size } = await fs.promises.stat(filePath)

  return { fileName, filePath, mime: detected.mime, sizeBytes: size }
}
