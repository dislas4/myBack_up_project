from fastapi import APIRouter
from pydantic import BaseModel

from src.pricing.indicative_pricing import compute_indicative_cost


router = APIRouter()


class PricingRequest(BaseModel):
    garanties: list[dict]
    scenario: dict | None = None


@router.post('/')
def pricing(req: PricingRequest):
    return compute_indicative_cost(req.garanties, req.scenario)