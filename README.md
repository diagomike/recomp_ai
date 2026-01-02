# Multi-Source Subtitle Recomposition Utility (Recomp AI)

A Python-based pipeline for extractive topic-based retrieval and summarization from dynamic subtitle sources. It allows you to query a collection of subtitle files (SRT) and retrieve a coherent sequence of segments that discuss a specific topic, returning only original references.

## Implementation Status

| Component | Status | Technology |
| :--- | :--- | :--- |
| **Ingestion** | ✅ Complete | `pysrt`, Custom splitting logic |
| **Segmentation** | ✅ Complete | Sliding window embedding similarity |
| **Embeddings** | ✅ Complete* | `sentence-transformers` (with Mock fallback) |
| **Indexing** | ✅ Complete | `faiss-cpu` (Vector), `rank_bm25` (Lexical) |
| **Retrieval** | ✅ Complete | Multi-modal search logic |
| **Composition**| ✅ Complete | Segment & Sentence aggregation |

> [!NOTE]
> *The system includes a **Mock Embedding** fallback to handle environment-specific issues with PyTorch DLLs on some Windows systems. It will automatically use real embeddings if Torch is functional.

## Project Structure

- `src/`: Core logic (ingest, segment, embed, index, retrieve, compose)
- `data/input_srts/`: Drop your `.srt` files here
- `data/db/`: Automatically generated indices and metadata storage
- `docs/`: Technical concepts and discussion logs

## Setup

1.  **Install dependencies**:
    ```bash
    pip install -r requirements.txt
    ```

2.  **PyTorch (Optional)**: If you face DLL errors, try installing the CPU version:
    ```bash
    pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu
    ```

## Usage

### 1. Ingest Subtitles
Place your `.srt` files in `data/input_srts/` and run:
```bash
python -m src.main ingest
```
This will parse the files, generate topic segments, and build the FAISS and BM25 indices in `data/db/`.

### 2. Query Topics
Retrieve relevant segments from all sources:
```bash
python -m src.main query "Specific Topic Description" --top-k 5
```
The output is a structured JSON containing:
- `recomposed_sequence`: A "playlist" of the most relevant segments and sentences.
- `raw_results`: Detailed scores and metadata from both vector and keyword search.

## Technical Details

The utility follows an **Extractive Multi-Source Summariation** approach:
1. **Segmentation**: Detects topic boundaries inside transcripts to build contiguous chunks.
2. **Hybrid Search**: Combines semantic (vector) similarity for conceptual match and lexical (BM25) search for keyword exactness.
3. **Ordering**: Heuristically orders results based on cross-modal relevance scores.
