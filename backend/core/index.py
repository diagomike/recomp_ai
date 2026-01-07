import faiss
import numpy as np
import pickle
import os
import pickle
from typing import List, Dict, Any, Tuple
from rank_bm25 import BM25Okapi
import re

class VectorIndex:
    def __init__(self, dimension: int):
        self.dimension = dimension
        # Normalize vectors and use Inner Product = Cosine Similarity
        self.index = faiss.IndexFlatIP(dimension)
        self.metadata: List[Dict[str, Any]] = []

    def add(self, vectors: np.ndarray, meta: List[Dict[str, Any]]):
        """
        Add vectors and corresponding metadata.
        vectors should be shape (n, dim).
        """
        if vectors.shape[1] != self.dimension:
            raise ValueError(f"Vector dim {vectors.shape[1]} != index dim {self.dimension}")
            
        # Normalize before adding for cosine similarity
        faiss.normalize_L2(vectors)
        self.index.add(vectors)
        self.metadata.extend(meta)

    def search(self, query_vector: np.ndarray, k: int = 5) -> List[Tuple[Dict[str, Any], float]]:
        """
        Search for nearest neighbors.
        Returns list of (metadata, score).
        """
        # query_vector should be (1, dim)
        faiss.normalize_L2(query_vector)
        scores, indices = self.index.search(query_vector, k)
        
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx == -1 or idx >= len(self.metadata):
                continue
            results.append((self.metadata[idx], float(score)))
        return results

    def save(self, directory: str, name: str):
        if not os.path.exists(directory):
            os.makedirs(directory)
            
        faiss.write_index(self.index, os.path.join(directory, f"{name}.faiss"))
        with open(os.path.join(directory, f"{name}_meta.pkl"), "wb") as f:
            pickle.dump(self.metadata, f)

    def load(self, directory: str, name: str):
        index_path = os.path.join(directory, f"{name}.faiss")
        meta_path = os.path.join(directory, f"{name}_meta.pkl")
        
        if os.path.exists(index_path) and os.path.exists(meta_path):
            self.index = faiss.read_index(index_path)
            with open(meta_path, "rb") as f:
                self.metadata = pickle.load(f)
        else:
            print(f"Warning: Index {name} not found at {directory}")


class KeywordIndex:
    def __init__(self):
        self.bm25 = None
        self.corpus_tokens = []
        self.metadata = []
        
    def _tokenize(self, text: str) -> List[str]:
        # Simple whitespace tokenizer
        return text.lower().split()

    def add(self, text: str, meta: Dict[str, Any]):
        tokens = self._tokenize(text)
        self.corpus_tokens.append(tokens)
        self.metadata.append(meta)
        # Note: In a real system, we wouldn't rebuild every time, but for batch ingest it's fine
        # We will build manually after adding all

    def build(self):
        if self.corpus_tokens:
            self.bm25 = BM25Okapi(self.corpus_tokens)

    def search(self, query: str, k: int = 5) -> List[Tuple[Dict[str, Any], float]]:
        if not self.bm25:
            return []
            
        tokenized_query = self._tokenize(query)
        scores = self.bm25.get_scores(tokenized_query)
        
        # Get top k
        top_n = np.argsort(scores)[::-1][:k]
        
        results = []
        for idx in top_n:
            score = scores[idx]
            if score > 0:
                results.append((self.metadata[idx], float(score)))
                
        return results

    def save(self, directory: str, name: str):
        if not os.path.exists(directory):
            os.makedirs(directory)
            
        # We save the whole object for simplicity as rank_bm25 doesn't separate index easily
        # Ensure we don't pickle huge data if not needed, but BM25 needs corpus stats
        data = {
            "bm25": self.bm25,
            "metadata": self.metadata,
            "corpus_tokens": self.corpus_tokens
        }
        with open(os.path.join(directory, f"{name}.pkl"), "wb") as f:
            pickle.dump(data, f)

    def load(self, directory: str, name: str):
        path = os.path.join(directory, f"{name}.pkl")
        if os.path.exists(path):
            with open(path, "rb") as f:
                data = pickle.load(f)
                self.bm25 = data["bm25"]
                self.metadata = data["metadata"]
                self.corpus_tokens = data.get("corpus_tokens", [])
        else:
            print(f"Warning: Keyword Index {name} not found")

