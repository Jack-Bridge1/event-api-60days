# network architecture

```mermaid
flowchart TD
    Win["Windows apps"]
    Ports["Published ports on 127.0.0.1"]
    Win --> Ports

    subgraph Network["Docker Compose network"]
        API["FastAPI container"]
        DB["PostgreSQL · 172.18.0.4"]
        Redis["Redis · 172.18.0.2"]
        API -->|"db:5432"| DB
        API -->|"redis:6379"| Redis
    end

    Ports -->|"5432 forwards to PostgreSQL"| DB
    Ports -->|"6379 forwards to Redis"| Redis
```

# network architecture (loopback, DNS)

```mermaid
flowchart TD
    subgraph Windows["Windows"]
        App["pgAdmin or Redis Insight"]
        Loop["127.0.0.1 · Windows loopback"]
        App -->|"Connect to a published port"| Loop
    end

    subgraph Docker["Docker Compose network"]
        subgraph APIBox["FastAPI container"]
            API["FastAPI"]
            APILoop["127.0.0.1 · API container loopback"]
            API -.->|"If it uses localhost"| APILoop
        end

        DNS["Docker DNS<br/>db → 172.18.0.4<br/>redis → 172.18.0.2"]
        DB["PostgreSQL · 172.18.0.4"]
        Redis["Redis · 172.18.0.2"]

        API -.->|"Look up db or redis"| DNS
        API -->|"Connect to db:5432"| DB
        API -->|"Connect to redis:6379"| Redis
    end

    Loop -->|"Forward port 5432"| DB
    Loop -->|"Forward port 6379"| Redis
```