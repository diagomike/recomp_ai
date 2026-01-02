import pysrt
import re
from typing import List
from .models import Sentence

def clean_text(text: str) -> str:
    """Removes HTML tags and normalizes whitespace."""
    text = re.sub(r'<[^>]+>', '', text)
    text = text.replace('\n', ' ').strip()
    return text

def parse_srt(file_path: str, transcript_id: str) -> List[Sentence]:
    """
    Parses an SRT file into a list of Sentence objects.
    Handles basic splitting of multi-sentence chunks.
    """
    subs = pysrt.open(file_path)
    sentences = []
    
    global_idx = 0
    
    for sub in subs:
        raw_text = clean_text(sub.text)
        if not raw_text:
            continue
            
        # Simple sentence splitting on .!? followed by space or end of string
        # This is a heuristic; essentially assuming 1 chunk usually contains 1-2 parsed sentences
        # Using a lookbehind for punctuation
        raw_sentences = re.split(r'(?<=[.!?])\s+', raw_text)
        
        # Calculate duration
        start_seconds = sub.start.ordinal / 1000.0
        end_seconds = sub.end.ordinal / 1000.0
        total_duration = end_seconds - start_seconds
        total_chars = len(raw_text)
        
        current_offset = 0.0
        
        for idx, s_text in enumerate(raw_sentences):
            if not s_text.strip():
                continue
            
            s_len = len(s_text)
            
            # Interpolate timestamps based on character length ratio
            if total_chars > 0:
                fraction = s_len / total_chars
            else:
                fraction = 1.0 / len(raw_sentences)
                
            chunk_duration = total_duration * fraction
            s_start = start_seconds + current_offset
            s_end = s_start + chunk_duration
            
            current_offset += chunk_duration
            
            # Create Sentence Object
            sent_obj = Sentence(
                id=f"{transcript_id}#sent_{global_idx}",
                transcript_id=transcript_id,
                index=global_idx,
                text=s_text.strip(),
                start_time=s_start,
                end_time=s_end
            )
            sentences.append(sent_obj)
            global_idx += 1
            
    return sentences
