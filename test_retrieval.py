from app.services.retrieval_service import retrieve_code

results = retrieve_code(
    query="How does the library handle HTTP authentication?",
    repository="psf/requests",
    top_k=5
)

for result in results:
    print("\nFile:", result["path"])
    print("Score:", result["score"])
    print(result["content"][:500])