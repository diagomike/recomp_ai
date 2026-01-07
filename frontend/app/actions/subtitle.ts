'use server'

import { ingestSubtitle } from '@/app/lib/ingest'
import { revalidatePath } from 'next/cache'
import { prisma } from '@/app/lib/prisma'

export async function uploadSubtitleAction(formData: FormData) {
    const file = formData.get('subtitle') as File
    const mediaUrl = formData.get('mediaUrl') as string
    const mediaType = formData.get('mediaType') as 'YOUTUBE' | 'LOCAL_FILE'

    if (!file) return { error: 'No file provided' }

    const content = await file.text()

    try {
        const track = await ingestSubtitle(content, file.name, {
            type: mediaType,
            url: mediaUrl,
            path: mediaType === 'LOCAL_FILE' ? mediaUrl : undefined
        })

        // Create Background Jobs
        await prisma.processingJob.createMany({
            data: [
                {
                    type: 'TRANSCRIPTION_WHISPER',
                    inputDetails: { track_id: track.id } as any,
                    status: 'PENDING'
                },
                {
                    type: 'FACE_TRACKING',
                    inputDetails: { track_id: track.id } as any,
                    status: 'PENDING'
                }
            ]
        })

        revalidatePath('/')
        return { success: true, trackId: track.id }
    } catch (e: any) {
        console.error(e)
        return { error: e.message }
    }
}
