# RepoLens — AI-Powered Codebase Intelligence

RepoLens is an AI-powered codebase analysis platform that helps developers understand unfamiliar repositories. It analyzes source code, builds dependency graphs, identifies relationships between files, and answers natural-language questions using the repository's actual code.

**Live Demo:** https://repolens-six-chi.vercel.app/  
**Backend API:** https://repolens-backend-1085448809591.asia-south1.run.app  
**GitHub:** https://github.com/barnwalbit/Repolens

## Features

- **GitHub Repository Analysis:** Import public GitHub repositories and retrieve their source files.
- **Dependency Visualization:** Explore file relationships and import dependencies through an interactive graph.
- **Code Exploration:** Select individual files to inspect their dependencies and dependent files.
- **Codebase Q&A:** Ask natural-language questions and receive answers grounded in retrieved source code.
- **Hybrid Code Retrieval:** Use BM25-based retrieval with query expansion to find relevant code snippets.
- **Redis Caching:** Cache retrieval results to reduce repeated computation and improve response times.
- **Source References:** Answers include relevant file paths to help developers verify the explanations.

## Tech Stack

| Component | Technologies |
|---|---|
| Frontend | React, Vite, React Flow |
| Graph Layout | ELK.js |
| Backend | Python, FastAPI |
| Code Parsing | Tree-sitter |
| Graph Database | Neo4j AuraDB |
| Retrieval | BM25, Rank-BM25 |
| LLM | Groq API |
| Caching | Upstash Redis |
| Deployment | Vercel, Google Cloud Run |

## Architecture

1. Fetch repository files through the GitHub API.
2. Parse source code and extract structural information using Tree-sitter.
3. Store files and import relationships in Neo4j.
4. Visualize dependencies through an interactive graph.
5. Retrieve relevant code using BM25 and generate contextual answers with an LLM.
6. Cache retrieval results using Redis.

## Project Structure

```text
RepoLens/
├── app/
│   ├── core/
│   │   ├── database.py
│   │   └── redis_client.py
│   ├── routers/
│   │   └── repos.py
│   ├── services/
│   │   ├── github_service.py
│   │   ├── code_parser.py
│   │   ├── graph_service.py
│   │   ├── impact_service.py
│   │   ├── retrieval_service.py
│   │   └── llm_service.py
│   └── main.py
├── frontend/
├── requirements.txt
├── Dockerfile
└── README.md
```

## Running Locally

### Prerequisites

- Python 3.12+
- Node.js and npm
- Neo4j AuraDB instance
- Upstash Redis database
- Groq API key

### 1. Clone the repository

```bash
git clone https://github.com/barnwalbit/Repolens.git
cd Repolens
```

### 2. Set up the backend

Create and activate a virtual environment:

```bash
python -m venv .venv
.venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Create a `.env` file in the project root:

```env
NEO4J_URI=your_neo4j_uri
NEO4J_USERNAME=your_neo4j_username
NEO4J_PASSWORD=your_neo4j_password

UPSTASH_REDIS_REST_URL=your_upstash_url
UPSTASH_REDIS_REST_TOKEN=your_upstash_token

GROQ_API_KEY=your_groq_api_key
```

Start the backend:

```bash
uvicorn app.main:app --reload
```

API documentation is available at `http://127.0.0.1:8000/docs`.

### 3. Set up the frontend

Open another terminal:

```bash
cd frontend
npm install
npm run dev
```

Vite starts the frontend development server, typically at `http://localhost:5173`.

## Deployment

- **Frontend:** Deployed on Vercel.
- **Backend:** Deployed on Google Cloud Run.
- **Graph Database:** Neo4j AuraDB.
- **Cache:** Upstash Redis.

Built to make understanding large and unfamiliar codebases easier.