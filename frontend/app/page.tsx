import { prisma } from '@/app/lib/prisma'
import { uploadSubtitleAction } from '@/app/actions/subtitle'
import { Button } from '@/components/ui/button'
import { Input } from '@/components/ui/input'
import { Card, CardHeader, CardTitle, CardContent } from '@/components/ui/card'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { Upload, Play, Brain, Video } from 'lucide-react'

export default async function DashboardPage() {
  const tracks = await prisma.subtitleTrack.findMany({
    orderBy: { uploadedAt: 'desc' }
  })

  return (
    <div className="container mx-auto p-8 space-y-8">
      <header className="flex justify-between items-center">
        <div>
          <h1 className="text-4xl font-bold tracking-tight">Recomp AI</h1>
          <p className="text-muted-foreground">Orchestrate and recompose subtitle-driven media.</p>
        </div>
      </header>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
        <Card className="md:col-span-1">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Upload className="w-5 h-5" /> Ingest New Source
            </CardTitle>
          </CardHeader>
          <CardContent>
            <form action={uploadSubtitleAction} className="space-y-4">
              <div className="space-y-2">
                <label className="text-sm font-medium">SRT/JSON File</label>
                <Input name="subtitle" type="file" required accept=".srt,.json" />
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">Media URL (YouTube/Direct)</label>
                <Input name="mediaUrl" placeholder="https://youtube.com/..." />
              </div>
              <div className="space-y-2">
                <label className="text-sm font-medium">Source Type</label>
                <select name="mediaType" className="w-full p-2 rounded-md border bg-background">
                  <option value="YOUTUBE">YouTube</option>
                  <option value="LOCAL_FILE">Local File</option>
                </select>
              </div>
              <Button type="submit" className="w-full">Upload & Process</Button>
            </form>
          </CardContent>
        </Card>

        <Card className="md:col-span-2">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Video className="w-5 h-5" /> Ingested Tracks
            </CardTitle>
          </CardHeader>
          <CardContent>
            <Table>
              <TableHeader>
                <TableRow>
                  <TableHead>Filename</TableHead>
                  <TableHead>Segments</TableHead>
                  <TableHead>AI Status</TableHead>
                  <TableHead>Action</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {tracks.map((track) => (
                  <TableRow key={track.id}>
                    <TableCell className="font-medium">{track.filename}</TableCell>
                    <TableCell>{track.segments.length}</TableCell>
                    <TableCell>
                      <div className="flex gap-2">
                        <span title="Transcription" className={track.transcriptionStatus === 'COMPLETED' ? 'text-green-500' : 'text-gray-400'}>
                          <Play className="w-4 h-4" />
                        </span>
                        <span title="Face Tracking" className={track.faceTrackingStatus === 'COMPLETED' ? 'text-blue-500' : 'text-gray-400'}>
                          <Brain className="w-4 h-4" />
                        </span>
                      </div>
                    </TableCell>
                    <TableCell>
                      <Button variant="ghost" size="sm">Edit Clips</Button>
                    </TableCell>
                  </TableRow>
                ))}
                {tracks.length === 0 && (
                  <TableRow>
                    <TableCell colSpan={4} className="text-center text-muted-foreground h-24">
                      No tracks found. Upload one to get started.
                    </TableCell>
                  </TableRow>
                )}
              </TableBody>
            </Table>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}
