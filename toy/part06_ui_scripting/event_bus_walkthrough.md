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
    WALK --> CALL["call a handler"]
    CALL --> CLEAN["handler returns:<br/>rewind the stack, restore state"]
    CLEAN --> WALK
    WALK --> DRAIN["list done:<br/>drain deferred changes"]
    classDef dim fill:#f4f4f4,stroke:#bbb,color:#888
    class IN,HASH,MAP,WALK,CALL,CLEAN,DRAIN dim
```

The loop is `call a handler → clean up after it → next handler`; when the list is
exhausted, a final drain applies any registrations that were deferred during the walk.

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

*(Each stage below repeats the same graph with one node lit. In the `in`/`out` rows the
`payload` is the event object from above; it is carried as-is — the **name** is what the
bus transforms.)*

### Stage 1 — the event enters, fired by name

```mermaid
flowchart LR
    IN["event fired<br/>(name + payload)"] --> HASH["hash the name"]
    HASH --> MAP["index the id in the id-to-list map"]
    MAP --> WALK["walk the listener list"]
    WALK --> CALL["call a handler"]
    CALL --> CLEAN["handler returns:<br/>rewind the stack, restore state"]
    CLEAN --> WALK
    WALK --> DRAIN["list done:<br/>drain deferred changes"]
    classDef dim fill:#f4f4f4,stroke:#bbb,color:#888
    classDef lit fill:#ffe9a8,stroke:#d49a00,stroke-width:3px,color:#000
    class HASH,MAP,WALK,CALL,CLEAN,DRAIN dim
    class IN lit
```

| | |
|---|---|
| **in**  | *(the source)* |
| **out** | `name = "UNIT_HEALTH"`, `payload = { unit, newHealth, maxHealth }` |

The producer knows only a name and a payload — not who listens.

---

### Stage 2 — the name is hashed to an id

```mermaid
flowchart LR
    IN["event fired<br/>(name + payload)"] --> HASH["hash the name"]
    HASH --> MAP["index the id in the id-to-list map"]
    MAP --> WALK["walk the listener list"]
    WALK --> CALL["call a handler"]
    CALL --> CLEAN["handler returns:<br/>rewind the stack, restore state"]
    CLEAN --> WALK
    WALK --> DRAIN["list done:<br/>drain deferred changes"]
    classDef dim fill:#f4f4f4,stroke:#bbb,color:#888
    classDef lit fill:#ffe9a8,stroke:#d49a00,stroke-width:3px,color:#000
    class IN,MAP,WALK,CALL,CLEAN,DRAIN dim
    class HASH lit
```

| | |
|---|---|
| **in**  | `name = "UNIT_HEALTH"` |
| **out** | `id = 0x359e..` |

Hashed once to a fixed integer; every later step is an int lookup, never a string compare.

---

### Stage 3 — the id indexes the map

```mermaid
flowchart LR
    IN["event fired<br/>(name + payload)"] --> HASH["hash the name"]
    HASH --> MAP["index the id in the id-to-list map"]
    MAP --> WALK["walk the listener list"]
    WALK --> CALL["call a handler"]
    CALL --> CLEAN["handler returns:<br/>rewind the stack, restore state"]
    CLEAN --> WALK
    WALK --> DRAIN["list done:<br/>drain deferred changes"]
    classDef dim fill:#f4f4f4,stroke:#bbb,color:#888
    classDef lit fill:#ffe9a8,stroke:#d49a00,stroke-width:3px,color:#000
    class IN,HASH,WALK,CALL,CLEAN,DRAIN dim
    class MAP lit
```

| | |
|---|---|
| **in**  | `id = 0x359e..` |
| **out** | `list = [ unit-frame, combat-log ]` |

The id selects this event's one listener list.

---

### Stage 4 — walk the list, raising the busy flag

```mermaid
flowchart LR
    IN["event fired<br/>(name + payload)"] --> HASH["hash the name"]
    HASH --> MAP["index the id in the id-to-list map"]
    MAP --> WALK["walk the listener list"]
    WALK --> CALL["call a handler"]
    CALL --> CLEAN["handler returns:<br/>rewind the stack, restore state"]
    CLEAN --> WALK
    WALK --> DRAIN["list done:<br/>drain deferred changes"]
    classDef dim fill:#f4f4f4,stroke:#bbb,color:#888
    classDef lit fill:#ffe9a8,stroke:#d49a00,stroke-width:3px,color:#000
    class IN,HASH,MAP,CALL,CLEAN,DRAIN dim
    class WALK lit
