from datetime import datetime
from fastapi import HTTPException, Query


def validate_date(value):
    if value and value != 'today':
        try:
            datetime.strptime(value,'%Y-%m-%d')
        except ValueError:
            raise HTTPException(422,'Invalid calendar date')
    return value


def query_scope(start: str | None = None, end: str | None = None, category: str | None = None, app: str | None = None):
    try:
        values = [datetime.fromisoformat(v) for v in (start,end) if v]
        if any(v.tzinfo is None for v in values):
            raise ValueError()
        if start and end and values[1] <= values[0]:
            raise ValueError()
    except ValueError:
        raise HTTPException(422,"Range requires ordered ISO timestamps with timezone offsets")
    return {"start":start, "end":end, "category":category, "app":app}
