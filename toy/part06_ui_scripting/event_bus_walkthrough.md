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

**Going in:** a producer fires the event

```
name    = "UNIT_HEALTH"
payload = { unit: 0xF13000..A2, newHealth: 18500, maxHealth: 20000 }
```

The important thing about the payload is that the bus never looks inside it. The bus
routes on the **name**; the payload is opaque cargo, carried through untouched and
handed to each handler at the end. So as we light up the stages, watch the **name**
transform (name → id → list) while the payload just rides along — after this first
stage we will simply call it `payload (unchanged)`.

Three consumers have already registered — `unit-frame` and `combat-log` on
`UNIT_HEALTH`, `bag-addon` on `BAG_UPDATE` — so the map already holds:

```
0x359e..  (UNIT_HEALTH) -> [ unit-frame, combat-log ]
0xef63..  (BAG_UPDATE)  -> [ bag-addon ]
```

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
| **out** | `id = 0x359e..` + `payload (unchanged)` |

The **name** is hashed once to a fixed integer. From here on the bus routes in integers —
every later step is an int lookup, never a string compare. The payload is not touched.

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
| **in**  | `id = 0x359e..` + `payload (unchanged)` |
| **out** | `list = [ unit-frame, combat-log ]` + `payload (unchanged)` |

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
| **in**  | `list = [ unit-frame, combat-log ]` + `payload (unchanged)` |
| **out** | two pending calls, each carrying `payload (unchanged)`; a **busy flag** is raised on this list so any registration during the walk is deferred, not applied in place |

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
| **in**  | two pending calls, each with `payload (unchanged)` |
| **out** | each handler finally opens the payload: `unit-frame` reads `newHealth/maxHealth` and redraws the bar; `combat-log` records the change on `unit`. Busy flag lowered, deferred queue drained (empty here) |

Note the payload was opaque for the entire trip and is read for the first time *here*,
by the handlers — the bus routed on the name and never looked inside.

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
