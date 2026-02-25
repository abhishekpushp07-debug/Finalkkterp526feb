"""
Support Ticket System — ISOLATED from main ERP
Two namespaces:
  /api/support/*     → Company users (create/view own tickets)
  /api/ceo/support/* → CEO only (view all, respond, manage)

Collection: ceo_support_tickets (NEW, no touch to existing)
"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, timezone, timedelta
import uuid

from deps import db, get_current_user, require_ceo

router = APIRouter(tags=["Support Tickets"])
IST = timezone(timedelta(hours=5, minutes=30))

def _ist_now() -> str:
    return datetime.now(IST).isoformat()

# ═══════════════════════════════════════════════════════════════════════════
# MODELS
# ═══════════════════════════════════════════════════════════════════════════

class TicketCreate(BaseModel):
    subject: str
    message: str
    category: Optional[str] = "general"  # general|billing|bug|feature|urgent

class TicketReply(BaseModel):
    message: str

class TicketUpdate(BaseModel):
    status: Optional[str] = None      # open|in_progress|resolved|closed
    priority: Optional[str] = None    # low|medium|high|critical
    assigned_to: Optional[str] = None
    internal_note: Optional[str] = None


# ═══════════════════════════════════════════════════════════════════════════
# COMPANY USER ENDPOINTS — /api/support/*
# Company users can ONLY see/create tickets for their own company
# ═══════════════════════════════════════════════════════════════════════════

@router.post("/api/support/tickets")
async def create_ticket(body: TicketCreate, user: dict = Depends(get_current_user)):
    """Company user creates a support ticket."""
    # Block CEO from using company endpoints
    if user.get("is_ceo"):
        raise HTTPException(403, "CEO cannot create company tickets. Use /api/ceo/support/*")
    
    ticket_id = str(uuid.uuid4())
    ticket = {
        "id": ticket_id,
        "company_id": user.get("company_id"),
        "company_name": user.get("company_name", ""),
        "created_by": user.get("name", ""),
        "created_by_phone": user.get("phone", ""),
        "subject": body.subject,
        "category": body.category or "general",
        "status": "open",
        "priority": "medium",
        "messages": [
            {
                "id": str(uuid.uuid4()),
                "sender": "company",
                "sender_name": user.get("name", ""),
                "message": body.message,
                "timestamp": _ist_now(),
            }
        ],
        "created_at": _ist_now(),
        "updated_at": _ist_now(),
        "resolved_at": None,
        "assigned_to": None,
        "internal_notes": [],
    }
    await db.ceo_support_tickets.insert_one(ticket)
    ticket.pop("_id", None)
    return {"message": "Ticket created", "ticket_id": ticket_id, "status": "open"}


@router.get("/api/support/tickets")
async def list_my_tickets(
    status: Optional[str] = None,
    limit: int = 20,
    user: dict = Depends(get_current_user)
):
    """Company user lists their own tickets ONLY."""
    if user.get("is_ceo"):
        raise HTTPException(403, "CEO cannot access company endpoints. Use /api/ceo/support/*")
    
    q = {"company_id": user.get("company_id")}
    if status:
        q["status"] = status
    
    tickets = await db.ceo_support_tickets.find(
        q,
        {"_id": 0, "id": 1, "subject": 1, "category": 1, "status": 1, 
         "priority": 1, "created_at": 1, "updated_at": 1}
    ).sort("updated_at", -1).limit(limit).to_list(limit)
    
    return {"tickets": tickets, "total": len(tickets)}


@router.get("/api/support/tickets/{ticket_id}")
async def get_my_ticket(ticket_id: str, user: dict = Depends(get_current_user)):
    """Company user views a specific ticket (must be their company's)."""
    if user.get("is_ceo"):
        raise HTTPException(403, "CEO cannot access company endpoints. Use /api/ceo/support/*")
    
    ticket = await db.ceo_support_tickets.find_one(
        {"id": ticket_id, "company_id": user.get("company_id")},
        {"_id": 0, "internal_notes": 0}  # Hide internal notes from company
    )
    if not ticket:
        raise HTTPException(404, "Ticket not found or access denied")
    
    return ticket


@router.post("/api/support/tickets/{ticket_id}/reply")
async def reply_to_ticket(
    ticket_id: str,
    body: TicketReply,
    user: dict = Depends(get_current_user)
):
    """Company user adds a reply to their ticket."""
    if user.get("is_ceo"):
        raise HTTPException(403, "CEO cannot access company endpoints. Use /api/ceo/support/*")
    
    ticket = await db.ceo_support_tickets.find_one(
        {"id": ticket_id, "company_id": user.get("company_id")},
        {"_id": 0, "id": 1, "status": 1}
    )
    if not ticket:
        raise HTTPException(404, "Ticket not found or access denied")
    
    if ticket.get("status") == "closed":
        raise HTTPException(400, "Cannot reply to a closed ticket")
    
    reply = {
        "id": str(uuid.uuid4()),
        "sender": "company",
        "sender_name": user.get("name", ""),
        "message": body.message,
        "timestamp": _ist_now(),
    }
    
    await db.ceo_support_tickets.update_one(
        {"id": ticket_id},
        {
            "$push": {"messages": reply},
            "$set": {"updated_at": _ist_now(), "status": "open"}  # Re-open if was resolved
        }
    )
    
    return {"message": "Reply added", "ticket_id": ticket_id}


# ═══════════════════════════════════════════════════════════════════════════
# CEO ENDPOINTS — /api/ceo/support/*
# CEO can view ALL tickets across all companies
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/api/ceo/support/tickets")
async def ceo_list_all_tickets(
    company_id: Optional[str] = None,
    status: Optional[str] = None,
    priority: Optional[str] = None,
    category: Optional[str] = None,
    limit: int = 50,
    ceo: dict = Depends(require_ceo)
):
    """CEO views ALL support tickets with filters."""
    q = {}
    if company_id:
        q["company_id"] = company_id
    if status:
        q["status"] = status
    if priority:
        q["priority"] = priority
    if category:
        q["category"] = category
    
    tickets = await db.ceo_support_tickets.find(
        q,
        {"_id": 0}
    ).sort("updated_at", -1).limit(limit).to_list(limit)
    
    # Stats
    total = await db.ceo_support_tickets.count_documents({})
    open_count = await db.ceo_support_tickets.count_documents({"status": "open"})
    in_progress = await db.ceo_support_tickets.count_documents({"status": "in_progress"})
    
    return {
        "tickets": tickets,
        "total": len(tickets),
        "stats": {
            "total_tickets": total,
            "open": open_count,
            "in_progress": in_progress,
        }
    }


@router.get("/api/ceo/support/tickets/{ticket_id}")
async def ceo_get_ticket(ticket_id: str, ceo: dict = Depends(require_ceo)):
    """CEO views a specific ticket with all details including internal notes."""
    ticket = await db.ceo_support_tickets.find_one({"id": ticket_id}, {"_id": 0})
    if not ticket:
        raise HTTPException(404, "Ticket not found")
    return ticket


@router.post("/api/ceo/support/tickets/{ticket_id}/reply")
async def ceo_reply_to_ticket(
    ticket_id: str,
    body: TicketReply,
    ceo: dict = Depends(require_ceo)
):
    """CEO replies to a ticket (visible to company)."""
    ticket = await db.ceo_support_tickets.find_one({"id": ticket_id}, {"_id": 0, "id": 1})
    if not ticket:
        raise HTTPException(404, "Ticket not found")
    
    reply = {
        "id": str(uuid.uuid4()),
        "sender": "ceo",
        "sender_name": ceo.get("name", "SitePe Support"),
        "message": body.message,
        "timestamp": _ist_now(),
    }
    
    await db.ceo_support_tickets.update_one(
        {"id": ticket_id},
        {
            "$push": {"messages": reply},
            "$set": {"updated_at": _ist_now(), "status": "in_progress"}
        }
    )
    
    return {"message": "Reply sent", "ticket_id": ticket_id}


@router.patch("/api/ceo/support/tickets/{ticket_id}")
async def ceo_update_ticket(
    ticket_id: str,
    body: TicketUpdate,
    ceo: dict = Depends(require_ceo)
):
    """CEO updates ticket status, priority, assignment."""
    ticket = await db.ceo_support_tickets.find_one({"id": ticket_id}, {"_id": 0})
    if not ticket:
        raise HTTPException(404, "Ticket not found")
    
    update = {"updated_at": _ist_now()}
    
    if body.status:
        if body.status not in ["open", "in_progress", "resolved", "closed"]:
            raise HTTPException(400, "Invalid status")
        update["status"] = body.status
        if body.status == "resolved":
            update["resolved_at"] = _ist_now()
    
    if body.priority:
        if body.priority not in ["low", "medium", "high", "critical"]:
            raise HTTPException(400, "Invalid priority")
        update["priority"] = body.priority
    
    if body.assigned_to is not None:
        update["assigned_to"] = body.assigned_to
    
    if body.internal_note:
        # Internal notes are CEO-only, not visible to company
        note = {
            "id": str(uuid.uuid4()),
            "note": body.internal_note,
            "by": ceo.get("name", "CEO"),
            "timestamp": _ist_now(),
        }
        await db.ceo_support_tickets.update_one(
            {"id": ticket_id},
            {"$push": {"internal_notes": note}}
        )
    
    await db.ceo_support_tickets.update_one({"id": ticket_id}, {"$set": update})
    
    return {"message": "Ticket updated", "ticket_id": ticket_id, "changes": update}


@router.get("/api/ceo/support/stats")
async def ceo_support_stats(ceo: dict = Depends(require_ceo)):
    """CEO dashboard stats for support tickets."""
    import asyncio
    
    total, open_c, in_prog, resolved, closed, critical = await asyncio.gather(
        db.ceo_support_tickets.count_documents({}),
        db.ceo_support_tickets.count_documents({"status": "open"}),
        db.ceo_support_tickets.count_documents({"status": "in_progress"}),
        db.ceo_support_tickets.count_documents({"status": "resolved"}),
        db.ceo_support_tickets.count_documents({"status": "closed"}),
        db.ceo_support_tickets.count_documents({"priority": "critical", "status": {"$ne": "closed"}}),
    )
    
    # Companies with open tickets
    companies_with_tickets = await db.ceo_support_tickets.distinct(
        "company_id", {"status": {"$in": ["open", "in_progress"]}}
    )
    
    # Recent tickets (last 7 days)
    seven_ago = (datetime.now(IST) - timedelta(days=7)).isoformat()
    recent = await db.ceo_support_tickets.count_documents({"created_at": {"$gte": seven_ago}})
    
    return {
        "total_tickets": total,
        "by_status": {
            "open": open_c,
            "in_progress": in_prog,
            "resolved": resolved,
            "closed": closed,
        },
        "critical_open": critical,
        "companies_with_open_tickets": len(companies_with_tickets),
        "new_last_7_days": recent,
    }
