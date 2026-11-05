# Walkthrough: one event flowing through the bus

*Companion to the chapter **The Event System**. This traces a single fired event
through the hub, one step at a time, showing what the value looks like at each hop.
Nothing here runs — read it top to bottom and watch the event become a set of handler
calls.*

## The setup

Before anything fires, three consumers have subscribed. None knows the others exist;
each just registered a handler for a named event:

| Subscriber | Registered for | Handler does |
|---|---|---|
| unit-frame | `UNIT_HEALTH` | redraw the health bar |
| combat-log | `UNIT_HEALTH` | record the damage |
| bag-addon | `BAG_UPDATE` | refresh bag slots |

Registration has already built the bus's one data structure — a map from **event id**
to a **listener list**:

| Event id (hashed name) | Listener list |
|---|---|
| `hash("UNIT_HEALTH")` → `0x359e…` | [ unit-frame, combat-log ] |
| `hash("BAG_UPDATE")` → `0xef63…` | [ bag-addon ] |

## The flow: a producer fires `UNIT_HEALTH` with `health=42`

A producer somewhere in the engine calls `fire("UNIT_HEALTH", health=42)`. It does
**not** name a recipient. Follow the value:

| Step | What happens | The value / state at this point |
|---|---|---|
| 0 | A producer fires by **name** | `name = "UNIT_HEALTH"`, `payload = health=42` |
| 1 | The name is **hashed** to a stable integer id (once) | `id = 0x359e…` |
| 2 | The id **indexes the map** — an integer lookup, not a string compare | `list = [ unit-frame, combat-log ]` |
| 3 | The bus raises the list's **busy flag** (re-entrancy guard on) | `busy = true` |
| 4 | **Deliver** to listener 1 | `unit-frame.handler(health=42)` → "redraw health bar" |
| 5 | **Deliver** to listener 2 | `combat-log.handler(health=42)` → "record damage" |
| 6 | List fully walked; **lower the busy flag** | `busy = false` |
| 7 | **Drain** any mutations deferred during the walk | pending queue empty → nothing to do |

The producer learned nothing about who ran. The two handlers ran without knowing each
other. That decoupling is the entire point: the bus turned one named fire into two
handler calls, keyed only by a hashed id.

```mermaid
flowchart LR
    P["producer fires<br/>name=UNIT_HEALTH<br/>payload=health=42"] --> H["hash the name<br/>id = 0x359e.."]
    H --> M["index the map by id<br/>list = [unit-frame, combat-log]"]
    M --> D1["deliver -> unit-frame<br/>redraw health bar"]
    M --> D2["deliver -> combat-log<br/>record damage"]
```

## The interesting step: a listener mutates the list mid-flow

Now suppose one subscriber, on being delivered the event, **subscribes a new listener
while the bus is still walking the list**. This is the case that would corrupt a naive
bus (you cannot append to a list you are iterating). Watch the guard handle it:

| Step | What happens | The value / state at this point |
|---|---|---|
| 0 | Fire `UNIT_HEALTH` again | `list = [ unit-frame, combat-log, boss-timer ]`, `busy = true` |
| 1 | Deliver to unit-frame, combat-log | (as before) |
| 2 | Deliver to **boss-timer** — whose handler calls `register(UNIT_HEALTH, late-one)` | a mutation arrives **during** the walk |
| 3 | Bus sees `busy = true` → **defers** the add instead of mutating the live list | `pending = [ ("add", late-one) ]` |
| 4 | Walk finishes; `busy = false` | the list the loop walked was never touched |
| 5 | **Drain** the pending queue → apply the deferred add | `list = [ unit-frame, combat-log, boss-timer, late-one ]` |

The list being iterated was never modified underneath the loop; the change took effect
only once delivery finished. The next fire will include `late-one`.

## Where this maps back

- The **map from hashed id → listener list** is the bus's whole structure (chapter:
  *The Event System*, the "it's a map, not a dispatcher" section).
- The **busy flag + deferred queue** is the re-entrancy guard (same chapter).
- The runnable version of this exact flow is [`event_bus.py`](event_bus.py) — run it to
  watch the same steps print live.

*Confidence: the hashed-name → id → listener-list dispatch and the deferral guard are
`(Certain)`. The per-subscriber invoke internals beyond "call the handler" are out of
scope here (the architecture is the subject, not the exact calling convention).*
