"""add_provider_type_license_fields

Revision ID: ad64db52be94
Revises: ef6dcf6c483d
Create Date: 2026-06-30 13:24:39.129862

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = 'ad64db52be94'
down_revision: Union[str, None] = 'ef6dcf6c483d'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    providertype = sa.Enum('center', 'female', 'male', name='providertype')
    providertype.create(op.get_bind(), checkfirst=True)
    op.add_column('providers', sa.Column('provider_type', providertype, nullable=False, server_default='female'))
    op.add_column('providers', sa.Column('has_cosmetology_license', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('providers', sa.Column('has_business_permit', sa.Boolean(), nullable=False, server_default='false'))
    op.add_column('providers', sa.Column('phone', sa.String(length=20), nullable=True))


def downgrade() -> None:
    op.drop_column('providers', 'phone')
    op.drop_column('providers', 'has_business_permit')
    op.drop_column('providers', 'has_cosmetology_license')
    op.drop_column('providers', 'provider_type')
    sa.Enum(name='providertype').drop(op.get_bind(), checkfirst=True)
