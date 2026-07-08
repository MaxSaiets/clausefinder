"""indexes

Revision ID: 002
Revises: 001
Create Date: 2026-07-04 21:05:00.000000

"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = '002'
down_revision: Union[str, None] = '001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create GIN index for full text search
    op.execute('CREATE INDEX ix_clauses_tsv ON clauses USING GIN (tsv);')
    
    # Create HNSW index for vector cosine similarity
    op.execute('CREATE INDEX ix_clauses_embedding_hnsw ON clauses USING hnsw (embedding vector_cosine_ops);')


def downgrade() -> None:
    op.execute('DROP INDEX ix_clauses_embedding_hnsw;')
    op.execute('DROP INDEX ix_clauses_tsv;')
