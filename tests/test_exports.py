
import json

import boto3
from moto import mock_aws
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from export_service import export_events_to_s3

# Adjust these to your project:
from models import EventRecord
from db import Base

@mock_aws
def test_export_events_to_s3():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(engine)

    s3 = boto3.client(
        "s3",
        region_name="us-east-1",
        aws_access_key_id="testing",
        aws_secret_access_key="testing",
    )

    s3.create_bucket(Bucket="event-artifacts")

    with Session(engine) as db:
        # Start by testing an empty database.
        # Once this passes, add sample Event rows
        # using your project's actual model fields.

        result = export_events_to_s3(
            db,
            s3_client=s3,
        )

    assert result["bucket"] == "event-artifacts"
    assert result["exported_count"] == 0
    assert result["key"].startswith("exports/events/")
    assert result["key"].endswith(".json")

    response = s3.get_object(
        Bucket=result["bucket"],
        Key=result["key"],
    )

    data = json.loads(
        response["Body"].read().decode("utf-8")
    )

    assert data == []

    engine.dispose()
