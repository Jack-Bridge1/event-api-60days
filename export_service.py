
import json
import os
from uuid import uuid4

import boto3
from botocore.config import Config
from fastapi.encoders import jsonable_encoder
from sqlalchemy import select

from models import EventRecord


def create_s3_client():
    endpoint = os.getenv("S3_ENDPOINT_URL") or None

    return boto3.client(
        "s3",
        endpoint_url=endpoint,
        region_name=os.getenv("AWS_DEFAULT_REGION", "us-east-1"),
        aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID", "testing"),
        aws_secret_access_key=os.getenv(
            "AWS_SECRET_ACCESS_KEY", "testing"
        ),
        config=Config(
            s3={"addressing_style": "path"},
            connect_timeout=2,
            read_timeout=5,
            retries={"max_attempts": 1},
        ),
    )


def export_events_to_s3(db, s3_client=None):
    # Query existing EventRecord rows from PostgreSQL.
    records = db.scalars(select(EventRecord)).all()

    # Convert each SQLAlchemy model to a dictionary.
    events = [
        {
            "id": event.id,
            "source": event.source,
            "event_type": event.event_type,
            "value": event.value,
            "created_at": event.created_at,
        }
        for event in records
    ]

    # Convert datetime values to JSON-safe ISO 8601 strings.
    payload = jsonable_encoder(events)

    body = json.dumps(
        payload,
        indent=2,
        ensure_ascii=False,
    ).encode("utf-8")

    bucket = os.getenv("S3_BUCKET", "event-artifacts")
    key = f"exports/events/{uuid4()}.json"

    s3 = s3_client if s3_client is not None else create_s3_client()

    s3.put_object(
        Bucket=bucket,
        Key=key,
        Body=body,
        ContentType="application/json",
    )

    return {
        "bucket": bucket,
        "key": key,
        "exported_count": len(events),
    }

def list_s3_objects(s3_client=None):
    s3 = s3_client if s3_client is not None else create_s3_client()
    bucket = os.getenv("S3_BUCKET", "event-artifacts")

    paginator = s3.get_paginator("list_objects_v2")

    objects = []

    for page in paginator.paginate(Bucket=bucket):
        for obj in page.get("Contents", []):
            objects.append({
                "key": obj["Key"],
                "size": obj["Size"],
            })

    return {
        "bucket": bucket,
        "count": len(objects),
        "objects": objects,
    }
