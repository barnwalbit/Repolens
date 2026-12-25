from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, HttpUrl

from app.services.github_service import fetch_repository
from app.services.graph_service import store_repository
from app.services.impact_service import get_impact_analysis
from app.services.visualization_service import get_dependency_graph
from app.services.retrieval_service import retrieve_code
from app.services.llm_service import generate_answer

router = APIRouter(
    prefix="/api/repos",
    tags=["Repositories"]
)


class RepositoryRequest(BaseModel):
    url: HttpUrl


class QuestionRequest(BaseModel):
    repository: str
    question: str


@router.post("/analyze")
async def analyze_repository(request: RepositoryRequest):

    try:
        result = await fetch_repository(str(request.url))

        store_repository(result)

        return result

    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=str(e)
        )

    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Repository ingestion failed: {str(e)}"
        )


@router.get("/impact")
async def analyze_impact(repository: str, file_path: str):

    try:
        affected_files = get_impact_analysis(repository, file_path)

        return {
            "repository": repository,
            "changed_file": file_path,
            "affected_files": affected_files,
            "total_affected": len(affected_files)
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Impact analysis failed: {str(e)}"
        )


@router.get("/graph")
async def repository_graph(repository: str):

    try:
        return get_dependency_graph(repository)

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Graph retrieval failed: {str(e)}"
        )


@router.post("/ask")
async def ask_repository(request: QuestionRequest):

    try:
        chunks = retrieve_code(
            query=request.question,
            repository=request.repository,
            top_k=5
        )

        if not chunks:
            return {
                "repository": request.repository,
                "question": request.question,
                "answer": "No relevant code found in this repository.",
                "sources": []
            }

        answer = generate_answer(
            request.question,
            chunks
        )

        sources = [
            {
                "file": chunk["path"],
                "chunk_index": chunk["chunk_index"],
                "score": chunk["score"]
            }
            for chunk in chunks
        ]

        return {
            "repository": request.repository,
            "question": request.question,
            "answer": answer,
            "sources": sources
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Codebase Q&A failed: {str(e)}"
        )
