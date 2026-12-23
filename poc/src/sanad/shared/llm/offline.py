"""A stand-in embedder with no model and no download, for tests, CI and reviewers without a GPU."""
import math
import zlib

from ..text import meanings
from .ports import Embedder


class HashEmbedder(Embedder):
    name = "offline-hash-v1"
    minimum_similarity = 0.1

    def __init__(self, size: int = 512):
        self.size = size

    def embed_question(self, text: str) -> list[float]:
        vector = [0.0] * self.size
        for word in meanings(text):
            vector[zlib.crc32(word.encode()) % self.size] += 1.0
            for i in range(len(word) - 2):
                vector[zlib.crc32(word[i:i + 3].encode()) % self.size] += 0.2
        length = math.sqrt(sum(x * x for x in vector)) or 1.0
        return [x / length for x in vector]

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self.embed_question(t) for t in texts]
