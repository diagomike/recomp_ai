# import torch
# from sentence_transformers import SentenceTransformer

# def test_model():
#     print(f"PyTorch version: {torch.__version__}")
#     try:
#         # This will attempt to load the actual model files
#         model = SentenceTransformer("all-MiniLM-L6-v2")
#         test_enc = model.encode("Testing the real model.")
#         print("✅ SUCCESS: Real SentenceTransformer loaded and encoded successfully.")
#         print(f"Vector shape: {test_enc.shape}")
#     except Exception as e:
#         print(f"❌ FAILURE: Could not load real model. Error: {e}")

# if __name__ == "__main__":
#     test_model()


import os
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

from sentence_transformers import SentenceTransformer
import numpy as np

# Force load the real model
print("Loading real model...")
model = SentenceTransformer("all-MiniLM-L6-v2")

# Test encoding
test_text = "This is a test of the semantic embedding system."
embedding = model.encode(test_text)

print(f"Success! Vector generated with shape: {embedding.shape}")
# If shape is (384,), your main solution is fully functional.