import numpy as np
from typing import List
from sklearn.metrics.pairwise import cosine_similarity
from .models import Sentence, TopicSegment

# Helper to normalize vectors
def normalize(v):
    norm = np.linalg.norm(v, axis=1, keepdims=True)
    return v / (norm + 1e-10)

def segment_transcript(sentences: List[Sentence], embeddings: np.ndarray, 
                      window_size: int = 6, threshold: float = 0.5) -> List[TopicSegment]:
    """
    Groups sentences into topic segments using sliding window embedding similarity.
    """
    if not sentences:
        return []
        
    if len(sentences) <= window_size:
        # Too short, return as one segment
        seg = TopicSegment(
            id=f"{sentences[0].transcript_id}#seg_{sentences[0].index}_{sentences[-1].index}",
            transcript_id=sentences[0].transcript_id,
            start_index=sentences[0].index,
            end_index=sentences[-1].index,
            sentences=sentences
        )
        return [seg]

    # Calculate window embeddings (average of sentences in window)
    window_embeddings = []
    n = len(sentences)
    
    # We will slide window by 1
    # Window i covers sentences i to i+window_size
    valid_range = n - window_size + 1
    
    for i in range(valid_range):
        # Average
        w_vec = np.mean(embeddings[i : i + window_size], axis=0)
        window_embeddings.append(w_vec)
        
    window_embeddings = np.array(window_embeddings)
    window_embeddings = normalize(window_embeddings)
    
    # Calculate cosine similarity between adjacent windows
    # sim[i] = similarity(window[i], window[i+1])
    boundaries = []
    if len(window_embeddings) > 1:
        sims = np.sum(window_embeddings[:-1] * window_embeddings[1:], axis=1) # dot product of normalized = cosine
        
        # Find dips
        # A simple dip: sim < threshold
        # We assign the boundary after the window center?
        # Let's say boundary is AT index i where sim[i] is low.
        # i corresponds to the window starting at sentence i.
        # Visualizing:
        # Window i: [s_i ... s_{i+w-1}]
        # Window i+1: [s_{i+1} ... s_{i+w}]
        # If they are different, the change is roughly happening "in between" or as we drop s_i and add s_{i+w}.
        # Common approach: TextTiling places boundary at deep local minima.
        # Simplification: if sim < threshold, place boundary at i + window_size // 2
        
        offset = window_size // 2
        
        for i, score in enumerate(sims):
            if score < threshold:
                # Potential boundary
                boundaries.append(i + offset)
                
    # Create segments based on boundaries
    segments = []
    current_start = 0
    
    # Add end sentinel if needed, or loop
    boundaries.append(n)
    boundaries = sorted(list(set(boundaries))) # dedup
    
    for b in boundaries:
        # Ensure progress
        if b <= current_start or b > n:
            continue
            
        segment_sentences = sentences[current_start:b]
        if not segment_sentences:
            continue
            
        seg_id = f"{segment_sentences[0].transcript_id}#seg_{segment_sentences[0].index}_{segment_sentences[-1].index}"
        seg = TopicSegment(
            id=seg_id,
            transcript_id=segment_sentences[0].transcript_id,
            start_index=segment_sentences[0].index,
            end_index=segment_sentences[-1].index,
            sentences=segment_sentences
        )
        segments.append(seg)
        current_start = b
        
    # Handle tail if any (should cover by sentinel, but safe check)
    if current_start < n:
         segment_sentences = sentences[current_start:]
         seg_id = f"{segment_sentences[0].transcript_id}#seg_{segment_sentences[0].index}_{segment_sentences[-1].index}"
         seg = TopicSegment(
            id=seg_id,
            transcript_id=segment_sentences[0].transcript_id,
            start_index=segment_sentences[0].index,
            end_index=segment_sentences[-1].index,
            sentences=segment_sentences
        )
         segments.append(seg)

    return segments
