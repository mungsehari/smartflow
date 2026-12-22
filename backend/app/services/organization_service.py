import re
import secrets
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.organization import OrganizationMember
from app.models.user import User
from app.repositories.organization_repository import OrganizationRepository
from app.schemas.organization import (
    OrganizationCreate,
    OrganizationMemberRead,
    OrganizationRead,
)


def _slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    return slug or f"org-{secrets.token_hex(3)}"


class OrganizationService:
    """Business logic for organization creation, listing, and RBAC checks."""

    def __init__(self, db: Session) -> None:
        self.orgs = OrganizationRepository(db)

    def create_organization(self, user: User, payload: OrganizationCreate) -> OrganizationRead:
        base_slug = payload.slug or _slugify(payload.name)
        slug = base_slug
        if self.orgs.get_by_slug(slug):
            if payload.slug:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Organization slug is already taken.",
                )
            slug = f"{base_slug}-{secrets.token_hex(3)}"

        org, member = self.orgs.create_with_owner(
            name=payload.name,
            slug=slug,
            owner_user_id=user.id,
        )
        return OrganizationRead(
            id=org.id,
            name=org.name,
            slug=org.slug,
            created_at=org.created_at,
            role=member.role,
        )

    def list_my_organizations(self, user: User) -> list[OrganizationRead]:
        rows = self.orgs.list_user_organizations(user.id)
        return [
            OrganizationRead(
                id=org.id,
                name=org.name,
                slug=org.slug,
                created_at=org.created_at,
                role=role,
            )
            for org, role in rows
        ]

    def require_membership(self, org_id: UUID, user: User) -> OrganizationMember:
        org = self.orgs.get_by_id(org_id)
        if not org:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Organization not found.",
            )
        membership = self.orgs.get_membership(org_id, user.id)
        if not membership:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have access to this organization.",
            )
        return membership

    def get_organization(self, org_id: UUID, user: User) -> OrganizationRead:
        membership = self.require_membership(org_id, user)
        org = self.orgs.get_by_id(org_id)
        assert org is not None
        return OrganizationRead(
            id=org.id,
            name=org.name,
            slug=org.slug,
            created_at=org.created_at,
            role=membership.role,
        )

    def list_members(self, org_id: UUID, user: User) -> list[OrganizationMemberRead]:
        self.require_membership(org_id, user)
        members = self.orgs.list_members(org_id)
        return [
            OrganizationMemberRead(
                id=m.id,
                user_id=m.user_id,
                name=m.user.name,
                email=m.user.email,
                role=m.role,
                created_at=m.created_at,
            )
            for m in members
        ]
