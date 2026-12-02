"""part.created_at — служебное поле для сортировки списка запчастей

В ER-схеме у запчасти нет created_at, но api.md требует сортировать списки
«новые сверху». Поле хранится в базе и наружу не отдаётся (docs/decisions.md).

Revision ID: 0002
Revises: 0001
Create Date: 2026-11-13 22:42:59.247814

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0002'
down_revision: Union[str, Sequence[str], None] = '0001'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    # 1. Добавляем колонку. У уже существующих запчастей значения нет, поэтому
    #    временно ставим DEFAULT CURRENT_TIMESTAMP (в SQLite это время в UTC —
    #    как и всё время в нашей базе).
    with op.batch_alter_table('part', schema=None) as batch_op:
        batch_op.add_column(sa.Column(
            'created_at', sa.DateTime(), nullable=False,
            server_default=sa.func.current_timestamp(),
        ))
        batch_op.create_index(batch_op.f('ix_part_created_at'), ['created_at'], unique=False)

    # 2. Убираем DEFAULT: дальше время всегда проставляет приложение (Clock).
    with op.batch_alter_table('part', schema=None) as batch_op:
        batch_op.alter_column('created_at', server_default=None)


def downgrade() -> None:
    """Downgrade schema."""
    with op.batch_alter_table('part', schema=None) as batch_op:
        batch_op.drop_index(batch_op.f('ix_part_created_at'))
        batch_op.drop_column('created_at')
