import logging
import json
from fastapi import APIRouter, HTTPException
from backend.config import settings
from backend.evaluation.ragas_evaluation import run_ragas_evaluation

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/evaluation", tags=["Evaluation"])

@router.get("/dataset")
async def get_dataset():
    """
    Returns the ground-truth QA dataset.
    """
    dataset_path = settings.BASE_DIR / "backend" / "evaluation" / "dataset.json"
    if not dataset_path.exists():
        raise HTTPException(status_code=404, detail="Evaluation dataset not found.")
        
    try:
        with open(dataset_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Error loading evaluation dataset: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to load dataset file.")

@router.post("/run")
async def run_evaluation():
    """
    Triggers the RAGAS metrics assessment run.
    """
    try:
        scores = run_ragas_evaluation()
        return scores
    except Exception as e:
        logger.error(f"Error executing RAGAS evaluation: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Evaluation failed: {str(e)}")
