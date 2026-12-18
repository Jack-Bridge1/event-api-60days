# Day 13 — Kubernetes replicas

## Two replicas

```mermaid
flowchart TD
    K["kind creates the local cluster"] --> CL
    Y["app.yaml: replicas = 2"] -->|"kubectl apply"| API
    U["Client inside the cluster"] --> S
    subgraph CL["kind Kubernetes cluster"]
        API["Kubernetes API"]
        subgraph NS["Namespace: study-day13"]
            D["Deployment: day13-web"]
            R["ReplicaSet: wants 2 Pods"]
            S["Service: day13-web"]
            subgraph N["Node runs the Pods"]
                P1["Pod 1: Nginx container"]
                P2["Pod 2: Nginx container"]
            end
            D -->|"Manages"| R
            R -->|"Maintains"| P1
            R -->|"Maintains"| P2
            S -->|"Routes traffic when ready"| P1
            S -->|"Routes traffic when ready"| P2
        end
        API -->|"Updates"| D
    end
```

If one Pod goes down, the Service can still send traffic to the other while it remains ready.

## One replica

```mermaid
flowchart TD
    K["kind creates the local cluster"] --> CL
    Y["app.yaml: replicas = 1"] -->|"kubectl apply"| API
    U["Client inside the cluster"] --> S
    subgraph CL["kind Kubernetes cluster"]
        API["Kubernetes API"]
        subgraph NS["Namespace: study-day13"]
            D["Deployment: day13-web"]
            R["ReplicaSet: wants 1 Pod"]
            S["Service: day13-web"]
            subgraph N["Node runs the Pod"]
                P["Pod: Nginx container"]
            end
            D -->|"Manages"| R
            R -->|"Maintains"| P
            S -->|"Routes traffic when ready"| P
        end
        API -->|"Updates"| D
    end
```

If the only Pod goes down, the Service has no ready Pod to route traffic to until the replacement is ready.

In both diagrams, the Deployment controller manages the ReplicaSet, and the ReplicaSet controller maintains the requested number of Pods. The Service uses labels to find the Pods that should receive traffic.

## Each term at a glance

| Term | Meaning | In your Day 13 lab |
|---|---|---|
| **kind** | A tool that creates local Kubernetes clusters using containers as nodes. | It creates your lab cluster. |
| **Cluster** | The complete Kubernetes environment, including its control plane and nodes. | It runs your Nginx workload. |
| **Control plane** | The components that coordinate the cluster. | Its API server receives requests, and its controllers reconcile resources. |
| **Node** | A machine that runs Pods. In kind, a container acts as the node. | It hosts the Nginx Pods. |
| **Workload** | An application or job running in Kubernetes. | Nginx is your workload. |
| **Deployment** | An object that describes how to run and update an application. | `day13-web` specifies the Nginx image and desired replica count. |
| **ReplicaSet** | An object that specifies how many matching Pods should exist. | It maintains one or two Pods for the current version. |
| **Controller** | A component that compares desired state with actual state and takes action to bring them into sync. | The Deployment controller manages ReplicaSets. The ReplicaSet controller replaces missing Pods. |
| **Pod** | The smallest deployable unit in Kubernetes. A Pod contains one or more containers. | Each Pod runs one Nginx container. |
| **Container** | A running instance of a container image. | It runs Nginx from an image such as `nginx:alpine`. |
| **Service** | A stable network address that routes traffic to matching, ready Pods. | The `day13-web` Service sends requests to the Nginx Pods. |
| **Namespace** | A named scope for resources in a cluster. | `study-day13` contains the lab's Deployment, ReplicaSets, Pods, and Service. |
| **kubectl** | The command-line tool that talks to the Kubernetes API. | You use it to apply `app.yaml`, scale the Deployment, and inspect Pods. |
| **`kind:` in YAML** | The field that declares the resource type. | `kind: Deployment` declares a Deployment. `kind: Service` declares a Service. |
