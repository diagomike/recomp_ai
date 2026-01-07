from datetime import datetime
from enum import Enum
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

class JobStatus(str, Enum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"

class JobType(str, Enum):
    TRANSCRIPTION_WHISPER = "TRANSCRIPTION_WHISPER"
    FACE_TRACKING = "FACE_TRACKING"
    VIDEO_RENDER_FFMPEG = "VIDEO_RENDER_FFMPEG"

class ProcessingJob(BaseModel):
    id: Optional[str] = Field(None, alias="_id")
    type: JobType
    status: JobStatus = JobStatus.PENDING
    input_details: Optional[Dict[str, Any]] = None
    output_details: Optional[Dict[str, Any]] = None
    created_at: datetime = Field(default_factory=datetime.now)
    updated_at: datetime = Field(default_factory=datetime.now)

class MediaSourceType(str, Enum):
    YOUTUBE = "YOUTUBE"
    LOCAL_FILE = "LOCAL_FILE"
    REMOTE_URL = "REMOTE_URL"

class MediaSource(BaseModel):
    type: MediaSourceType
    url: Optional[str] = None
    path: Optional[str] = None

class SegmentInstance(BaseModel):
    uid: str
    text_ref_id: str
    start_time: int
    end_time: int
