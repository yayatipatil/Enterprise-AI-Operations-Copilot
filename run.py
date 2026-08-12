import uvicorn
import logging
from backend.config import settings
from backend.database.seed import generate_csv_datasets, seed_database

logger = logging.getLogger("run")

def main():
    # 1. Ensure project directories exist
    settings.ensure_directories()
    
    # 2. Seed CSVs and Database tables if they are empty
    print("Checking database status...")
    try:
        generate_csv_datasets()
        seed_database()
        print("Database ready and seeded.")
    except Exception as e:
        print(f"Warning: Database seeding failed: {e}. Attempting startup anyway.")

    # 3. Boot Uvicorn Server
    print(f"Starting server on http://{settings.HOST}:{settings.PORT}...")
    uvicorn.run(
        "backend.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=True,
        log_level=settings.LOG_LEVEL.lower()
    )

if __name__ == "__main__":
    main()