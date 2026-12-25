
import re
import hashlib
import json

from rank_bm25 import BM25Okapi
from app.core.database import driver
from app.core.redis_client import redis

QUERY_SYNONYMS = {
    "authentication": [
        "auth", "authorization", "basic", "digest",
        "HTTPBasicAuth", "HTTPDigestAuth"
    ],
    "session": ["sessions", "Session", "cookies"],
    "request": ["requests", "PreparedRequest"],
    "headers": ["header", "request headers", "Authorization"],
    "response": ["responses", "Response"],
    "connection": ["adapter", "urllib3", "transport"],
    "error": ["exception", "HTTPError", "ConnectionError"],
    "retry": ["retries", "max_retries"],
}


def expand_query(query: str):
    terms = re.findall(r"[a-zA-Z_][a-zA-Z0-9_]*", query.lower())

    expanded_terms = list(terms)

    for term in terms:
        expanded_terms.extend(QUERY_SYNONYMS.get(term, []))

    return [term.lower() for term in expanded_terms]


def get_repository_files(repository: str):
    query = """
    MATCH (f:File {repository: $repository})
    WHERE f.content IS NOT NULL AND f.content <> ""
    RETURN f.path AS path, f.content AS content
    """

    with driver.session() as session:
        result = session.run(query, repository=repository)

        return [
            {
                "path": record["path"],
                "content": record["content"]
            }
            for record in result
        ]


def chunk_code(content: str, chunk_size: int = 1000, overlap: int = 200):
    chunks = []
    start = 0

    while start < len(content):
        end = start + chunk_size
        chunks.append(content[start:end])
        start += chunk_size - overlap

    return chunks


def retrieve_code(query: str, repository: str, top_k: int = 5):
    cache_input = f"{repository}:{query}:{top_k}"
    cache_hash = hashlib.sha256(cache_input.encode()).hexdigest()
    cache_key = f"repolens:retrieval:{cache_hash}"

    try:
       cached_results = redis.get(cache_key)

       if cached_results is not None:
            if isinstance(cached_results, str):
               cached_results = json.loads(cached_results)

            if isinstance(cached_results, list):
               return cached_results

    except Exception as e:
        print(f"Redis cache read failed: {e}")

    files = get_repository_files(repository)

    if not files:
        return []

    documents = []

    for file in files:
        chunks = chunk_code(file["content"])

        for index, chunk in enumerate(chunks):
            documents.append({
                "path": file["path"],
                "chunk_index": index,
                "content": chunk
            })

    tokenized_documents = [
        document["content"].lower().split()
        for document in documents
    ]

    bm25 = BM25Okapi(tokenized_documents)

    tokenized_query = expand_query(query)
    scores = bm25.get_scores(tokenized_query)

    ranked_indices = scores.argsort()[::-1][:top_k]

    results = []

    for index in ranked_indices:
        results.append({
            "path": documents[index]["path"],
            "chunk_index": documents[index]["chunk_index"],
            "content": documents[index]["content"],
            "score": float(scores[index])
        })

    try:
        redis.set(cache_key, results, ex=3600)

    except Exception as e:
        print(f"Redis cache write failed: {e}")

    return results
