
import json

import boto3
from botocore.config import Config

ENDPOINT = "http://127.0.0.1:5004"
BUCKET = "event-artifacts"

s3 = boto3.client(
    "s3",
    endpoint_url=ENDPOINT,
    region_name="us-east-1",
    aws_access_key_id="testing",
    aws_secret_access_key="testing",
    config=Config(
        s3={"addressing_style": "path"}
    ),
)

# 1. Create a simulated bucket
existing = {
    bucket["Name"]
    for bucket in s3.list_buckets()["Buckets"]
}

if BUCKET not in existing:
    s3.create_bucket(Bucket=BUCKET)

print("Bucket ready:", BUCKET)

# 2. Upload a JSON artifact
payload = {
    "event_type": "purchase",
    "source": "day10",
    "value": 150,
}

s3.put_object(
    Bucket=BUCKET,
    Key="reports/sample-event.json",
    Body=json.dumps(payload).encode("utf-8"),
    ContentType="application/json",
)

print("Object uploaded")

# 3. List objects
result = s3.list_objects_v2(Bucket=BUCKET)

for obj in result.get("Contents", []):
    print("Key:", obj["Key"])
    print("Size:", obj["Size"])

# 4. Retrieve the object
response = s3.get_object(
    Bucket=BUCKET,
    Key="reports/sample-event.json",
)

body = response["Body"].read()
print("Downloaded:", json.loads(body))

# 5. Delete the object
s3.delete_object(
    Bucket=BUCKET,
    Key="reports/sample-event.json",
)

print("Object deleted")
