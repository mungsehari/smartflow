from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.organization import Organization, OrganizationMember, OrganizationRole


class OrganizationRepository:
    """Data access operations for Organization and OrganizationMember entities."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, org_id: UUID) -> Organization | None:
        return self.db.scalar(select(Organization).where(Organization.id == org_id))

    def get_by_slug(self, slug: str) -> Organization | None:
        return self.db.scalar(select(Organization).where(Organization.slug == slug))

    def get_membership(self, org_id: UUID, user_id: UUID) -> OrganizationMember | None:
        return self.db.scalar(
            select(OrganizationMember).where(
                OrganizationMember.organization_id == org_id,
                OrganizationMember.user_id == user_id,
            )
        )

    def list_user_organizations(self, user_id: UUID) -> list[tuple[Organization, OrganizationRole]]:
        stmt = (
            select(Organization, OrganizationMember.role)
            .join(OrganizationMember, OrganizationMember.organization_id == Organization.id)
            .where(OrganizationMember.user_id == user_id)
            .order_by(Organization.created_at.desc())
        )
        return list(self.db.execute(stmt).all())

    def list_members(self, org_id: UUID) -> list[OrganizationMember]:
        stmt = (
            select(OrganizationMember)
            .options(joinedload(OrganizationMember.user))
            .where(OrganizationMember.organization_id == org_id)
            .order_by(OrganizationMember.created_at.asc())
        )
        return list(self.db.scalars(stmt).all())

    def create_with_owner(
        self, *, name: str, slug: str, owner_user_id: UUID
    ) -> tuple[Organization, OrganizationMember]:
        org = Organization(name=name.strip(), slug=slug)
        self.db.add(org)
        self.db.flush()

        member = OrganizationMember(
            organization_id=org.id,
            user_id=owner_user_id,
            role=OrganizationRole.OWNER,
        )
        self.db.add(member)
        self.db.commit()
        self.db.refresh(org)
        self.db.refresh(member)
        return org, member
