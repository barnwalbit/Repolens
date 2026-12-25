from app.core.database import verify_connection

if verify_connection():
    print("Successfully connected to Neo4j!")