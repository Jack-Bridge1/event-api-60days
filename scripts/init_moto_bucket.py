
import os

import boto3
from botocore.config import Config

endpoint = os.environ["S3_ENDPOINT_URL"]
bucket = os.getenv("S3_BUCKET", "event-artifacts")

if endpoint != "http://moto:5000":
    raise RuntimeError(
        "Expected the local Docker Moto endpoint"
    )

s3 = boto3.client(
    "s3",
    endpoint_url=endpoint,
    region_name="us-east-1",
    aws_access_key_id="testing",
    aws_secret_access_key="testing",
    config=Config(
        s3={"addressing_style": "path"}
    ),
)

existing = {
    item["Name"]
    for item in s3.list_buckets()["Buckets"]
}

if bucket not in existing:
    s3.create_bucket(Bucket=bucket)

print(f"Ready: {bucket}")
