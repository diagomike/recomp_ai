from typing import List, Union
import numpy as np
import warnings

try:
    from sentence_transformers import SentenceTransformer
    _HAS_TORCH = True
except ImportError:
    _HAS_TORCH = False
except OSError:
    _HAS_TORCH = False

class EmbeddingModel:
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model_name = model_name
        if _HAS_TORCH:
            try:
                self.model = SentenceTransformer(model_name)
                self.mock = False
            except Exception as e:
                warnings.warn(f"Failed to load SentenceTransformer: {e}. Using Mock.")
                self.mock = True
        else:
            warnings.warn("SentenceTransformer/Torch not available. Using Mock Embeddings.")
            self.mock = True

    def encode(self, texts: Union[str, List[str]]) -> np.ndarray:
        """
        Encodes a list of strings or a single string into vectors.
        Returns a numpy array of shape (n, d).
        """
        if isinstance(texts, str):
            texts = [texts]
            
        if self.mock:
            # Generate random normalized vectors of dim 384
            # Seed based on text length for deterministic consistency?
            # Or just random for now.
            # To make it deterministic (so query matches ingest), let's hash the text.
            vectors = []
            for t in texts:
                np.random.seed(len(t) + sum(ord(c) for c in t[:10]))
                v = np.random.rand(384).astype('float32')
                norm = np.linalg.norm(v)
                vectors.append(v / norm)
            return np.array(vectors)
            
        return self.model.encode(texts, convert_to_numpy=True, show_progress_bar=False)

