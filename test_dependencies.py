
from app.services.graph_service import store_repository

sample_repository = {
    "repository": "test/dependencies",
    "description": "Testing file dependencies",
    "language": "Python",
    "stars": 10,
    "files": [
        {
            "path": "main.py",
            "size": 100,
            "content": "from utils import helper\n"
        },
        {
            "path": "utils.py",
            "size": 100,
            "content": "def helper(): pass\n"
        }
    ]
}

store_repository(sample_repository)

print("Dependency graph created successfully!")
