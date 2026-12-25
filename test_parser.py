from app.services.code_parser import parse_python_file

sample_code = """
import os
from pathlib import Path

class FileManager:
    def read_file(self, path):
        return Path(path).read_text()

def main():
    print("Hello")
"""

result = parse_python_file(sample_code)
print(result)