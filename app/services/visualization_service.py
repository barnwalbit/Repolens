
from app.core.database import driver


def get_dependency_graph(repository: str):
    query = """
    MATCH (r:Repository {full_name: $repository})
          -[:CONTAINS]->(source:File)

    OPTIONAL MATCH (source)-[:IMPORTS]->(target:File)

    RETURN DISTINCT
        source.path AS source,
        target.path AS target
    """

    with driver.session() as session:
        records = session.run(
            query,
            repository=repository
        ).data()

    print("Repository:", repository)
    print("Records fetched:", len(records))

    nodes = set()
    edges = []

    for record in records:
        source = record["source"]
        target = record["target"]

        nodes.add(source)

        if target:
            nodes.add(target)
            edges.append({
                "source": source,
                "target": target
            })

    return {
        "nodes": [{"id": path} for path in sorted(nodes)],
        "edges": edges
    }
