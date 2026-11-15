from sqlalchemy import func

from .extensions import db
from .models import ScoreAdjustment, ScoreResult, ScoreRound


def score_totals_by_team(competition_id):
    result_totals = (
        db.session.query(
            ScoreResult.team_id,
            func.sum(ScoreResult.points),
        )
        .join(ScoreRound, ScoreResult.round_id == ScoreRound.id)
        .filter(
            ScoreRound.competition_id == competition_id,
            ScoreRound.status == "completed",
        )
        .group_by(ScoreResult.team_id)
        .all()
    )
    adjustment_totals = (
        db.session.query(
            ScoreAdjustment.team_id,
            func.sum(ScoreAdjustment.amount),
        )
        .filter(ScoreAdjustment.competition_id == competition_id)
        .group_by(ScoreAdjustment.team_id)
        .all()
    )
    totals = {team_id: points for team_id, points in result_totals}
    for team_id, amount in adjustment_totals:
        totals[team_id] = totals.get(team_id, 0) + amount
    return totals
