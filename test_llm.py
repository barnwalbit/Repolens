from app.services.retrieval_service import retrieve_code
from app.services.llm_service import generate_answer

query = "How does the library handle HTTP authentication?"

chunks = retrieve_code(
    query=query,
    repository="psf/requests",
    top_k=5
)

answer = generate_answer(query, chunks)

print("\nRepoLens Answer:\n")
print(answer)