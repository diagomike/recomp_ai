from dataclasses import dataclass, field
from typing import List, Optional

@dataclass
class Sentence:
    id: str  # Unique ID: {transcript_id}#sent_{index}
    transcript_id: str
    index: int  # Original index in the SRT
    text: str
    start_time: float  # Seconds
    end_time: float    # Seconds
    embedding_id: Optional[int] = None # ID in the FAISS index

@dataclass
class TopicSegment:
    id: str # Unique ID: {transcript_id}#seg_{start_index}_{end_index}
    transcript_id: str
    start_index: int # Index of the first sentence in segment
    end_index: int   # Index of the last sentence in segment
    sentences: List[Sentence] = field(default_factory=list)
    topic_vector_id: Optional[int] = None # ID in the FAISS index (for segment level)

    @property
    def text(self) -> str:
        return " ".join([s.text for s in self.sentences])

    @property
    def start_time(self) -> float:
         if self.sentences:
            return self.sentences[0].start_time
         return 0.0

    @property
    def end_time(self) -> float:
        if self.sentences:
            return self.sentences[-1].end_time
        return 0.0
