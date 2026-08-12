from fastapi import APIRouter, Depends, HTTPException, Query, status
from typing import List, Optional
from datetime import datetime

from app.models import (
    AlertRuleCreate, AlertRuleResponse, AlertEvent, UserResponse
)
from app.auth import get_current_user
from app.alerts import (
    create_rule, list_rules, get_rule, update_rule, delete_rule,
    list_events, acknowledge_event,
)

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.post("/rules", response_model=AlertRuleResponse, status_code=status.HTTP_201_CREATED)
async def add_alert_rule(rule: AlertRuleCreate, user: UserResponse = Depends(get_current_user)):
    return AlertRuleResponse(**create_rule(rule.model_dump()))


@router.get("/rules", response_model=List[AlertRuleResponse])
async def get_all_rules(user: UserResponse = Depends(get_current_user)):
    return [AlertRuleResponse(**r) for r in list_rules()]


@router.get("/rules/{rule_id}", response_model=AlertRuleResponse)
async def get_one_rule(rule_id: str, user: UserResponse = Depends(get_current_user)):
    rule = get_rule(rule_id)
    if not rule:
        raise HTTPException(404, "Rule not found")
    return AlertRuleResponse(**rule)


@router.put("/rules/{rule_id}", response_model=AlertRuleResponse)
async def update_alert_rule(rule_id: str, rule: AlertRuleCreate, user: UserResponse = Depends(get_current_user)):
    updated = update_rule(rule_id, rule.model_dump())
    if not updated:
        raise HTTPException(404, "Rule not found")
    return AlertRuleResponse(**updated)


@router.delete("/rules/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_alert_rule(rule_id: str, user: UserResponse = Depends(get_current_user)):
    if not delete_rule(rule_id):
        raise HTTPException(404, "Rule not found")


@router.get("/events", response_model=List[AlertEvent])
async def get_events(
    limit: int = Query(100, ge=1, le=1000),
    user: UserResponse = Depends(get_current_user),
):
    return [AlertEvent(**e) for e in list_events(limit)]


@router.post("/events/{event_id}/acknowledge", response_model=AlertEvent)
async def ack_event(event_id: str, user: UserResponse = Depends(get_current_user)):
    ev = acknowledge_event(event_id, by=user.email)
    if not ev:
        raise HTTPException(404, "Event not found")
    return AlertEvent(**ev)