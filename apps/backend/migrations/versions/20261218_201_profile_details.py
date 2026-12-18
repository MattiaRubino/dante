"""Keep first Home presentation independent of imported and editable profile data."""

from alembic import op

revision = "20261218_201"
down_revision = "20261218_200"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("""
        ALTER TABLE dante.account_profile
            ALTER COLUMN offered_at DROP NOT NULL,
            ADD COLUMN picture_url text,
            ADD COLUMN alias text,
            ADD COLUMN birth_date date,
            ADD COLUMN sex text,
            ADD COLUMN nationality text,
            ADD COLUMN residence_country text,
            ADD COLUMN city text,
            ADD COLUMN occupation text,
            ADD COLUMN languages text,
            ADD COLUMN height_cm numeric(6,2),
            ADD COLUMN weight_kg numeric(6,2),
            ADD COLUMN height_reported_at timestamp with time zone,
            ADD COLUMN weight_reported_at timestamp with time zone,
            ADD COLUMN revision integer NOT NULL DEFAULT 0,
            ADD CONSTRAINT ck_account_profile_details CHECK ((alias IS NULL OR (alias=btrim(alias)
                AND char_length(alias) BETWEEN 1
                AND 128
                AND alias !~ '[[:cntrl:]]'))
                AND (nationality IS NULL OR (nationality=btrim(nationality)
                AND char_length(nationality) BETWEEN 1
                AND 128
                AND nationality !~ '[[:cntrl:]]'))
                AND (residence_country IS NULL OR (residence_country=btrim(residence_country)
                AND char_length(residence_country) BETWEEN 1
                AND 128
                AND residence_country !~ '[[:cntrl:]]'))
                AND (city IS NULL OR (city=btrim(city)
                AND char_length(city) BETWEEN 1
                AND 128
                AND city !~ '[[:cntrl:]]'))
                AND (occupation IS NULL OR (occupation=btrim(occupation)
                AND char_length(occupation) BETWEEN 1
                AND 128
                AND occupation !~ '[[:cntrl:]]'))
                AND (languages IS NULL OR (languages=btrim(languages)
                AND char_length(languages) BETWEEN 1
                AND 256
                AND languages !~ '[[:cntrl:]]'))
                AND (sex IS NULL OR (sex=btrim(sex)
                AND char_length(sex) BETWEEN 1
                AND 128
                AND sex !~ '[[:cntrl:]]'))),
            ADD CONSTRAINT ck_account_profile_dates CHECK ((birth_date IS NULL OR birth_date BETWEEN DATE '0001-01-01'
                AND DATE '9999-12-31')
                AND (saved_at IS NULL OR offered_at IS NOT NULL)),
            ADD CONSTRAINT ck_account_profile_revision CHECK (revision>=0
                AND (revision=0 OR (given_name IS NOT NULL
                AND saved_at IS NOT NULL))),
            ADD CONSTRAINT ck_account_profile_photo CHECK (picture_url IS NULL OR (char_length(picture_url)<=2048
                AND picture_url ~ '^https://lh[0-9]+[.]googleusercontent[.]com/[^[:space:][:cntrl:]]+$')),
            ADD CONSTRAINT ck_account_profile_measures CHECK (((height_cm IS NULL
                AND height_reported_at IS NULL) OR (height_cm IS NOT NULL
                AND height_cm>0
                AND height_cm<10000
                AND height_reported_at IS NOT NULL
                AND isfinite(height_reported_at)))
                AND ((weight_kg IS NULL
                AND weight_reported_at IS NULL) OR (weight_kg IS NOT NULL
                AND weight_kg>0
                AND weight_kg<10000
                AND weight_reported_at IS NOT NULL
                AND isfinite(weight_reported_at))))
    """)
    op.execute("ALTER TABLE dante.account_profile ALTER COLUMN revision DROP DEFAULT")
    op.execute("""
        GRANT INSERT (given_name, family_name, picture_url, revision),
              UPDATE (offered_at, picture_url, alias, birth_date, sex, nationality, residence_country, city, occupation, languages, height_cm, weight_kg, height_reported_at, weight_reported_at, revision)
        ON dante.account_profile TO dante_runtime
    """)


def downgrade() -> None:
    raise RuntimeError("Account profiles require a forward migration")
