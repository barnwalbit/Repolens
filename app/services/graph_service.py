
import ast

from app.core.database import driver


def get_module_map(files):
    module_map = {}

    for file in files:
        path = file["path"]

        if not path.endswith(".py"):
            continue

        module = path[:-3].replace("/", ".")

        if module.endswith(".__init__"):
            module = module[:-9]

        module_map[module] = path

    return module_map


def resolve_imports(files, module_map):
    dependencies = []

    for file in files:
        path = file["path"]

        if not path.endswith(".py"):
            continue

        try:
            tree = ast.parse(file.get("content", ""))
        except SyntaxError:
            continue

        current_module = path[:-3].replace("/", ".")

        if current_module.endswith(".__init__"):
            current_package = current_module[:-9]
        else:
            current_package = current_module.rpartition(".")[0]

        for node in ast.walk(tree):

            if isinstance(node, ast.Import):
                for alias in node.names:
                    target = module_map.get(alias.name)

                    if target and target != path:
                        dependencies.append({
                            "source": path,
                            "target": target
                        })

            elif isinstance(node, ast.ImportFrom):
                if node.level > 0:
                    parts = current_package.split(".") if current_package else []
                    parts = parts[:len(parts) - node.level + 1]
                    base = ".".join(parts)

                    module = ".".join(
                        filter(None, [base, node.module])
                    )
                else:
                    module = node.module or ""

                candidates = [module]

                for alias in node.names:
                    if alias.name != "*":
                        candidates.append(
                            ".".join(filter(None, [module, alias.name]))
                        )

                for candidate in candidates:
                    target = module_map.get(candidate)

                    if target and target != path:
                        dependencies.append({
                            "source": path,
                            "target": target
                        })

    return dependencies


def store_repository(repository_data: dict):
    repository_name = repository_data["repository"]
    files = repository_data.get("files", [])

    module_map = get_module_map(files)
    dependencies = resolve_imports(files, module_map)

    with driver.session() as session:
        session.execute_write(
            _create_repository_graph,
            repository_name,
            repository_data,
            dependencies
        )


def _create_repository_graph(tx, repository_name, repository_data, dependencies):
    tx.run(
        """
        MERGE (r:Repository {full_name: $repository})
        SET r.description = $description,
            r.language = $language,
            r.stars = $stars
        """,
        repository=repository_name,
        description=repository_data.get("description"),
        language=repository_data.get("language"),
        stars=repository_data.get("stars")
    )

    files = [
        {
            "path": file["path"],
            "size": file.get("size", 0),
            "content": file.get("content", "")
        }
        for file in repository_data.get("files", [])
    ]

    tx.run(
        """
        MATCH (r:Repository {full_name: $repository})
        UNWIND $files AS file
        MERGE (f:File {
            repository: $repository,
            path: file.path
        })
        SET f.size = file.size,
            f.content=file.content
        MERGE (r)-[:CONTAINS]->(f)
        """,
        repository=repository_name,
        files=files
    )

    tx.run(
        """
        UNWIND $dependencies AS dependency
        MATCH (source:File {
            repository: $repository,
            path: dependency.source
        })
        MATCH (target:File {
            repository: $repository,
            path: dependency.target
        })
        MERGE (source)-[:IMPORTS]->(target)
        """,
        repository=repository_name,
        dependencies=dependencies
    )
