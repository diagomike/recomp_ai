from typing import List, Dict, Any
from .index import VectorIndex, KeywordIndex
from .embed import EmbeddingModel
import numpy as np

class Retriever:
    def __init__(self, data_dir: str):
        self.data_dir = data_dir
        self.embed_model = EmbeddingModel()
        
        # Initialize indices
        self.sent_vector_index = VectorIndex(384) # Assuming MiniLM dimension
        self.seg_vector_index = VectorIndex(384)
        self.keyword_index = KeywordIndex()
        
        # Load
        self.sent_vector_index.load(data_dir, "sentences")
        self.seg_vector_index.load(data_dir, "segments")
        self.keyword_index.load(data_dir, "keywords")
        
    def search(self, query: str, top_k_groups: int = 5, top_k_sent: int = 10, top_k_bm25: int = 5) -> Dict[str, List[Dict[str, Any]]]:
        """
        Performs multi-modal search:
        1. Semantic Search for Topic Segments
        2. Semantic Search for Sentences
        3. Keyword Search for Sentences
        """
        query_vec = self.embed_model.encode([query])
        
        # 1. Segment Search
        seg_results = self.seg_vector_index.search(query_vec, k=top_k_groups)
        
        # 2. Sentence Semantic Search
        sent_results = self.sent_vector_index.search(query_vec, k=top_k_sent)
        
        # 3. Keyword Search
        bm25_results = self.keyword_index.search(query, k=top_k_bm25)
        
        # Format results
        return {
            "segments": [
                {"type": "segment", "data": meta, "score": score, "source": "semantic_segment"}
                for meta, score in seg_results
            ],
            "sentences": [
                {"type": "sentence", "data": meta, "score": score, "source": "semantic_sentence"}
                for meta, score in sent_results
            ],
            "bm25": [
                {"type": "sentence", "data": meta, "score": score, "source": "bm25"}
                for meta, score in bm25_results
            ]
        }
