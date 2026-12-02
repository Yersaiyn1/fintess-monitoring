"""Rename the doctor domain to trainer while preserving existing records.

Revision ID: 0021_trainers
Revises: 0020_reminders
"""
from alembic import op

revision = "0021_trainers"
down_revision = "0020_reminders"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Rename tables and columns in place: existing accounts, permissions, applications,
    # uploaded-file metadata and audit history remain attached to the same rows.
    op.execute('ALTER TABLE "Doctors" RENAME TO "Trainers"')
    op.execute('ALTER TABLE "Trainers" RENAME COLUMN doctor_id TO trainer_id')
    op.execute('ALTER TABLE "Trainers" RENAME COLUMN specialty TO training_focus')
    op.execute('ALTER TABLE "Trainers" RENAME COLUMN license_number TO qualification_reference')

    op.execute('ALTER TABLE "Doctor_Applications" RENAME TO "Trainer_Applications"')
    op.execute('ALTER TABLE "Trainer_Applications" RENAME COLUMN specialty TO training_focus')
    op.execute('ALTER TABLE "Trainer_Applications" RENAME COLUMN license_number TO qualification_reference')

    op.execute('ALTER TABLE "Doctor_Access" RENAME TO "Trainer_Access"')
    op.execute('ALTER TABLE "Trainer_Access" RENAME COLUMN doctor_id TO trainer_id')
    op.execute('ALTER TABLE "Access_Log" RENAME COLUMN doctor_id TO trainer_id')
    op.execute('ALTER TABLE rls_mismatch_log RENAME COLUMN doctor_id TO trainer_id')

    op.execute('ALTER INDEX IF EXISTS uq_doctors_email_lower RENAME TO uq_trainers_email_lower')
    op.execute('ALTER INDEX IF EXISTS idx_doctor_access_doctor_end RENAME TO idx_trainer_access_trainer_end')
    op.execute('ALTER INDEX IF EXISTS idx_access_log_doctor_id RENAME TO idx_access_log_trainer_id')
    op.execute('ALTER INDEX IF EXISTS uq_doctor_applications_pending_email RENAME TO uq_trainer_applications_pending_email')
    op.execute('ALTER INDEX IF EXISTS uq_doctor_applications_pending_license RENAME TO uq_trainer_applications_pending_qualification')

    op.execute('ALTER TABLE "Trainers" RENAME CONSTRAINT "Doctors_pkey" TO "Trainers_pkey"')
    op.execute('ALTER TABLE "Trainers" RENAME CONSTRAINT "Doctors_license_number_key" TO "Trainers_qualification_reference_key"')
    op.execute('ALTER TABLE "Trainer_Applications" RENAME CONSTRAINT "Doctor_Applications_pkey" TO "Trainer_Applications_pkey"')
    op.execute('ALTER TABLE "Trainer_Access" RENAME CONSTRAINT pk_doctor_access TO pk_trainer_access')
    op.execute('ALTER TABLE "Trainer_Access" RENAME CONSTRAINT chk_doctor_access_dates TO chk_trainer_access_dates')
    op.execute('ALTER TABLE "Access_Log" RENAME CONSTRAINT fk_access_log_doctor TO fk_access_log_trainer')

    op.execute('ALTER SEQUENCE IF EXISTS "Doctors_doctor_id_seq" RENAME TO "Trainers_trainer_id_seq"')
    op.execute('ALTER SEQUENCE IF EXISTS "Doctor_Applications_application_id_seq" RENAME TO "Trainer_Applications_application_id_seq"')


def downgrade() -> None:
    op.execute('ALTER SEQUENCE IF EXISTS "Trainer_Applications_application_id_seq" RENAME TO "Doctor_Applications_application_id_seq"')
    op.execute('ALTER SEQUENCE IF EXISTS "Trainers_trainer_id_seq" RENAME TO "Doctors_doctor_id_seq"')
    op.execute('ALTER TABLE "Access_Log" RENAME CONSTRAINT fk_access_log_trainer TO fk_access_log_doctor')
    op.execute('ALTER TABLE "Trainer_Access" RENAME CONSTRAINT chk_trainer_access_dates TO chk_doctor_access_dates')
    op.execute('ALTER TABLE "Trainer_Access" RENAME CONSTRAINT pk_trainer_access TO pk_doctor_access')
    op.execute('ALTER TABLE "Trainer_Applications" RENAME CONSTRAINT "Trainer_Applications_pkey" TO "Doctor_Applications_pkey"')
    op.execute('ALTER TABLE "Trainers" RENAME CONSTRAINT "Trainers_qualification_reference_key" TO "Doctors_license_number_key"')
    op.execute('ALTER TABLE "Trainers" RENAME CONSTRAINT "Trainers_pkey" TO "Doctors_pkey"')

    op.execute('ALTER INDEX IF EXISTS uq_trainer_applications_pending_qualification RENAME TO uq_doctor_applications_pending_license')
    op.execute('ALTER INDEX IF EXISTS uq_trainer_applications_pending_email RENAME TO uq_doctor_applications_pending_email')
    op.execute('ALTER INDEX IF EXISTS idx_access_log_trainer_id RENAME TO idx_access_log_doctor_id')
    op.execute('ALTER INDEX IF EXISTS idx_trainer_access_trainer_end RENAME TO idx_doctor_access_doctor_end')
    op.execute('ALTER INDEX IF EXISTS uq_trainers_email_lower RENAME TO uq_doctors_email_lower')

    op.execute('ALTER TABLE "Access_Log" RENAME COLUMN trainer_id TO doctor_id')
    op.execute('ALTER TABLE rls_mismatch_log RENAME COLUMN trainer_id TO doctor_id')
    op.execute('ALTER TABLE "Trainer_Access" RENAME COLUMN trainer_id TO doctor_id')
    op.execute('ALTER TABLE "Trainer_Access" RENAME TO "Doctor_Access"')
    op.execute('ALTER TABLE "Trainer_Applications" RENAME COLUMN qualification_reference TO license_number')
    op.execute('ALTER TABLE "Trainer_Applications" RENAME COLUMN training_focus TO specialty')
    op.execute('ALTER TABLE "Trainer_Applications" RENAME TO "Doctor_Applications"')
    op.execute('ALTER TABLE "Trainers" RENAME COLUMN qualification_reference TO license_number')
    op.execute('ALTER TABLE "Trainers" RENAME COLUMN training_focus TO specialty')
    op.execute('ALTER TABLE "Trainers" RENAME COLUMN trainer_id TO doctor_id')
    op.execute('ALTER TABLE "Trainers" RENAME TO "Doctors"')
