"""Troca a similaridade padrão por embeddings (opcional, exige sentence-transformers).

    pip install sentence-transformers
    PYTHONPATH=src python examples/embeddings_adapter.py

A trava de medidas continua valendo: o modelo só ordena os candidatos que
sobreviveram a ela.
"""

from sentence_transformers import SentenceTransformer, util

from nf_matcher import match_item

model = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")


def embedding_similarity(a: str, b: str) -> float:
    ea, eb = model.encode([a, b], convert_to_tensor=True)
    return float(util.cos_sim(ea, eb))


catalog = ["Cabo flexivel 10mm 750V", "Cabo flexivel 16mm 750V", "Disjuntor tripolar 63A"]
print(match_item("Cabo flexível 16 MM 750 V", catalog, similarity=embedding_similarity))