```

| | |
|---|---|
| **in**  | `list = [ unit-frame, combat-log ]` |
| **out** | iterator at listener 1; **busy flag** raised so registrations during the walk defer |

---

### Stage 5 — call a handler

```mermaid
flowchart LR
    IN["event fired<br/>(name + payload)"] --> HASH["hash the name"]
    HASH --> MAP["index the id in the id-to-list map"]
    MAP --> WALK["walk the listener list"]
    WALK --> CALL["call a handler"]
    CALL --> CLEAN["handler returns:<br/>rewind the stack, restore state"]
    CLEAN --> WALK
    WALK --> DRAIN["list done:<br/>drain deferred changes"]
    classDef dim fill:#f4f4f4,stroke:#bbb,color:#888
    classDef lit fill:#ffe9a8,stroke:#d49a00,stroke-width:3px,color:#000
    class IN,HASH,MAP,WALK,CLEAN,DRAIN dim
    class CALL lit
```

| | |
|---|---|
| **in**  | listener (a stored handle to the handler) + `payload` |
| **out** | the handler runs: `unit-frame` reads `newHealth/maxHealth` and redraws the bar |

The handler was stored as a reference at registration, so there is no re-lookup. Its
arguments are placed on the script VM's own stack — scalars as copied values, an object
argument (a unit, a frame) as a value resolved from a registry reference — and it is
invoked through a protected call, so a faulting handler cannot take down the fire loop.

---

### Stage 6 — the handler returns: rewind and restore

```mermaid
flowchart LR
    IN["event fired<br/>(name + payload)"] --> HASH["hash the name"]
    HASH --> MAP["index the id in the id-to-list map"]
    MAP --> WALK["walk the listener list"]
    WALK --> CALL["call a handler"]
    CALL --> CLEAN["handler returns:<br/>rewind the stack, restore state"]
    CLEAN --> WALK
    WALK --> DRAIN["list done:<br/>drain deferred changes"]
    classDef dim fill:#f4f4f4,stroke:#bbb,color:#888
    classDef lit fill:#ffe9a8,stroke:#d49a00,stroke-width:3px,color:#000
    class IN,HASH,MAP,WALK,CALL,DRAIN dim
    class CLEAN lit
```

| | |
|---|---|
| **in**  | the handler has returned |
| **out** | the VM stack is rewound to where it was before the call (results popped, then the pushed arguments) and the call-frame state (taint tag, recursion depth) is restored; nothing is freed — the arguments were stack slots and VM-owned objects |

This is the step a naive model forgets. The subprocess does not end at "called the
handler": after each handler it **undoes its own setup** — one stack-top rewind drops
everything it pushed — then loops back to the next listener and repeats Stage 5–6.
`combat-log` runs and rewinds the same way. Because nothing was allocated per call, the
cleanup is a pointer move, not a free.

---

### Stage 7 — list exhausted: drain deferred changes

```mermaid
flowchart LR
    IN["event fired<br/>(name + payload)"] --> HASH["hash the name"]
    HASH --> MAP["index the id in the id-to-list map"]
    MAP --> WALK["walk the listener list"]
    WALK --> CALL["call a handler"]
    CALL --> CLEAN["handler returns:<br/>rewind the stack, restore state"]
    CLEAN --> WALK
    WALK --> DRAIN["list done:<br/>drain deferred changes"]
    classDef dim fill:#f4f4f4,stroke:#bbb,color:#888
    classDef lit fill:#ffe9a8,stroke:#d49a00,stroke-width:3px,color:#000
    class IN,HASH,MAP,WALK,CALL,CLEAN dim
    class DRAIN lit
```

| | |
|---|---|
| **in**  | every listener has run and cleaned up |
| **out** | busy flag lowered; the deferred-registration queue is replayed (adds/removes that arrived mid-walk apply now); here it is empty, so nothing happens |

The fire is complete. One named event became two handler calls, each run and torn down in
turn; the producer never knew the consumers and the consumers never knew each other.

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
