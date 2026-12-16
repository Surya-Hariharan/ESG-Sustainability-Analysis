import logging

from fastapi import APIRouter, HTTPException, Query
from pydantic import ValidationError

from ..services.utility_peers import (
    SNAPSHOT_PATH,
    UtilityPeerResponse,
    UtilitySnapshot,
    compare_utilities,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/analytics/utilities", tags=["Utilities pilot"])


@router.get("/peers", response_model=UtilityPeerResponse)
def utility_peers(year: int | None = Query(default=None, ge=2010)):
    try:
        snapshot = UtilitySnapshot.model_validate_json(SNAPSHOT_PATH.read_bytes())
    except FileNotFoundError:
        raise HTTPException(status_code=503, detail="The local utilities snapshot has not been imported.")
    except (OSError, ValidationError):
        logger.exception("Could not read the utilities snapshot")
        raise HTTPException(status_code=503, detail="The local utilities snapshot is unavailable.")
    if not snapshot.years:
        raise HTTPException(status_code=503, detail="The local utilities snapshot has no reporting years.")
    if year is not None and year not in snapshot.years:
        raise HTTPException(status_code=404, detail=f"Reporting year {year} is unavailable in the pilot.")
    return compare_utilities(snapshot, year)
