from fastapi import APIRouter, HTTPException, Response, status

from app.api.deps import CurrentUser, DbSession
from app.core.exceptions import (
    AlreadyReportedError,
    EventNotFoundError,
    OwnEventReportError,
)
from app.schemas.report import ReportCreate
from app.services import reports as reports_service

router = APIRouter(tags=["reports"])


@router.post("/events/{event_id}/reports", status_code=status.HTTP_201_CREATED)
def report_event(event_id: int, data: ReportCreate, user: CurrentUser, db: DbSession):
    try:
        reports_service.create_report(db, user, event_id, data)
    except EventNotFoundError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Evento não encontrado")
    except (AlreadyReportedError, OwnEventReportError) as exc:
        raise HTTPException(status.HTTP_409_CONFLICT, detail=str(exc))
    db.commit()
    return Response(status_code=status.HTTP_201_CREATED)
