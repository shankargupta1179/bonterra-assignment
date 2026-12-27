# Request flow and tools

```mermaid
flowchart TD
    subgraph lookup["Look up (all roles)"]
        LP["list_participants"]
        LF["list_funds"]
    end

    subgraph case_worker["Case worker"]
        CR["create_request"]
    end

    subgraph manager["Program manager"]
        AP["approve_request"]
        RJ["reject_request"]
    end

    subgraph finance["Finance"]
        PAY["record_payment"]
    end

    subgraph reads["Retrieve (all roles)"]
        GR["get_request"]
        LR["list_requests"]
        FS["get_funding_summary"]
    end

    LP --> CR
    LF --> CR
    CR --> PENDING(["pending: nothing reserved"])
    PENDING --> AP
    PENDING --> RJ
    AP -->|enough funds| APPROVED(["approved: amount committed"])
    AP -->|not enough funds| ERR["INSUFFICIENT_FUNDS, stays pending"]
    RJ --> REJECTED(["rejected: funding unchanged"])
    APPROVED --> PAY
    PAY --> PAID(["paid: committed moves to paid"])

    DB[("SQLite database")]
    PENDING -.-> DB
    APPROVED -.-> DB
    REJECTED -.-> DB
    PAID -.-> DB
    DB -.-> GR
    DB -.-> LR
    DB -.-> FS
```
