
import os
import re
from pathlib import PurePosixPath
from urllib.parse import urlparse
from uuid import uuid4

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError
from fastapi import (
    APIRouter,
    File,
    HTTPException,
    Response,
    UploadFile,
)

from export_service import list_s3_objects
from fastapi import HTTPException

import logging
logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/objects",
    tags=["Object storage"],
)

BUCKET = os.getenv("S3_BUCKET", "event-artifacts")
MAX_BYTES = 1024 * 1024  # 1 MiB for this lab

class StorageConfigurationError(RuntimeError):
    pass

def make_s3_client():
    endpoint = os.getenv("S3_ENDPOINT_URL")

    # Strict $0 guard: never use a real AWS endpoint.
    parsed = urlparse(endpoint or "")

    if (
        parsed.scheme != "http"
        or parsed.hostname not in {
            "moto",
            "localhost",
            "127.0.0.1",
        }
    ):
        # raise RuntimeError(
        #     "A local Moto S3 endpoint is required"
        # )
        raise StorageConfigurationError("A local Moto S3 endpoint is required")

    return boto3.client(
        "s3",
        endpoint_url=endpoint,
        region_name="us-east-1",
        aws_access_key_id="testing",
        aws_secret_access_key="testing",
        config=Config(
            s3={"addressing_style": "path"}
        ),
    )


def storage_unavailable(exc):
    raise HTTPException(
        status_code=503,
        detail="Local object storage is unavailable",
    ) from exc


def check_object_key(key):
    if not key.startswith("artifacts/"):
        raise HTTPException(
            status_code=404,
            detail="Object not found",
        )


@router.post("", status_code=201)
def upload_object(file: UploadFile = File(...)):
    filename = PurePosixPath(
        (file.filename or "upload.bin")
        .replace("\\", "/")
    ).name

    filename = re.sub(
        r"[^A-Za-z0-9._-]",
        "_",
        filename,
    )[:80]

    if filename in ("", ".", ".."):
        filename = "upload.bin"

    data = file.file.read(MAX_BYTES + 1)

    if len(data) > MAX_BYTES:
        raise HTTPException(
            status_code=413,
            detail="File must be 1 MiB or smaller",
        )

    key = f"artifacts/{uuid4().hex}/{filename}"

    try:
        make_s3_client().put_object(
            Bucket=BUCKET,
            Key=key,
            Body=data,
            ContentType="application/octet-stream",
        )
    except (ClientError, BotoCoreError) as exc:
        storage_unavailable(exc)

    return {
        "bucket": BUCKET,
        "key": key,
        "size": len(data),
    }


@router.get("")
def list_objects():
    try:
        return list_s3_objects(s3_client=make_s3_client())

    except (BotoCoreError, ClientError) as exc:
        logger.exception("S3 object listing failed")
        storage_unavailable(exc)


@router.get("/{key:path}")
def download_object(key: str):
    check_object_key(key)

    try:
        result = make_s3_client().get_object(
            Bucket=BUCKET,
            Key=key,
        )
    except ClientError as exc:
        if exc.response["Error"]["Code"] in (
            "NoSuchKey",
            "404",
        ):
            raise HTTPException(
                status_code=404,
                detail="Object not found",
            ) from exc
        storage_unavailable(exc)
    except BotoCoreError as exc:
        storage_unavailable(exc)

    body = result["Body"]

    try:
        data = body.read(MAX_BYTES + 1)
    finally:
        body.close()

    if len(data) > MAX_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Object exceeds lab download limit",
        )

    return Response(
        content=data,
        media_type="application/octet-stream",
    )


@router.delete("/{key:path}", status_code=204)
def delete_object(key: str):
    check_object_key(key)

    try:
        make_s3_client().delete_object(
            Bucket=BUCKET,
            Key=key,
        )
    except (ClientError, BotoCoreError) as exc:
        storage_unavailable(exc)

    return Response(status_code=204)
