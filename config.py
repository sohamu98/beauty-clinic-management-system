import os


class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "lumea-graduation-project-secret")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL",
        "sqlite:///" + os.path.join(os.path.dirname(__file__), "instance", "lumea.db"),
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
