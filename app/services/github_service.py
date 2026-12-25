
import httpx
import re
from app.services.code_parser import parse_python_file


GITHUB_API = "https://api.github.com"

IGNORED_DIRS = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    "dist",
    "build",
    ".next",
    ".idea"
}

ALLOWED_EXTENSIONS = {
    ".py",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".java",
    ".cpp",
    ".c",
    ".go",
    ".rs",
    ".h"
}


def parse_github_url(url: str):
    pattern = r"github\.com/([^/]+)/([^/]+)"
    match = re.search(pattern, url.strip())

    if not match:
        raise ValueError("Invalid GitHub repository URL")

    owner = match.group(1)
    repo = match.group(2).removesuffix(".git")

    if not re.fullmatch(r"[A-Za-z0-9_.-]+", owner):
        raise ValueError("Invalid repository owner")

    if not re.fullmatch(r"[A-Za-z0-9_.-]+", repo):
        raise ValueError("Invalid repository name")

    return owner, repo


async def fetch_repository(url: str):

    owner, repo = parse_github_url(url)

    headers = {
        "Accept": "application/vnd.github+json"
    }

    async with httpx.AsyncClient(
        timeout=30.0,
        follow_redirects=True
    ) as client:

        repo_response = await client.get(
            f"{GITHUB_API}/repos/{owner}/{repo}",
            headers=headers
        )

        repo_response.raise_for_status()

        repo_data = repo_response.json()

        branch = repo_data["default_branch"]

        tree_response = await client.get(
            f"{GITHUB_API}/repos/{owner}/{repo}/git/trees/{branch}",
            params={"recursive": "1"},
            headers=headers
        )

        tree_response.raise_for_status()

        tree_data = tree_response.json()

        files = []

        for item in tree_data.get("tree", []):

            if item["type"] != "blob":
                continue

            path = item["path"]
            parts = path.split("/")

            if any(part in IGNORED_DIRS for part in parts):
                continue

            extension = "." + path.rsplit(".", 1)[-1] \
                if "." in path.split("/")[-1] else ""

            if extension.lower() not in ALLOWED_EXTENSIONS:
                continue

            if item.get("size", 0) > 100_000:
                continue

            files.append({
                "path": path,
                "sha": item["sha"],
                "size": item.get("size", 0)
            })

        if len(files) > 100:
            files = files[:100]

        source_files = []

        for file in files:

            response = await client.get(
                f"https://raw.githubusercontent.com/"
                f"{owner}/{repo}/{branch}/{file['path']}"
            )

            if response.status_code != 200:
                continue

            file_data = {
                "path": file["path"],
                "size": file["size"],
                "content": response.text
            }

            if file["path"].endswith(".py"):
                file_data["analysis"] = parse_python_file(response.text)

            source_files.append(file_data)

        return {
            "repository": repo_data["full_name"],
            "description": repo_data.get("description"),
            "language": repo_data.get("language"),
            "stars": repo_data.get("stargazers_count"),
            "branch": branch,
            "total_files": len(source_files),
            "files": source_files
        }
