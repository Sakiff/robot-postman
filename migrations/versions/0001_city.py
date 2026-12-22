"""Create tables and seed the four-node demonstration map."""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    nodes = op.create_table(
        "nodes",
        sa.Column("name", sa.String(40), primary_key=True),
        sa.Column("charger", sa.Boolean(), nullable=False),
    )
    roads = op.create_table(
        "roads",
        sa.Column("origin", sa.String(40), sa.ForeignKey("nodes.name"), primary_key=True),
        sa.Column("destination", sa.String(40), sa.ForeignKey("nodes.name"), primary_key=True),
        sa.Column("cost", sa.Integer(), nullable=False),
        sa.CheckConstraint("cost > 0"),
    )
    op.create_table(
        "orders",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("origin", sa.String(40), sa.ForeignKey("nodes.name"), nullable=False),
        sa.Column("destination", sa.String(40), sa.ForeignKey("nodes.name"), nullable=False),
        sa.Column("energy", sa.Integer(), nullable=False),
        sa.Column("result", sa.Text(), nullable=False),
        sa.Column("found", sa.Boolean(), nullable=False),
    )
    op.bulk_insert(nodes, [{"name": n, "charger": n in ("C", "D")} for n in "ABCD"])
    op.bulk_insert(
        roads,
        [
            {"origin": a, "destination": b, "cost": c}
            for a, b, c in [
                ("A", "B", 12),
                ("A", "C", 10),
                ("C", "B", 21),
                ("A", "D", 8),
                ("D", "B", 18),
            ]
        ],
    )


def downgrade():
    op.drop_table("orders")
    op.drop_table("roads")
    op.drop_table("nodes")
