"""Deterministic rating-tier rule.

In the source snapshot the provider's total score equals Environment + Social +
Governance (to within 0.1 rounding), and the provider's tier is a threshold on
that total. Rebuilding the tier is therefore a rule, not a learned model.
"""

from dataclasses import dataclass

LOW_MAX = 20.0
MEDIUM_MAX = 30.0
# Provider scores are rounded to 0.1, so totals this close to a threshold can
# land on either side of it.
BOUNDARY_TOLERANCE = 0.15


@dataclass(frozen=True)
class RatingEstimate:
    total_score: float
    risk_level: str
    near_boundary: bool


def estimate_rating(environment: float, social: float, governance: float) -> RatingEstimate:
    total = round(environment + social + governance, 1)
    if total <= LOW_MAX:
        level = "Low"
    elif total <= MEDIUM_MAX:
        level = "Medium"
    else:
        level = "High"
    near = any(abs(total - edge) <= BOUNDARY_TOLERANCE for edge in (LOW_MAX, MEDIUM_MAX))
    return RatingEstimate(total, level, near)
