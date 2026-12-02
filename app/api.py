from flask import Blueprint, jsonify
from flask_login import current_user, login_required

from .bank import balance_for
from .extensions import db
from .models import Competition, Team, competition_teams
from .security import team_required
from .scores import score_totals_by_team

api_bp = Blueprint("api", __name__, url_prefix="/api/v1")


@api_bp.get("/competitions")
def competitions():
    public_competitions = (
        Competition.query.filter(
            Competition.status.in_(("active", "paused")),
            Competition.is_archived.is_(False),
        )
        .order_by(Competition.name)
        .all()
    )
    return jsonify(
        competitions=[
            {
                "id": item.id,
                "name": item.name,
                "description": item.description,
                "status": item.status,
                "round_interval_seconds": item.interval_seconds,
                "round_number": item.round_number,
            }
            for item in public_competitions
        ]
    )


@api_bp.get("/competitions/<int:competition_id>/scoreboard")
def competition_scoreboard(competition_id):
    competition = db.session.get(Competition, competition_id)
    if (
        competition is None
        or competition.is_archived
        or competition.status not in {"active", "paused", "completed"}
    ):
        return jsonify(error="Competition not found or not publicly available."), 404

    hidden_team_ids = {
        team_id
        for (team_id,) in db.session.query(competition_teams.c.team_id).filter(
            competition_teams.c.competition_id == competition.id,
            competition_teams.c.hidden_from_scoreboard.is_(True),
        )
    }
    score_totals = score_totals_by_team(competition.id)
    standings = [
        (team.name, score_totals.get(team.id, 0))
        for team in competition.teams_with_accounts
        if team.id not in hidden_team_ids and team.id in score_totals
    ]
    standings.sort(key=lambda row: (-row[1], row[0].casefold()))
    return jsonify(
        competition={"id": competition.id, "name": competition.name},
        standings=[
            {"rank": rank, "team": name, "points": points}
            for rank, (name, points) in enumerate(standings, start=1)
        ],
    )


@api_bp.get("/me")
@login_required
def me():
    team = db.session.get(Team, current_user.team_id) if current_user.team_id else None
    return jsonify(
        username=current_user.username,
        role=current_user.role,
        team={"id": team.id, "name": team.name} if team else None,
    )


@api_bp.get("/me/bank")
@team_required
def my_bank():
    return jsonify(
        team_id=current_user.team_id,
        balance=format(balance_for(current_user.team_id), ".0f"),
        currency="USD",
    )
