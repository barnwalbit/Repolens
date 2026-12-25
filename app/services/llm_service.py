import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

MODEL = "openai/gpt-oss-120b"

def generate_answer(query: str, retrieved_chunks: list):
    if not retrieved_chunks:
        return "I couldn't find relevant code in this repository."

    context = ""

    for chunk in retrieved_chunks:
        context += f"""
File: {chunk['path']}
Chunk: {chunk['chunk_index']}

{chunk['content']}

---
"""

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are RepoLens, a codebase intelligence assistant. "
                    "Answer questions using only the provided source code. "
                    "Explain the relevant implementation clearly. "
                    "Mention file paths when referencing code. "
                    "If the context does not contain enough information, "
                    "say so instead of inventing details."
                )
            },
            {
                "role": "user",
                "content": f"""
Repository question:
{query}

Retrieved source code:
{context}

Answer the question using the retrieved code.
"""
            }
        ],
        temperature=0.2,
        max_completion_tokens=2500
    )

    return response.choices[0].message.content