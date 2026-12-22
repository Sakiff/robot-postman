"""Require a charging stop between A and B on the demo map."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

roads = sa.table(
    "roads",
    sa.column("origin", sa.String()),
    sa.column("destination", sa.String()),
    sa.column("cost", sa.Integer()),
)


def set_direct_cost(cost):
    for origin, destination in [("A", "B"), ("B", "A")]:
        op.execute(
            roads.update()
            .where(roads.c.origin == origin, roads.c.destination == destination)
            .values(cost=cost)
        )


def upgrade():
    set_direct_cost(22)


def downgrade():
    set_direct_cost(12)
