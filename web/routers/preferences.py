"""Reversible corrections, ordered future rules, and whole-day targets."""
from datetime import date, datetime, timezone
from typing import Literal
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field, StrictBool, field_validator
from core.classification import CATEGORIES
from web.services.timeline_service import get_timeline_service

router = APIRouter(prefix='/api/v1',tags=['Corrections and goals'])


class Correction(BaseModel):
    category: str
    is_work: StrictBool
    project: str | None = Field(None,max_length=120)

    @field_validator('category')
    @classmethod
    def category_allowed(cls, value):
        if value not in CATEGORIES[:6]:
            raise ValueError('Choose an activity category')
        return value


class Rule(Correction):
    process: str = Field(min_length=1,max_length=150)
    title_match: str = Field(min_length=1,max_length=500)
    priority: int = Field(0,ge=-100,le=100)
    enabled: StrictBool = True
    apply_history: StrictBool = False


class Goal(BaseModel):
    metric: Literal['work','deep_work','gaming']
    target_seconds: int = Field(ge=60,le=86400)


@router.put('/corrections/{target_date}/{block_id}')
def correct(target_date: date, block_id: str, correction: Correction):
    service = get_timeline_service()
    data = service.get_data_for_date(target_date.isoformat())
    block = next((b for b in (data or {}).get('timeline_blocks',[]) if b.get('id') == block_id),None)
    if not block or block.get('process') in ('System','AFK','Excluded'):
        raise HTTPException(404,'Editable activity interval not found')
    service.history.correct(target_date.isoformat(),block_id,correction.model_dump())
    service.invalidate_sessions()
    return {'saved':True,'audit_stale':True}


@router.delete('/corrections/{target_date}/{block_id}')
def undo(target_date: date, block_id: str):
    service=get_timeline_service()
    service.history.undo(target_date.isoformat(),block_id)
    service.invalidate_sessions()
    return {'undone':True,'audit_stale':True}


@router.get('/rules')
def list_rules():
    return get_timeline_service().history.list_items('rules')


@router.post('/rules')
def add_rule(rule: Rule):
    payload = rule.model_dump()
    if not rule.apply_history:
        payload['effective_from'] = datetime.now(timezone.utc).isoformat()
    service=get_timeline_service()
    id=service.history.put_item('rules',payload)
    service.invalidate_sessions()
    return {'id':id}


@router.delete('/rules/{rule_id}')
def delete_rule(rule_id: int):
    service=get_timeline_service()
    service.history.delete_item('rules',rule_id)
    service.invalidate_sessions()
    return {'deleted':True}


@router.get('/goals')
def list_goals():
    return get_timeline_service().history.list_items('goals')


@router.post('/goals')
def add_goal(goal: Goal):
    try:
        return {'id':get_timeline_service().history.save_goal(goal.model_dump())}
    except ValueError as error:
        raise HTTPException(409,str(error))


@router.delete('/goals/{goal_id}')
def delete_goal(goal_id: int):
    get_timeline_service().history.delete_item('goals',goal_id)
    return {'deleted':True}


@router.put('/goals/{goal_id}')
def edit_goal(goal_id: int, goal: Goal):
    try:
        saved=get_timeline_service().history.save_goal(goal.model_dump(),goal_id)
    except ValueError as error:
        raise HTTPException(409,str(error))
    if saved is None:
        raise HTTPException(404,'Goal not found')
    return {'saved':True}
