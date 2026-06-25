import logging
from typing import Annotated

import httpx
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from .audit import audit_event
from .auth import current_user, require_role
from .db import AuditEvent, Service, SessionLocal, db_session, init_db
from . import keycloak_admin
from .schemas import MeOut, ServiceIn, ServiceOut

logging.basicConfig(level=logging.INFO, format="%(message)s")

app = FastAPI(title="Cyber Lab Portal API", version="0.2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3010"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

Db = Annotated[Session, Depends(db_session)]
User = Annotated[dict, Depends(current_user)]
Admin = Annotated[dict, Depends(require_role("admin", "admins"))]


DEFAULT_SERVICES = [
    {
        "id": "profile",
        "name": "Profil utilisateur",
        "url": "/",
        "description": "Session utilisateur et claims OIDC.",
        "category": "Compte",
        "status": "active",
        "required_roles": ["user"],
        "protected": False,
    },
    {
        "id": "legacy-app",
        "name": "Application legacy protegee",
        "url": "http://localhost:4180/",
        "description": "Application ancienne protegee par oauth2-proxy et Keycloak.",
        "category": "SSO",
        "status": "active",
        "required_roles": ["user"],
        "protected": True,
    },
    {
        "id": "audit-logs",
        "name": "Audit logs",
        "url": "#audit-logs",
        "description": "Vue web des evenements RBAC, acces API et decisions d'audit.",
        "category": "Supervision",
        "status": "active",
        "required_roles": ["admin"],
        "protected": True,
    },
    {
        "id": "user-admin",
        "name": "Gestion utilisateurs",
        "url": "#users",
        "description": "Administrer les comptes Keycloak et leurs roles RBAC.",
        "category": "Admin",
        "status": "active",
        "required_roles": ["admin"],
        "protected": True,
    },
]


def seed_services(db: Session) -> None:
    obsolete_ids = {"web-recon", "api-arena", "blue-team"}
    for service_id in obsolete_ids:
        service = db.get(Service, service_id)
        if service is not None:
            db.delete(service)
    for entry in DEFAULT_SERVICES:
        service = db.get(Service, entry["id"])
        if service is None:
            db.add(Service(**entry))
            continue
        for key, value in entry.items():
            setattr(service, key, value)
    db.commit()


@app.on_event("startup")
def startup() -> None:
    init_db()
    with SessionLocal() as db:
        seed_services(db)


@app.get("/health")
def health() -> dict:
    return {"ok": True}


@app.get("/me", response_model=MeOut)
def me(user: User, db: Db) -> dict:
    audit_event(db, "me.read", "allow", user=user)
    return {
        "sub": user["sub"],
        "email": user.get("email"),
        "name": user.get("name") or user.get("preferred_username"),
        "roles": user.get("roles") or [],
    }


@app.get("/services", response_model=list[ServiceOut])
def services(user: User, db: Db) -> list[Service]:
    roles = set(user.get("roles") or [])
    rows = db.query(Service).order_by(Service.category, Service.name).all()
    visible = [row for row in rows if roles.intersection(row.required_roles or [])]
    audit_event(
        db,
        "services.list",
        "allow",
        user=user,
        details={"visible": [row.id for row in visible]},
    )
    return visible


@app.get("/admin/services", response_model=list[ServiceOut])
def admin_services(user: Admin, db: Db) -> list[Service]:
    audit_event(db, "admin.services.list", "allow", user=user)
    return db.query(Service).order_by(Service.category, Service.name).all()


@app.post("/admin/services", response_model=ServiceOut)
def upsert_service(payload: ServiceIn, user: Admin, db: Db) -> Service:
    service = db.get(Service, payload.id)
    if service is None:
        service = Service(**payload.model_dump())
        db.add(service)
    else:
        for key, value in payload.model_dump().items():
            setattr(service, key, value)
    db.commit()
    db.refresh(service)
    audit_event(db, "admin.services.upsert", "allow", user=user, resource=service.id)
    return service


@app.get("/admin/audit")
def audit(user: Admin, db: Db) -> list[dict]:
    rows = db.query(AuditEvent).order_by(AuditEvent.id.desc()).limit(100).all()
    audit_event(db, "admin.audit.list", "allow", user=user)
    return [
        {
            "id": row.id,
            "event": row.event,
            "decision": row.decision,
            "actor_email": row.actor_email,
            "resource": row.resource,
            "details": row.details,
            "created_at": row.created_at,
        }
        for row in rows
    ]


@app.get("/admin/roles")
def admin_roles(user: Admin, db: Db) -> list[dict]:
    try:
        roles = keycloak_admin.realm_roles()
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=502, detail=f"keycloak roles error: {exc.response.status_code} {exc.response.text}") from exc
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"keycloak roles error: {exc}") from exc
    audit_event(db, "admin.roles.list", "allow", user=user)
    return roles


@app.get("/admin/users")
def admin_users(user: Admin, db: Db) -> list[dict]:
    try:
        users = keycloak_admin.list_users()
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=502, detail=f"keycloak users error: {exc.response.status_code} {exc.response.text}") from exc
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"keycloak users error: {exc}") from exc
    audit_event(db, "admin.users.list", "allow", user=user)
    return users


@app.post("/admin/users/{user_id}/roles/{role_name}")
def admin_add_role(user_id: str, role_name: str, user: Admin, db: Db) -> dict:
    try:
        keycloak_admin.add_realm_role(user_id, role_name)
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=502, detail=f"keycloak add role error: {exc.response.status_code} {exc.response.text}") from exc
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"keycloak add role error: {exc}") from exc
    audit_event(
        db,
        "admin.users.role.add",
        "allow",
        user=user,
        resource=user_id,
        details={"role": role_name},
    )
    return {"ok": True}


@app.delete("/admin/users/{user_id}/roles/{role_name}")
def admin_remove_role(user_id: str, role_name: str, user: Admin, db: Db) -> dict:
    try:
        keycloak_admin.remove_realm_role(user_id, role_name)
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=502, detail=f"keycloak remove role error: {exc.response.status_code} {exc.response.text}") from exc
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"keycloak remove role error: {exc}") from exc
    audit_event(
        db,
        "admin.users.role.remove",
        "allow",
        user=user,
        resource=user_id,
        details={"role": role_name},
    )
    return {"ok": True}


@app.post("/admin/users/{user_id}/require-totp")
def admin_require_totp(user_id: str, user: Admin, db: Db) -> dict:
    try:
        keycloak_admin.require_totp(user_id)
    except httpx.HTTPStatusError as exc:
        raise HTTPException(status_code=502, detail=f"keycloak require otp error: {exc.response.status_code} {exc.response.text}") from exc
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"keycloak require otp error: {exc}") from exc
    audit_event(
        db,
        "admin.users.require_totp",
        "allow",
        user=user,
        resource=user_id,
    )
    return {"ok": True}


@app.get("/admin/check")
def admin_check(user: User, db: Db) -> dict:
    roles = set(user.get("roles") or [])
    allowed = bool(roles.intersection({"admin", "admins"}))
    audit_event(db, "admin.check", "allow" if allowed else "deny", user=user)
    if not allowed:
        raise HTTPException(status_code=403, detail="admin role required")
    return {"ok": True}
