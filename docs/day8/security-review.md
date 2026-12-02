# Day 8 — AWS security review

## 1. Why shouldn't an ECS worker use administrator permissions?

The Celery worker processes event jobs and writes recent activity to Redis.
Give its ECS task role only the AWS permissions that the worker code
actually needs. If the code never calls an AWS API, it may need no task
role permissions. If the worker is compromised, limited permissions reduce
what an attacker can do with its credentials.

## 2. Does the API need AWS permissions to connect to PostgreSQL?

A normal PostgreSQL connection using a database username and password
requires network access to the database and a valid PostgreSQL login.
PostgreSQL grants determine which tables the API can read or write.

AWS permissions may still be needed for a separate operation, such as
retrieving the password from Secrets Manager. If ECS injects the secret at
startup, that permission belongs to the task execution role. If the API
code fetches the secret itself, it belongs to the API's task role.

## 3. Why store database passwords separately from Docker images?

Anyone with access to an image may be able to inspect its layers and
recover a password baked into it. Store the password separately and supply
it at runtime. This also lets you rotate the password without rebuilding
the image.

## 4. What is the risk of allowing `Action: "*"` and `Resource: "*"`?

In an `Allow` statement, these wildcards grant broad access across AWS
actions and resources, subject to other applicable policy limits. A leaked
credential or a bug could affect resources well beyond the Event API.
List the specific actions and scope them to the required resources where
the AWS service supports resource-level permissions.

## Takeaway

Use separate identities for the API, the worker, and ECS startup operations.
Give each identity only the permissions its responsibilities require.