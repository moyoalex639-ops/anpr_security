import os
from dotenv import load_dotenv

basedir = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(basedir, ".env"), override=True)


def _database_url():
    url = os.environ.get(
        "DATABASE_URL", "sqlite:///" + os.path.join(basedir, "dev.db")
    )
    # SQLAlchemy 2.1+ treats "postgresql://" as the psycopg3 driver, but this
    # project installs psycopg2. Name the driver explicitly (also fixes the
    # old "postgres://" prefix some providers hand out).
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg2://" + url[len(prefix):]
    return url


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-change-me")

    SQLALCHEMY_DATABASE_URI = _database_url()
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # How long a visitor pass lasts before it's considered expired
    VISITOR_PASS_HOURS = int(os.environ.get("VISITOR_PASS_HOURS", 48))

    # How often (minutes) the background job checks for overstayed visitors
    OVERSTAY_CHECK_INTERVAL_MINUTES = int(
        os.environ.get("OVERSTAY_CHECK_INTERVAL_MINUTES", 15)
    )