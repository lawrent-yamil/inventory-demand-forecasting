import pytest

from app.core.config import Settings


@pytest.mark.parametrize(
    "url",
    [
        "postgres://user:pass@host/db?sslmode=require",
        "postgresql://user:pass@host/db?sslmode=require",
        "postgresql+psycopg://user:pass@host/db?sslmode=require",
    ],
)
def test_database_url_uses_psycopg_driver(url):
    settings = Settings(database_url=url)
    assert settings.database_url == "postgresql+psycopg://user:pass@host/db?sslmode=require"
