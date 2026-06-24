from datetime import datetime

from app.extensions import db
from app.models.activity import Activity


class ActivityIngestionService:
    """
    The single entry point for getting activity into the system, whether it
    comes from a real future integration, the synthetic simulator, or a
    manual API call. Anything that needs to record an activity event goes
    through here rather than constructing Activity rows directly elsewhere.
    """

    def __init__(self, session=None):
        self.session = session or db.session

    def ingest_event(self, employee_id, activity_type, occurred_at=None,
                      resource=None, source_ip=None, raw_metadata=None):
        event = Activity(
            employee_id=employee_id,
            activity_type=activity_type,
            resource=resource,
            source_ip=source_ip,
            occurred_at=occurred_at or datetime.utcnow(),
            raw_metadata=raw_metadata,
        )
        self.session.add(event)
        self.session.commit()
        return event

    def bulk_ingest(self, events):
        """events: list of dicts with the same keys as ingest_event's params."""
        objs = [
            Activity(
                employee_id=e["employee_id"],
                activity_type=e["activity_type"],
                resource=e.get("resource"),
                source_ip=e.get("source_ip"),
                occurred_at=e.get("occurred_at") or datetime.utcnow(),
                raw_metadata=e.get("raw_metadata"),
            )
            for e in events
        ]
        self.session.bulk_save_objects(objs)
        self.session.commit()
        return len(objs)
