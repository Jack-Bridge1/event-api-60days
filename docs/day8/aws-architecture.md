# Day 8 — AWS security review

```mermaid
flowchart TD
    User["Web / Mobile Client"] --> ALB["Application Load Balancer"]
    ALB --> API["ECS Fargate: FastAPI"]
    API --> DB["RDS PostgreSQL"]
    API --> Redis["Managed Redis"]
    API --> Broker["Redis-compatible Broker"]
    Broker --> Worker["ECS Fargate: Celery Worker"]
    Images["Amazon ECR"] -.-> API
    Images -.-> Worker
    API --> Logs["CloudWatch Logs"]
    Worker --> Logs
```
## Inbound network access

| Component | Inbound traffic allowed from |
| --- | --- |
| HTTPS load balancer | Authorized clients on port 443 |
| FastAPI | Load balancer on port 8000 |
| PostgreSQL | Authorized API and worker services on port 5432 |
| Redis | Authorized services on port 6379 |
| Celery worker | No public inbound access |

# Day 8 — Event API deployment on AWS

This is a proposed production deployment. The Day 8 exercise runs locally and
creates no AWS resources.

## Request and job flow

```mermaid
flowchart TD
    Client["API client"] -->|"HTTPS 443"| ALB["Application Load Balancer"]
    ALB -->|"HTTP 8000"| API["FastAPI on ECS Fargate"]
    API -->|"TLS 5432"| DB["Private RDS PostgreSQL"]
    API -->|"TLS 6379"| Redis["Private ElastiCache"]
    Worker["Celery on ECS Fargate"] -->|"TLS 6379"| Redis
```

The load balancer terminates HTTPS using an ACM certificate for the API's DNS
name. FastAPI and Celery run as separate ECS services in private subnets
across two Availability Zones, with public IP assignment disabled. FastAPI
persists events in PostgreSQL and publishes jobs to Redis. Celery connects to
Redis to consume those jobs. PostgreSQL is the source of truth.

## Inbound network access

| Component | Inbound traffic allowed from |
| --- | --- |
| HTTPS load balancer | Intended client networks on TCP 443 |
| FastAPI | Load balancer security group on TCP 8000 |
| PostgreSQL | API security group on TCP 5432 |
| Redis | API and worker security groups on TCP 6379 |
| Celery worker | No inbound listener or inbound rules required |

Set RDS public accessibility to off. Use PostgreSQL TLS and a dedicated
application login. Enable Redis encryption in transit and Redis user
authentication. Give the worker PostgreSQL access only if a future job
requires it. Plan outbound access for ECR image pulls, Secrets Manager, and
CloudWatch through VPC endpoints or a NAT gateway.

## Secrets, IAM, and logs

- Store database and Redis credentials in Secrets Manager and inject them
  at task startup. Deploy fresh tasks after rotating injected secrets.
- Scope ECS task execution roles to the required ECR repositories, log
  groups, and secrets wherever the AWS action supports resource scoping.
  Give application task roles AWS API permissions only when the application
  code needs them. The database login is separate from IAM.
- Send API and worker stdout and stderr to separate CloudWatch Logs groups.
  Set retention and log request IDs, task IDs, and event IDs for correlation.
  Omit secrets and request bodies.

## Health checks and rollback

- Use the ALB target group health check for FastAPI and configure an ECS
  container health check for the worker. Check that each task is responsive.
  Monitor database readiness and queue age separately so a shared dependency
  outage does not cause repeated replacement of otherwise healthy tasks.
- Define a desired task count for each ECS service. ECS replaces unhealthy
  tasks. Scale the API on request load and the worker on queue backlog.
- Store images in ECR with immutable release or Git SHA tags. Pin the
  deployed image digest in each task definition revision. Keep prior images
  and task definitions for rollback. Enable the ECS rolling deployment
  circuit breaker with rollback to a previously successful deployment.
  Use backward-compatible database migrations so the previous code can
  still run against the upgraded schema.

## Cost estimate before deployment

Use the [AWS Pricing Calculator](https://calculator.aws/) and select the
intended region. Compare a baseline of two API tasks and one worker with a
peak-load scenario. These are sizing assumptions for the exercise.

| Item | Inputs to estimate |
| --- | --- |
| Fargate | Task count, CPU, memory, and monthly runtime |
| ALB | Running hours and expected traffic/load balancer capacity |
| RDS and ElastiCache | Instance sizes, replicas, Multi-AZ choices, storage and backups |
| Networking | NAT or VPC endpoint hours and data, public IPv4, and data transfer |
| ECR, CloudWatch, Secrets Manager, and DNS | Image storage, log volume and retention, secrets and API calls, hosted zone and queries |

Record the region, assumptions, and monthly totals before provisioning.
The local design exercise has no AWS infrastructure cost.

## Interview practice — Fargate versus self-managed EC2

“I would start with Fargate for this Event API because the FastAPI service
and Celery worker can scale independently, and the team can deploy them
without managing the underlying instances. On EC2, I would own instance
capacity, AMI updates, patching, and host recovery. EC2 would give me more
control over instance types, host configuration, and how containers are
packed onto machines. Fargate charges for each task's allocated resources
and runtime. For steady, well-utilized workloads, EC2 may be cheaper, but
I'd include idle capacity and operational effort in that comparison. With
Fargate I still own the application, health checks, scaling policy, network,
and database.”

## References

- [Fargate pricing](https://aws.amazon.com/fargate/pricing/)
- [ECS IAM roles](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/security-iam-roles.html)
- [ECS deployment circuit breaker](https://docs.aws.amazon.com/AmazonECS/latest/developerguide/deployment-circuit-breaker.html)
