import asyncio
import logging
from datetime import datetime
from .database import db
from .schemas import JobStatus, JobType
from bson import ObjectId
from .core.embed import EmbeddingModel
from .core.segment import segment_transcript
# from whisperx import ... (placeholder)

logger = logging.getLogger(__name__)

class Processor:
    def __init__(self):
        self.embedding_model = EmbeddingModel()

    async def run_worker(self):
        logger.info("Starting background worker...")
        while True:
            # Poll for PENDING jobs
            job = await db.ProcessingJob.find_one_and_update(
                {"status": JobStatus.PENDING},
                {"$set": {"status": JobStatus.PROCESSING, "updated_at": datetime.now()}}
            )
            
            if job:
                logger.info(f"Processing job {job['_id']} of type {job['type']}")
                try:
                    await self.process_job(job)
                    await db.ProcessingJob.update_one(
                        {"_id": job["_id"]},
                        {"$set": {"status": JobStatus.COMPLETED, "updated_at": datetime.now()}}
                    )
                except Exception as e:
                    logger.error(f"Job {job['_id']} failed: {e}")
                    await db.ProcessingJob.update_one(
                        {"_id": job["_id"]},
                        {"$set": {"status": JobStatus.FAILED, "updated_at": datetime.now()}}
                    )

            await asyncio.sleep(5)

    async def process_job(self, job):
        if job["type"] == JobType.TRANSCRIPTION_WHISPER:
            await self.transcribe_whisper(job)
        elif job["type"] == JobType.FACE_TRACKING:
            await self.track_faces(job)
        elif job["type"] == JobType.VIDEO_RENDER_FFMPEG:
            await self.render_video(job)

    async def transcribe_whisper(self, job):
        logger.info(f"Simulating WhisperX for job {job['_id']}")
        await asyncio.sleep(10) # Heavy lifting simulation
        
        # In a real app, this would generate an SRT and call the Next.js API
        # or write directly to SubtitleTrack.segments.
        # Let's assume input_details has the track_id
        track_id = job.get("input_details", {}).get("track_id")
        if track_id:
            await db.SubtitleTrack.update_one(
                {"_id": ObjectId(track_id)},
                {"$set": {"transcriptionStatus": "COMPLETED"}}
            )

    async def track_faces(self, job):
        logger.info(f"Simulating Face Tracking for job {job['_id']}")
        await asyncio.sleep(10)
        
        track_id = job.get("input_details", {}).get("track_id")
        if track_id:
            # Create FaceTrackingData
            face_data = {
                "trackId": ObjectId(track_id),
                "detectedFaces": [
                    {"faceId": "face_1", "label": "Unknown Speaker 1", "embedding": [0.1]*128}
                ],
                "timeline": [
                    {"timestamp": 1000, "visibleFaces": [{"faceId": "face_1", "x": 0.5, "y": 0.5, "w": 0.2, "h": 0.3}]}
                ]
            }
            result = await db.FaceTrackingData.insert_one(face_data)
            
            await db.SubtitleTrack.update_one(
                {"_id": ObjectId(track_id)},
                {"$set": {
                    "faceTrackingStatus": "COMPLETED",
                    "faceTrackingId": result.inserted_id
                }}
            )

    async def render_video(self, job):
        logger.info(f"Simulating FFmpeg Render for job {job['_id']}")
        await asyncio.sleep(15)
        # Would output to a file and update job details

processor = Processor()
