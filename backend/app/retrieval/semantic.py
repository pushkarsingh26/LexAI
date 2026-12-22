"""Offline MiniLM encoding and cosine search over the verified chunk snapshot."""

import hashlib
import json
import tempfile
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.orm import Session

MODEL_ID = "sentence-transformers/all-MiniLM-L6-v2"
REVISION = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
DIMENSIONS = 384
MAX_TOKENS = 256
MODEL_HASHES = {
    "model.onnx": "6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452",
    "tokenizer.json": "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037",
}
MODEL_INFO = {"model": MODEL_ID, "revision": REVISION, "dimensions": DIMENSIONS,
              "max_tokens": MAX_TOKENS, "pooling": "attention-mask mean", "normalized": True}


class SemanticUnavailable(RuntimeError):
    pass


class MiniLM:
    def __init__(self, model_dir: Path):
        self.model_dir = model_dir
        self._session = None

    def _load(self):
        if self._session is not None:
            return
        try:
            import onnxruntime as ort
            from tokenizers import Tokenizer

            manifest = json.loads((self.model_dir / "manifest.json").read_text(encoding="utf-8"))
            if (manifest["model"] != MODEL_ID or manifest["revision"] != REVISION
                or manifest["files"] != MODEL_HASHES):
                raise ValueError("incompatible model revision")
            for name in ("tokenizer.json", "model.onnx"):
                with (self.model_dir / name).open("rb") as stream:
                    if hashlib.file_digest(stream, "sha256").hexdigest() != MODEL_HASHES[name]:
                        raise ValueError(f"model file checksum mismatch: {name}")
            tokenizer = Tokenizer.from_file(str(self.model_dir / "tokenizer.json"))
            tokenizer.enable_truncation(max_length=MAX_TOKENS)
            tokenizer.enable_padding(pad_id=0, pad_token="[PAD]")
            options = ort.SessionOptions()
            options.intra_op_num_threads = 2
            options.inter_op_num_threads = 1
            session = ort.InferenceSession(
                str(self.model_dir / "model.onnx"), sess_options=options,
                providers=["CPUExecutionProvider"],
            )
        except Exception as error:
            raise SemanticUnavailable(f"Local MiniLM model unavailable: {error}") from error
        self.tokenizer, self._session = tokenizer, session

    def encode(self, sentences: list[str]):
        import numpy as np

        self._load()
        tokens = self.tokenizer.encode_batch(sentences)
        values = {
            "input_ids": np.asarray([item.ids for item in tokens], dtype=np.int64),
            "attention_mask": np.asarray([item.attention_mask for item in tokens], dtype=np.int64),
            "token_type_ids": np.asarray([item.type_ids for item in tokens], dtype=np.int64),
        }
        try:
            output = self._session.run(None, {i.name: values[i.name] for i in self._session.get_inputs()})[0]
        except Exception as error:
            raise SemanticUnavailable(f"MiniLM CPU inference failed: {error}") from error
        mask = values["attention_mask"][..., None]
        pooled = (output * mask).sum(axis=1) / mask.sum(axis=1).clip(min=1)
        return normalize(pooled)


def normalize(matrix):
    import numpy as np

    matrix = np.asarray(matrix, dtype=np.float32)
    if matrix.ndim != 2 or matrix.shape[1] != DIMENSIONS or not np.isfinite(matrix).all():
        raise SemanticUnavailable("Invalid embedding matrix")
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    if np.any(norms <= 0):
        raise SemanticUnavailable("Zero-length embedding")
    return matrix / norms


def corpus_rows(session: Session) -> list:
    return session.execute(text("""
        SELECT c.id, c.section_id, c.text
        FROM chunks c JOIN sections s ON s.id=c.section_id JOIN documents d ON d.id=s.document_id
        WHERE d.verification_status='verified' ORDER BY c.id
    """)).all()


def identities(rows) -> list[dict]:
    return [{"chunk_id": row.id, "section_id": row.section_id,
             "sha256": hashlib.sha256(row.text.encode("utf-8")).hexdigest()} for row in rows]


