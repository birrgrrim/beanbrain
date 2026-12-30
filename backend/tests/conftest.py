import os
import tempfile

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

os.environ["TESTING"] = "1"
# Never the real data.
os.environ["BEANBRAIN_DATA_DIR"] = tempfile.mkdtemp(prefix="beanbrain-test-")
os.environ["BEANBRAIN_FRONTEND_DIR"] = os.path.join(os.environ["BEANBRAIN_DATA_DIR"], "frontend")

from app.database import Base, get_db
from app.main import app
from app.seed import seed_database


@pytest.fixture()
def client():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()
    seed_database(db)

    def override_get_db():
        try:
            yield db
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app, base_url="http://testserver/api") as c:
        yield c

    app.dependency_overrides.clear()
    db.close()
    Base.metadata.drop_all(bind=engine)
