# Document Processing Pipeline – Design

---

## Table of Contents
- Part 1: Current Architecture Analysis
- Part 2: Architecture Design
- Part 3: Trade-offs and Edge Cases

---

# Part 1: Current Architecture Analysis

## Introduction

The current system implements a simple, synchronous pipeline for document processing, where an orchestrator coordinates the execution of NLP extraction and LLM classification services using a shared blob (`tokens.json`) as the main data exchange mechanism.

While this design is straightforward, it introduces several limitations related to scalability, reliability, and maintainability. In particular, the tight coupling between services, lack of granular data handling, and reliance on shared mutable state lead to performance bottlenecks and data consistency issues.

---

## 1.1 Architectural Problems in the Current System

### 1. Tight Coupling Through Shared Blob Storage

**Issue**  
The NLP and LLM services communicate indirectly through a shared `tokens.json` file.

**Symptoms**
- Services are hard to change independently  
- JSON structure changes break multiple components  
- Difficult to test and evolve  

**Root Cause**  
The blob acts both as a data store and integration contract.

---

### 2. Synchronous Processing

**Issue**  
Orchestrator calls NLP and LLM synchronously.

**Symptoms**
- Long-running requests timeout  
- Poor parallelism  
- Low throughput  

**Root Cause**  
Request-driven architecture instead of event-driven.

---

### 3. Monolithic Token Processing

**Issue**  
LLM processes entire `tokens.json`.

**Symptoms**
- Timeouts for large documents  
- No parallelism  
- Single slow token blocks entire flow  

**Root Cause**  
No per-token processing model.

---

### 4. Race Conditions and Conflicting Updates

**Issue**  
Multiple processes update same blob.

**Symptoms**
- Lost updates  
- Duplicate or conflicting results  

**Root Cause**
- No locking  
- No versioning  
- No concurrency control  

---

### 5. Poor Failure Recovery

**Issue**  
System cannot resume safely after crash.

**Symptoms**
- Lost work  
- Duplicate processing  
- Inconsistent state  

**Root Cause**
- No idempotency  
- No checkpoints  
- No durable state  

---

### 6. No Progress Visibility

**Issue**  
Only "processing" or "done".

**Symptoms**
- No real-time progress  
- Poor UX  

**Root Cause**
- No per-token tracking  

---

### 7. Inefficient UI and Querying

**Issue**  
Entire blob must be downloaded.

**Symptoms**
- Slow UI  
- No pagination  

**Root Cause**
- No indexed storage  

---

### 8. Lack of Observability

**Issue**
No metrics or timing.

**Symptoms**
- Unknown bottlenecks  

---

### 9. Difficult Local Development

**Issue**
Cloud-only dependencies.

---

### 10. Orchestrator Bottleneck

**Issue**
Centralized control.

---

## Conclusion

The system is tightly coupled, not scalable, and fragile under failures. It must move to an asynchronous, decoupled, and fine-grained architecture.

---

## 1.2 Blob Pattern Analysis

### Key Problems

**Concurrency**
- Lost updates  
- Race conditions  

**Scalability**
- Cannot parallelize  
- Large documents fail  

**Failure Recovery**
- No checkpoints  
- Partial failures break system  

**Cost**
- High I/O  
- High latency  

---

## 1.3 Stale (Zombie) Operations

Stale operations occur when outdated processes overwrite newer results.

### Root Causes

- No `run_id`  
- No validation  
- Shared mutable state  

---

# Part 2: Architecture Design

## Introduction

The new architecture is based on asynchronous, event-driven processing and per-token data modeling. Each token is processed independently, enabling scalability, reliability, and progress tracking.

---

## 2.1 Technology Selection

| Component | Options Considered | Selected Technology | Justification |
|----------|------------------|--------------------|--------------|
| Messaging / Queuing | RabbitMQ, SQS, Kafka, HTTP | Message Queue (SQS / RabbitMQ) | Enables asynchronous communication, retries, and decoupling. Kafka is more complex than required. |
| Data Storage | PostgreSQL, MongoDB, DynamoDB | PostgreSQL | Strong consistency, indexing, and support for filtering and pagination. |
| Token Storage Model | Blob, document store, relational rows | Relational per-token storage | Enables fine-grained updates, parallel processing, and efficient querying. |
| Local Development | Cloud-only, mocks, Docker | Docker Compose | Reproducible local environment with DB + queues + services. |
| LLM Integration | OpenAI, Anthropic, local models | OpenAI API | High-quality results and simple integration. |
| NLP Processing | spaCy, NLTK, Stanza | spaCy | Fast, production-ready, easy integration. |
| Orchestration | Central orchestrator, Airflow | Lightweight orchestrator + event-driven | Orchestrator only triggers flow; workers handle processing. |

---

## 2.2 Data Model

### Document Runs

Tracks:
- status  
- progress  
- timestamps  

### Tokens

Each token stored  individually with:
- classification  
- status  
- metadata  

Supports:
- filtering  
- pagination  
- concurrency  

---

## 2.3 Service Communication

### Architecture

```mermaid
flowchart TD
    Client[Client / UI] --> API[API / Orchestrator Service]

    API --> DB[(PostgreSQL Database)]
    API --> Blob[(Blob Storage)]
    API --> EQ[Extraction Queue]

    EQ --> NLP[NLP Service / Worker]

    NLP --> Blob
    NLP --> DB
    NLP --> CQ[Classification Queue]

    CQ --> LLM1[LLM Worker 1]
    CQ --> LLM2[LLM Worker 2]
    CQ --> LLMN[LLM Worker N]

    LLM1 --> LLMAPI[External LLM API]
    LLM2 --> LLMAPI
    LLMN --> LLMAPI

    LLM1 --> DB
    LLM2 --> DB
    LLMN --> DB

    Client --> REST[REST API]
    REST --> DB

    Blob -. stores original documents .- API
    Blob -. optional legacy tokens.json .- NLP