# Walkthrough: one event lighting up the bus, stage by stage

*Companion to the chapter **The Event System**. Here is the whole bus as one graph.
We put an event in at the left and walk it across, lighting one stage at a time and
showing what the value looks like **entering** that stage and **leaving** it. Scroll
down to watch the piece travel the graph.*

## The system

The bus has one job: turn an event fired **by name** into calls on whoever registered
for that name. Its whole structure is a map from a hashed id to a listener list. Here
is the graph the event will travel (nothing lit yet):

```mermaid
flowchart LR
    IN["event fired<br/>(name + payload)"] --> HASH["hash the name"]
    HASH --> MAP["index the id in the id-to-list map"]
    MAP --> WALK["walk the listener list"]
    WALK --> CALL["call each handler"]
    classDef dim fill:#f4f4f4,stroke:#bbb,color:#888
    class IN,HASH,MAP,WALK,CALL dim
```

**Assumed state:** two handlers have already registered for `UNIT_HEALTH`, so the map
holds `0x359e.. -> [ unit-frame, combat-log ]`.

**Going in:** a producer fires the event —

```
name    = "UNIT_HEALTH"
payload = { unit: 0xF13000..A2, newHealth: 18500, maxHealth: 20000 }
```

The bus routes on the **name**; the payload is opaque cargo it never opens. Watch the
name transform (name → id → list) while the payload rides along to the handlers.

---

### Stage 1 — the event enters, fired by name

```mermaid
flowchart LR
    IN["event fired<br/>(name + payload)"] --> HASH["hash the name"]
    HASH --> MAP["index the id in the id-to-list map"]
    MAP --> WALK["walk the listener list"]
    WALK --> CALL["call each handler"]
    classDef dim fill:#f4f4f4,stroke:#bbb,color:#888
    classDef lit fill:#ffe9a8,stroke:#d49a00,stroke-width:3px,color:#000
    class HASH,MAP,WALK,CALL dim
    class IN lit
```

| | |
|---|---|
| **in**  | *(nothing — this is the source)* |
| **out** | `name = "UNIT_HEALTH"` + `payload = { unit: 0xF13000..A2, newHealth: 18500, maxHealth: 20000 }` |

The producer knows only a name and a payload. It does not know who listens, or whether
anyone does.

---

### Stage 2 — the name is hashed to an id

```mermaid
flowchart LR
    IN["event fired<br/>(name + payload)"] --> HASH["hash the name"]
    HASH --> MAP["index the id in the id-to-list map"]
    MAP --> WALK["walk the listener list"]
    WALK --> CALL["call each handler"]
    classDef dim fill:#f4f4f4,stroke:#bbb,color:#888
    classDef lit fill:#ffe9a8,stroke:#d49a00,stroke-width:3px,color:#000
    class IN,MAP,WALK,CALL dim
    class HASH lit
```

| | |
|---|---|
| **in**  | `name = "UNIT_HEALTH"` + `payload` |
| **out** | `id = 0x359e..` + `payload` |

The **name** is hashed once to a fixed integer. From here on the bus routes in integers —
every later step is an int lookup, never a string compare.

---

### Stage 3 — the id indexes the map

```mermaid
flowchart LR
    IN["event fired<br/>(name + payload)"] --> HASH["hash the name"]
    HASH --> MAP["index the id in the id-to-list map"]
    MAP --> WALK["walk the listener list"]
    WALK --> CALL["call each handler"]
    classDef dim fill:#f4f4f4,stroke:#bbb,color:#888
    classDef lit fill:#ffe9a8,stroke:#d49a00,stroke-width:3px,color:#000
    class IN,HASH,WALK,CALL dim
    class MAP lit
```

| | |
|---|---|
| **in**  | `id = 0x359e..` + `payload` |
| **out** | `list = [ unit-frame, combat-log ]` + `payload` |

The id selects one listener list out of the map. `BAG_UPDATE`'s list is a different id
and is never touched — the fire reaches only the subscribers of this exact name.

---

### Stage 4 — walk the listener list

```mermaid
flowchart LR
    IN["event fired<br/>(name + payload)"] --> HASH["hash the name"]
    HASH --> MAP["index the id in the id-to-list map"]
    MAP --> WALK["walk the listener list"]
    WALK --> CALL["call each handler"]
    classDef dim fill:#f4f4f4,stroke:#bbb,color:#888
    classDef lit fill:#ffe9a8,stroke:#d49a00,stroke-width:3px,color:#000
    class IN,HASH,MAP,CALL dim
    class WALK lit
```

