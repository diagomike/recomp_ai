# Multi-Source Subtitle Recomposition Utility

This utility allows you to query a collection of subtitle files (SRT) and retrieve a coherent sequence of segments that discuss a specific topic.

## Setup

1.  Install dependencies:
    ```bash
    pip install -r requirements.txt
    ```

## Usage

1.  **Ingest** subtitles:
    ```bash
    python src/main.py ingest --input data/input_srts
    ```

2.  **Query** for a topic:
    ```bash
    python src/main.py query "Artificial Intelligence in Medicine"
    ```

## Structure

- `src/`: Source code
- `data/`: Data storage (input SRTs and DB indices)
