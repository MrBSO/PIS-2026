from alembic import op
import sqlalchemy as sa

def upgrade():
    op.create_table(
        "bookings",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("user_email", sa.String(255), nullable=False),
        sa.Column("auditorium_id", sa.String(50), nullable=False),
        sa.Column("start_time", sa.DateTime(), nullable=False),
        sa.Column("end_time", sa.DateTime(), nullable=False),
        sa.Column("status", sa.Enum("pending", "confirmed", "cancelled", "expired", name="booking_status"), nullable=False),
        sa.Column("purpose", sa.String(500), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint("id")
    )
    
    op.create_table(
        "slots",
        sa.Column("id", sa.UUID(), nullable=False),
        sa.Column("auditorium_id", sa.String(50), nullable=False),
        sa.Column("start_time", sa.DateTime(), nullable=False),
        sa.Column("end_time", sa.DateTime(), nullable=False),
        sa.Column("status", sa.Enum("free", "locked", "booked", name="slot_status"), nullable=False),
        sa.Column("locked_by", sa.UUID(), nullable=True),
        sa.Column("locked_until", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id")
    )

def downgrade():
    op.drop_table("bookings")
    op.drop_table("slots")