def fingerprint(items: list[dict]) -> str:
    return hashlib.sha256(json.dumps(items, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def identity_key(item: dict) -> tuple:
    return item["chunk_id"], item["section_id"], item["sha256"]


def load_index(path: Path):
    import numpy as np

    try:
        with np.load(path, allow_pickle=False) as data:
            metadata = json.loads(data["metadata"].item())
            vectors = data["vectors"]
        if metadata["model_info"] != MODEL_INFO:
            raise ValueError("model metadata mismatch")
        items = metadata["chunks"]
        if metadata["corpus_fingerprint"] != fingerprint(items):
            raise ValueError("corpus fingerprint mismatch")
        if len({item["chunk_id"] for item in items}) != len(items):
            raise ValueError("duplicate chunk IDs")
        if vectors.dtype != np.float32 or vectors.shape != (len(items), DIMENSIONS):
            raise ValueError("vector shape or type mismatch")
        if not np.allclose(np.linalg.norm(vectors, axis=1), 1, atol=1e-4):
            raise ValueError("vectors are not finite and normalized")
        return metadata, vectors
    except (OSError, ValueError, KeyError, TypeError) as error:
        raise SemanticUnavailable(f"Semantic index missing or invalid: {error}") from error


def build_index(session: Session, path: Path, encoder: MiniLM, batch_size: int = 16) -> dict:
    import numpy as np

    if not 1 <= batch_size <= 32:
        raise ValueError("batch_size must be between 1 and 32")
    rows = corpus_rows(session)
    items = identities(rows)
    digest = fingerprint(items)
    if not items:
        raise SemanticUnavailable("No verified chunks to index")
    old_vectors = {}
    if path.exists():
        try:
            old, vectors = load_index(path)
            if old["corpus_fingerprint"] == digest:
                return {"chunks": len(items), "embedded": 0, "reused": len(items)}
            old_vectors = {identity_key(item): vector for item, vector in zip(old["chunks"], vectors)}
        except SemanticUnavailable:
            pass
    vectors = np.empty((len(items), DIMENSIONS), dtype=np.float32)
    pending = []
    for index, item in enumerate(items):
        previous = old_vectors.get(identity_key(item))
        if previous is None:
            pending.append(index)
        else:
            vectors[index] = previous
    for start in range(0, len(pending), batch_size):
        batch = pending[start:start + batch_size]
        vectors[batch] = normalize(encoder.encode([rows[index].text for index in batch]))
    metadata = {"model_info": MODEL_INFO, "corpus_fingerprint": digest, "chunks": items}
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, suffix=".npz", delete=False) as stream:
        staged = Path(stream.name)
    try:
        np.savez(staged, vectors=vectors, metadata=json.dumps(metadata))
        staged.replace(path)
    finally:
        staged.unlink(missing_ok=True)
    return {"chunks": len(items), "embedded": len(pending), "reused": len(items) - len(pending)}


@dataclass(frozen=True)
class SemanticHit:
    chunk_id: str
    section_id: str
    score: float


class SemanticSearch:
    def __init__(self, index_path: Path, encoder: MiniLM):
        self.index_path = index_path
        self.encoder = encoder

    def search(
        self, session: Session, question: str, top_k: int = 10, *,
        scopes: set[str] | None = None, unique_provisions: bool = False,
    ) -> list[SemanticHit]:
        import numpy as np

        if not question.strip():
            return []
        if not 1 <= top_k <= 100:
            raise ValueError("top_k must be between 1 and 100")
        metadata, vectors = load_index(self.index_path)
        if fingerprint(identities(corpus_rows(session))) != metadata["corpus_fingerprint"]:
            raise SemanticUnavailable("Semantic index is stale; rebuild before searching")
        uploaded = session.execute(text("""
            SELECT e.chunk_id, c.section_id, e.vector
            FROM uploaded_embeddings e JOIN chunks c ON c.id=e.chunk_id
            ORDER BY e.chunk_id
        """)).all()
        if uploaded:
            extra = np.stack([np.frombuffer(row.vector, dtype=np.float32) for row in uploaded])
            vectors = np.concatenate((vectors, normalize(extra)))
            metadata["chunks"] += [
                {"chunk_id": row.chunk_id, "section_id": row.section_id} for row in uploaded
            ]
        query = normalize(self.encoder.encode([question]))[0]
        scores = vectors @ query
        order = np.argsort(-scores, kind="stable")
        hits: list[SemanticHit] = []
        seen: set[str] = set()
        for i in order:
            item = metadata["chunks"][i]
            identifier = item["section_id"]
            if scopes and identifier.split(":", 1)[0] not in scopes:
                continue
            if unique_provisions and identifier in seen:
                continue
            hits.append(SemanticHit(item["chunk_id"], identifier, float(scores[i])))
            seen.add(identifier)
            if len(hits) == top_k:
                break
        return hits
