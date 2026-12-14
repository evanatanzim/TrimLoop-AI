"""Create the three core tables and vector extension."""
from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector

revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def timestamps():
    return [sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
            sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False)]


def upgrade():
    op.execute('CREATE EXTENSION IF NOT EXISTS vector')
    op.create_table('users',
        sa.Column('id', sa.Uuid(), primary_key=True),
        sa.Column('email', sa.String(255), nullable=False),
        sa.Column('full_name', sa.String(100), nullable=False),
        sa.Column('hashed_password', sa.String(255), nullable=False),
        sa.Column('role', sa.String(20), server_default='officer', nullable=False),
        sa.Column('is_active', sa.Boolean(), server_default='true', nullable=False),
        *timestamps(), sa.CheckConstraint("role in ('admin','officer')", name='user_role_valid'))
    op.create_index('ix_users_email', 'users', ['email'], unique=True)
    op.create_table('materials',
        sa.Column('id', sa.Uuid(), primary_key=True),
        sa.Column('material_code', sa.String(40), nullable=False),
        sa.Column('name', sa.String(120), nullable=False),
        sa.Column('category', sa.String(40), nullable=False),
        sa.Column('specification', sa.String(120), nullable=False),
        sa.Column('colour', sa.String(60), nullable=False),
        sa.Column('quantity', sa.Numeric(14, 3), nullable=False),
        sa.Column('unit', sa.String(10), nullable=False),
        sa.Column('unit_cost', sa.Numeric(12, 2), nullable=False),
        sa.Column('buyer', sa.String(100), nullable=False),
        sa.Column('ownership', sa.String(20), nullable=False),
        sa.Column('restriction', sa.String(20), nullable=False),
        sa.Column('quality_status', sa.String(20), nullable=False),
        sa.Column('warehouse_location', sa.String(80), nullable=False),
        sa.Column('source_order', sa.String(80), nullable=False),
        *timestamps(),
        sa.CheckConstraint('quantity >= 0', name='material_quantity_valid'),
        sa.CheckConstraint('unit_cost >= 0', name='material_cost_valid'),
        sa.CheckConstraint("unit in ('pcs','metre','cone')", name='material_unit_valid'),
        sa.CheckConstraint("ownership in ('factory','buyer','unknown')", name='material_owner_valid'),
        sa.CheckConstraint("restriction in ('allowed','restricted','unknown')", name='material_restriction_valid'),
        sa.CheckConstraint("quality_status in ('approved','pending','rejected')", name='material_quality_valid'))
    op.create_index('ix_materials_material_code', 'materials', ['material_code'], unique=True)
    op.create_index('ix_materials_category', 'materials', ['category'])
    op.create_table('knowledge_chunks',
        sa.Column('id', sa.Uuid(), primary_key=True),
        sa.Column('source', sa.String(200), nullable=False),
        sa.Column('chunk_index', sa.Integer(), nullable=False),
        sa.Column('title', sa.String(200), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('embedding_model', sa.String(100), nullable=False),
        sa.Column('embedding', Vector(768), nullable=False),
        *timestamps(), sa.UniqueConstraint('source', 'chunk_index', name='knowledge_source_chunk_unique'))


def downgrade():
    op.drop_table('knowledge_chunks')
    op.drop_table('materials')
    op.drop_table('users')
