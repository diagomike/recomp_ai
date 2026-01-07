import { prisma } from './prisma'
import SrtParser from 'srt-parser-2'

export async function ingestSubtitle(fileContent: string, filename: string, mediaSource: { type: 'YOUTUBE' | 'LOCAL_FILE' | 'REMOTE_URL', url?: string, path?: string }) {
    const parser = new SrtParser()
    const srtEntries = parser.fromSrt(fileContent)

    // 1. Create SubtitleTrack
    const track = await prisma.subtitleTrack.create({
        data: {
            filename,
            mediaSource: {
                set: mediaSource
            },
            contentHash: filename + Date.now().toString(), // Improved hashing would use crypto
        }
    })

    // 2. Extract Unique Texts
    const uniqueTexts = Array.from(new Set(srtEntries.map(e => e.text.trim())))

    // 3. Sync Dictionary (Bulk Upsert style)
    // Find which ones already exist
    const existingItems = await prisma.textDictionary.findMany({
        where: { content: { in: uniqueTexts } }
    })

    const textMap = new Map<string, string>()
    existingItems.forEach(item => textMap.set(item.content, item.id))

    const newTexts = uniqueTexts.filter(t => !textMap.has(t))

    if (newTexts.length > 0) {
        // MongoDB createMany doesn't return IDs, so we might need individual or refetch
        await prisma.textDictionary.createMany({
            data: newTexts.map(t => ({ content: t })),
        })

        const newRefetched = await prisma.textDictionary.findMany({
            where: { content: { in: newTexts } }
        })
        newRefetched.forEach(item => textMap.set(item.content, item.id))
    }

    // 4. Create Segment Instances
    const segments = srtEntries.map((entry, idx) => {
        const textId = textMap.get(entry.text.trim())
        if (!textId) return null

        return {
            uid: `${track.id}_${idx}`,
            textRefId: textId,
            startTime: parseTime(entry.startTime),
            endTime: parseTime(entry.endTime)
        }
    }).filter(Boolean)

    await prisma.subtitleTrack.update({
        where: { id: track.id },
        data: {
            segments: {
                set: segments as any
            }
        }
    })

    return track
}

function parseTime(timeStr: string): number {
    const [h, m, s, ms] = timeStr.split(/[:,]/).map(Number)
    return h * 3600000 + m * 60000 + s * 1000 + ms
}
