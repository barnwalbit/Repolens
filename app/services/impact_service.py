
from app.core.database import driver


def get_impact_analysis(repository: str, file_path: str):
    query = """
    MATCH (target:File {
        repository: $repository,
        path: $file_path
    })

    OPTIONAL MATCH (dependent:File)-[:IMPORTS*1..]->(target)

    RETURN DISTINCT dependent.path AS dependent_file
    """

    with driver.session() as session:
        result = session.run(
            query,
            repository=repository,
            file_path=file_path
        )

        return [
            record["dependent_file"]
            for record in result
            if record["dependent_file"] is not None
        ]