| | |
|---|---|
| **in**  | `list = [ unit-frame, combat-log ]` + `payload` |
| **out** | two pending calls, each carrying `payload`; a **busy flag** is raised on this list so any registration during the walk is deferred, not applied in place |

---

### Stage 5 — call each handler

```mermaid
flowchart LR
    IN["event fired<br/>(name + payload)"] --> HASH["hash the name"]
    HASH --> MAP["index the id in the id-to-list map"]
    MAP --> WALK["walk the listener list"]
    WALK --> CALL["call each handler"]
    classDef dim fill:#f4f4f4,stroke:#bbb,color:#888
    classDef lit fill:#ffe9a8,stroke:#d49a00,stroke-width:3px,color:#000
    class IN,HASH,MAP,WALK dim
    class CALL lit
```

| | |
|---|---|
| **in**  | two pending calls, each with `payload` |
| **out** | `unit-frame` reads `newHealth/maxHealth` and redraws the bar; `combat-log` records the change on `unit`. Busy flag lowered, deferred queue drained (empty here) |

**What "call each handler" actually does — and where the payload lives.** A registered
handler is not re-found by name at fire time: registration stored a *reference* to it
(a stable handle in the runtime's registry), and the listener list holds that handle
`(Certain)`. Invoking it hands the payload to each listener in turn.

The payload is **not deep-copied per listener, and there is no shared "arena" that fills
up and resets in bulk.** The client uses one of two self-cleaning schemes depending on
where the event came from — both verified by tracing the actual code:

- **Inbound events from the server** (the path that matters for netcode) are copied once
  out of the receive buffer into a **per-event pooled node** — a fixed-size slot (about
  0x130 bytes) taken from a boot-wired node pool `(Certain)`. Small payloads (≤256 bytes)
  live **inline** in the node; larger ones get their own tagged heap block hung off it.
  Each node is drained and freed **one at a time** — its overflow block released, its slot
  returned to the pool for reuse — not bulk-reset as a region `(Certain)`. So the lifetime
  is the node, and the node is recycled, not the whole queue cleared at once.
- **Interface (script) events** allocate no payload region at all `(Certain)`. The fire
  function copies the event's scalar payload into a **stack local** and the handler
  arguments are pushed onto the **script VM's own stack** — scalars as copied values, and a
  "native object" argument (a unit, a frame) as a copied VM value resolved from a registry
  reference, *not* a raw native pointer. Each handler is then called through a **protected
  call** (so a faulting handler can't take down the fire loop). After it returns, the VM
  stack is rewound in place (two stack-top writes — pop results, pop the pushed args); the
  pushed objects are owned by the VM's registry and reclaimed by its garbage collector, so
  there is **nothing to free per event**.

So "pointer or copy?" has two clean answers, both verified in the code:

- Inbound-event path: the receive bytes are **copied once** into the pooled node (not
  referenced in place), and from there each handler reads the node by **pointer** — no
  per-listener copy. The node pool, like the client's other allocators, is a fixed
  structure wired once at startup (its handle is zero on disk, lazily initialized) — "fixed
  like everything else," a pool rather than an arena.
- Interface-event path: arguments are **copied values** on the VM stack (objects via a
  registry reference, still a copied VM value — not a native pointer); nothing is allocated,
  so the "free" is just the stack rewind.

Honest boundary (now narrow): the generic fire → invoke → pcall → stack-rewind path is
byte-verified end to end. What remains open is only each *individual* event's C-side
marshalling — exactly how a given event turns its native data into those VM pushes — which
is event-specific and below this generic flow `(Unverified)`.

One named fire became two handler calls. The producer learned nothing about the
consumers, and the consumers never knew about each other. That decoupling is the whole
reason the bus exists.

---

## Where this maps back

- The **id to id→list map** is the bus's entire structure (chapter *The Event System*,
  "it's a map, not a dispatcher").
- The **busy flag at Stage 4** is the re-entrancy guard: a handler that registers a new
  listener mid-walk has its change deferred until the walk finishes, so the list being
  iterated is never mutated underneath the loop.
- The runnable version that prints these same stages live is
  [`event_bus.py`](event_bus.py).

*Confidence: the name→id hash, the id→listener-list map, and the busy-flag deferral are
`(Certain)`. What each handler does internally is out of scope — the bus's job ends at
"call the handler."*
