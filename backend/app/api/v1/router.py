from fastapi import APIRouter

from app.api.v1.endpoints import (
    audit_logs,
    auth,
    dashboard,
    executions,
    integrations,
    organizations,
    users,
    webhooks,
    workflows,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(organizations.router)
api_router.include_router(integrations.router)
api_router.include_router(workflows.router)
api_router.include_router(webhooks.router)
api_router.include_router(executions.router)
api_router.include_router(dashboard.router)
api_router.include_router(audit_logs.router)
