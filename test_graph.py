
from app.services.graph_service import store_repository

sample_repository = {
    "repository": "test/sample",
    "description": "Testing RepoLens graph storage",
    "language": "Python",
    "stars": 100,
    "files": [
        {"path": "main.py", "size": 200},
        {"path": "utils.py", "size": 150},
        {"path": "models.py", "size": 300}
    ]
}

store_repository(sample_repository)

print("Repository graph created successfully!")
