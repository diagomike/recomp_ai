import typer
import os
import glob
import json
import numpy as np
from typing import List
from tqdm import tqdm

from .ingest import parse_srt
from .embed import EmbeddingModel
from .segment import segment_transcript
from .index import VectorIndex, KeywordIndex
from .retrieve import Retriever
from .compose import format_output

app = typer.Typer()

DATA_DIR = "data/db"
INPUT_DIR = "data/input_srts"

@app.command()
def ingest(
    input_dir: str = typer.Option(INPUT_DIR, help="Directory containing subtitle files"),
    data_dir: str = typer.Option(DATA_DIR, help="Directory to save indices"),
    force: bool = typer.Option(False, help="Force re-indexing")
):
    """
    Ingests all SRT files, processes them, and builds indices.
    """
    if not os.path.exists(data_dir):
        os.makedirs(data_dir)
        
    srt_files = glob.glob(os.path.join(input_dir, "*.srt"))
    print(f"Found {len(srt_files)} SRT files.")
    
    model = EmbeddingModel()
    
    # Accumulators
    all_sentences = []
    all_segments = []
    
    sent_metadata = []
    seg_metadata = []
    
    sent_vectors_list = []
    seg_vectors_list = []
    
    keyword_index = KeywordIndex()
    
    for file_path in tqdm(srt_files, desc="Processing Files"):
        transcript_id = os.path.splitext(os.path.basename(file_path))[0]
        
        # 1. Parse
        sentences = parse_srt(file_path, transcript_id)
        if not sentences:
            continue
            
        # 2. Embed Sentences
        texts = [s.text for s in sentences]
        embeddings = model.encode(texts)
        
        # 3. Segment
        segments = segment_transcript(sentences, embeddings)
        
        # 4. Embed Segments
        # Recalculate segment embeddings (mean of sentences) - redundant if segment does it, but segment returns objects
        # We need the vectors for the index.
        # Let's map back.
        
        # Store Data
        for i, s in enumerate(sentences):
            meta = {
                "id": s.id,
                "transcript_id": s.transcript_id,
                "index": s.index,
                "text": s.text,
                "start": s.start_time,
                "end": s.end_time
            }
            sent_metadata.append(meta)
            sent_vectors_list.append(embeddings[i])
            keyword_index.add(s.text, meta)
            
        for seg in segments:
            # Segment vector is mean of its sentences
            # optimization: use precomputed embeddings indices?
            # For simplicity, slice from the big embeddings array
            # BUT embeddings array is local to this loop. Correct.
            seg_vec = np.mean(embeddings[seg.start_index : seg.end_index + 1], axis=0) # indices are 0-based relative to list? No, from global?
            # Wait, s.index is global or local to list?
            # parse_srt sets index=global_idx starting at 0 per file? 
            # In ingest.py: global_idx = 0. Yes.
            # And segment uses sentences[0].index.
            # So if we pass the same 'sentences' list to segment, the indices align with 'embeddings' array order.
            
            # Correction: 'segment_transcript' expects 'sentences' list. 'embeddings' corresponds to that list.
            # The indices in segment are from the 'sentences' objects.
            # So if sentences[0].index is 0, it matches embeddings[0].
            # Yes.
            
            # We must be careful if parse_srt indices are not 0..n
            # parse_srt logic: global_idx incremented per sentence appended. So it is 0..n for that file. Correct.
            
            # Handle empty segments
            if seg.end_index < seg.start_index:
                 continue
                 
            # Note: seg.end_index is INCLUSIVE in my implementation of segment_transcript?
            # "segment_sentences = sentences[current_start:b]" -> python slice is exclusive at end
            # "end_index=segment_sentences[-1].index" -> index of last item.
            # So slice should be start_index : end_index + 1. Correct.
            
            # Check bounds
            s_idx = seg.start_index
            e_idx = seg.end_index
            
            # Because parse_srt resets global_idx=0 for each file, this works.
            seg_emb = np.mean(embeddings[s_idx : e_idx + 1], axis=0)
            
            meta = {
                "id": seg.id,
                "transcript_id": seg.transcript_id,
                "start_index": s_idx,
                "end_index": e_idx,
                "text": seg.text, # This might be large, but okay for prototype
                "start": seg.start_time,
                "end": seg.end_time
            }
            seg_metadata.append(meta)
            seg_vectors_list.append(seg_emb)
            
    # 5. Build Indices
    print("Building Indices...")
    
    if sent_vectors_list:
        sent_vectors = np.array(sent_vectors_list).astype('float32') # FAISS needs float32
        sent_index = VectorIndex(sent_vectors.shape[1])
        sent_index.add(sent_vectors, sent_metadata)
        sent_index.save(data_dir, "sentences")
    
    if seg_vectors_list:
        seg_vectors = np.array(seg_vectors_list).astype('float32')
        seg_index = VectorIndex(seg_vectors.shape[1])
        seg_index.add(seg_vectors, seg_metadata)
        seg_index.save(data_dir, "segments")
        
    keyword_index.build()
    keyword_index.save(data_dir, "keywords")
    
    print("Ingestion Complete.")

@app.command()
def query(
    text: str,
    data_dir: str = typer.Option(DATA_DIR, help="Directory with indices"),
    top_k: int = typer.Option(5, help="Number of results")
):
    """
    Search topics in the ingested subtitles.
    """
    retriever = Retriever(data_dir)
    results = retriever.search(text, top_k_groups=top_k, top_k_sent=top_k*2, top_k_bm25=top_k)
    formatted = format_output(results)
    
    # Output JSON
    print(json.dumps(formatted, indent=2))

if __name__ == "__main__":
    app()
