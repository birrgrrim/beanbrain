"""baseline schema

Revision ID: 3817fe24fdf7
Revises: 
Create Date: 2026-03-21 15:33:53.424559

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '3817fe24fdf7'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create the schema as it was before Alembic. Databases older than that already have it."""
    if sa.inspect(op.get_bind()).has_table('coffees'):
        return

    op.create_table(
        'origins',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('name_en', sa.String(), nullable=False),
        sa.Column('name_uk', sa.String(), nullable=False),
        sa.Column('flag', sa.String()),
    )
    op.create_index('ix_origins_id', 'origins', ['id'])
    op.create_table(
        'roasteries',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('website', sa.String()),
        sa.Column('logo_url', sa.String()),
        sa.Column('is_active', sa.Boolean()),
        sa.UniqueConstraint('name'),
    )
    op.create_index('ix_roasteries_id', 'roasteries', ['id'])
    op.create_table(
        'descriptors',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('category', sa.String(), nullable=False),
        sa.UniqueConstraint('name'),
    )
    op.create_index('ix_descriptors_id', 'descriptors', ['id'])
    op.create_table(
        'tasters',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('name', sa.String(), nullable=False),
        sa.UniqueConstraint('name'),
    )
    op.create_index('ix_tasters_id', 'tasters', ['id'])
    op.create_table(
        'grinders',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('model', sa.String()),
        sa.Column('kind', sa.String()),
        sa.Column('is_default', sa.Boolean()),
    )
    op.create_index('ix_grinders_id', 'grinders', ['id'])
    op.create_table(
        'brew_setups',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('method_type', sa.String(), nullable=False),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('basket_grams', sa.Integer()),
        sa.Column('is_default', sa.Boolean()),
    )
    op.create_index('ix_brew_setups_id', 'brew_setups', ['id'])
    op.create_table(
        'coffees',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('name', sa.String(), nullable=False),
        sa.Column('roastery_id', sa.Integer(), nullable=False),
        sa.Column('origin_id', sa.Integer()),
        sa.Column('process', sa.String()),
        sa.Column('roast_level', sa.String()),
        sa.Column('roastery_url', sa.String()),
        sa.Column('image_url', sa.String()),
        sa.Column('score', sa.Float()),
        sa.Column('sweetness', sa.Integer()),
        sa.Column('acidity', sa.Integer()),
        sa.Column('bitterness', sa.Integer()),
        sa.Column('notes', sa.String()),
        sa.Column('roaster_comment', sa.JSON()),
        sa.Column('price', sa.Integer()),
        sa.Column('price_wholesale', sa.Integer()),
        sa.Column('in_stock', sa.Boolean()),
        sa.Column('in_store', sa.Boolean()),
        sa.Column('created_at', sa.DateTime()),
        sa.Column('updated_at', sa.DateTime()),
        sa.Column('fetched_at', sa.DateTime()),
        sa.ForeignKeyConstraint(['roastery_id'], ['roasteries.id']),
        sa.ForeignKeyConstraint(['origin_id'], ['origins.id']),
    )
    op.create_index('ix_coffees_id', 'coffees', ['id'])
    op.create_table(
        'reviews',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('coffee_id', sa.Integer(), nullable=False),
        sa.Column('taster_id', sa.Integer(), nullable=False),
        sa.Column('rating', sa.Integer(), nullable=False),
        sa.Column('comment', sa.String()),
        sa.Column('updated_at', sa.DateTime()),
        sa.ForeignKeyConstraint(['coffee_id'], ['coffees.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['taster_id'], ['tasters.id']),
        sa.UniqueConstraint('coffee_id', 'taster_id', name='uq_review_coffee_taster'),
    )
    op.create_index('ix_reviews_id', 'reviews', ['id'])
    op.create_table(
        'grinder_settings',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('coffee_id', sa.Integer(), nullable=False),
        sa.Column('grinder_id', sa.Integer(), nullable=False),
        sa.Column('brew_setup_id', sa.Integer(), nullable=False),
        sa.Column('setting', sa.Float(), nullable=False),
        sa.Column('notes', sa.String()),
        sa.ForeignKeyConstraint(['coffee_id'], ['coffees.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['grinder_id'], ['grinders.id']),
        sa.ForeignKeyConstraint(['brew_setup_id'], ['brew_setups.id']),
    )
    op.create_index('ix_grinder_settings_id', 'grinder_settings', ['id'])
    op.create_table(
        'coffee_descriptor',
        sa.Column('coffee_id', sa.Integer(), sa.ForeignKey('coffees.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('descriptor_id', sa.Integer(), sa.ForeignKey('descriptors.id'), primary_key=True),
    )
    op.create_table(
        'review_descriptor',
        sa.Column('review_id', sa.Integer(), sa.ForeignKey('reviews.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('descriptor_id', sa.Integer(), sa.ForeignKey('descriptors.id'), primary_key=True),
    )


def downgrade() -> None:
    """Baseline has no downgrade."""
