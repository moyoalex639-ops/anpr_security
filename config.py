import os
from dotenv import load_dotenv

basedir = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(basedir, ".env"), override=True)


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev-secret-change-me")

    # Example Neon/Postgres URL:
    # postgresql://user:password@ep-xxxx.neon.tech/dbname?sslmode=require
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", "sqlite:///" + os.path.join(basedir, "dev.db")
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # How long a visitor pass lasts before it's considered expired
    VISITOR_PASS_HOURS = int(os.environ.get("VISITOR_PASS_HOURS", 48))

    # How often (minutes) the background job checks for overstayed visitors
    OVERSTAY_CHECK_INTERVAL_MINUTES = int(
        os.environ.get("OVERSTAY_CHECK_INTERVAL_MINUTES", 15)
    )
