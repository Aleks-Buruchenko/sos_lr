"""Create recognition and recognition_images tables.

Revision ID: 0001_recognition
Revises:
Create Date: 2026-12-01
"""
from alembic import op
import sqlalchemy as sa

revision = "0001_recognition"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "recognitions",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("recognized_text", sa.Text(), nullable=True),
        sa.Column("corrected_text", sa.Text(), nullable=True),
        sa.Column("confidence", sa.Numeric(precision=5, scale=4), nullable=True),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint(
            "confidence IS NULL OR (confidence >= 0 AND confidence <= 1)",
            name="ck_recognitions_confidence_range",
        ),
        sa.CheckConstraint("status IN ('completed', 'failed')", name="ck_recognitions_status"),
        sa.PrimaryKeyConstraint("id", name="pk_recognitions"),
    )
    op.create_index("ix_recognitions_created_at", "recognitions", ["created_at"], unique=False)
    op.create_index("ix_recognitions_status", "recognitions", ["status"], unique=False)

    op.create_table(
        "recognition_images",
        sa.Column("recognition_id", sa.BigInteger(), nullable=False),
        sa.Column("file_name", sa.String(length=255), nullable=False),
        sa.Column("content_type", sa.String(length=100), nullable=False),
        sa.Column("storage_path", sa.String(length=1024), nullable=False),
        sa.Column("file_size_bytes", sa.BigInteger(), nullable=False),
        sa.Column("sha256", sa.CHAR(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("CURRENT_TIMESTAMP"), nullable=False),
        sa.CheckConstraint(
            "content_type IN ('image/png', 'image/jpeg', 'image/webp')",
            name="ck_recognition_images_content_type",
        ),
        sa.CheckConstraint("file_size_bytes > 0", name="ck_recognition_images_file_size_positive"),
        sa.CheckConstraint(
            "sha256 IS NULL OR sha256 ~ '^[0-9a-f]{64}$'",
            name="ck_recognition_images_sha256_format",
        ),
        sa.ForeignKeyConstraint(
            ["recognition_id"], ["recognitions.id"],
            name="fk_recognition_images_recognition_id_recognitions",
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("recognition_id", name="pk_recognition_images"),
        sa.UniqueConstraint("storage_path", name="uq_recognition_images_storage_path"),
    )

    op.execute("""
        CREATE OR REPLACE FUNCTION set_recognition_updated_at()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.updated_at = CURRENT_TIMESTAMP;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql
    """)
    op.execute("""
        CREATE TRIGGER trg_recognitions_updated_at
        BEFORE UPDATE ON recognitions
        FOR EACH ROW EXECUTE FUNCTION set_recognition_updated_at()
    """)


def downgrade() -> None:
    op.execute("DROP TRIGGER IF EXISTS trg_recognitions_updated_at ON recognitions")
    op.execute("DROP FUNCTION IF EXISTS set_recognition_updated_at()")
    op.drop_table("recognition_images")
    op.drop_index("ix_recognitions_status", table_name="recognitions")
    op.drop_index("ix_recognitions_created_at", table_name="recognitions")
    op.drop_table("recognitions")
