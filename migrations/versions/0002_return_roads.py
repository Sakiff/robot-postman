"""Add return roads to the demonstration map."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

RETURN_ROADS = [
    ("B", "A", 12),
    ("B", "C", 15),
    ("B", "D", 18),
    ("C", "A", 10),
    ("D", "A", 8),
]

roads = sa.table(
    "roads",
    sa.column("origin", sa.String()),
    sa.column("destination", sa.String()),
    sa.column("cost", sa.Integer()),
)


def upgrade():
    op.bulk_insert(
        roads,
        [
            {"origin": origin, "destination": destination, "cost": cost}
            for origin, destination, cost in RETURN_ROADS
        ],
    )


def downgrade():
    for origin, destination, _ in RETURN_ROADS:
        op.execute(
            roads.delete().where(roads.c.origin == origin, roads.c.destination == destination)
        )
