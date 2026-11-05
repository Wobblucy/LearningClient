"""
event_bus.py  --  a toy of the client's event hub (see the chapter "The Event System")

THE PATTERN
-----------
A large interactive program has dozens of places that announce "something changed"
(a unit took damage, a bag filled, a spell came off cooldown) and dozens of places
that want to react. Wiring every producer directly to every consumer is O(producers x
consumers) coupling and a maintenance nightmare.

The event hub breaks that coupling with one idea: producers fire an event BY NAME and
know nothing about who listens; consumers register FOR A NAME and know nothing about
who fires. In between sits a map from event id -> list of listeners. The name is
hashed to a fixed integer id once, so dispatch is an integer-keyed lookup, not a
string compare.

The subtlety the real client handles (and this toy reproduces) is RE-ENTRANCY: a
listener can register or unregister another listener WHILE the bus is mid-dispatch,
walking the very list being mutated. The guard is a per-list "busy" flag: while a list
is being delivered, mutations are deferred into a pending queue and applied after
delivery finishes. That keeps the walk safe without copying the list on every fire.

WHAT THIS FILE IS NOT
---------------------
Not the client's code. It is the generic publish/subscribe pattern the client uses,
written plainly so the mechanism is on its face. No network, no real clock: the demo
at the bottom scripts every event so a run is deterministic and reads the same whether
or not you execute it.
"""

from __future__ import annotations
from dataclasses import dataclass, field


def hash_event_name(name: str) -> int:
    """Name -> stable integer id.

    The real client uses a 64-bit avalanche hash (the same family it uses to key its
    hashed containers). The POINT, not the exact function, is what matters here: a
    name maps to a fixed id once, so the bus dispatches on an int, never a string.
    Python's hash() would do, but we want a stable value across runs for a readable
    demo, so we use a tiny explicit FNV-1a.
    """
    h = 0xCBF29CE484222325
    for b in name.encode("utf-8"):
        h = ((h ^ b) * 0x100000001B3) & 0xFFFFFFFFFFFFFFFF
    return h


@dataclass
class _Listener:
    token: int          # a stable handle so a listener can unregister itself later
    handler: callable    # called as handler(payload)


@dataclass
class _ListenerList:
    """One event id's subscribers, plus the re-entrancy guard for that id."""
    listeners: list[_Listener] = field(default_factory=list)
    busy: bool = False                      # True while this list is being delivered
    pending: list[tuple] = field(default_factory=list)  # deferred (op, listener) while busy


class EventBus:
    def __init__(self) -> None:
        # event id -> _ListenerList.  This is the whole bus: a map, not a dispatcher.
        self._lists: dict[int, _ListenerList] = {}
        self._next_token = 1

    # -- registration -------------------------------------------------------------

    def register(self, name: str, handler) -> int:
        """Subscribe `handler` to `name`. Returns a token you can later unregister."""
        eid = hash_event_name(name)
        lst = self._lists.setdefault(eid, _ListenerList())
        token = self._next_token
        self._next_token += 1
        entry = _Listener(token, handler)

        if lst.busy:
            # Mid-dispatch on this id: defer the add so we don't mutate the list the
            # fire loop is walking right now. Applied when delivery finishes.
            print(f"    [bus] '{name}' is mid-dispatch; DEFERRING a new listener (token {token})")
            lst.pending.append(("add", entry))
        else:
            lst.listeners.append(entry)
        return token

    def unregister(self, name: str, token: int) -> None:
        eid = hash_event_name(name)
        lst = self._lists.get(eid)
        if not lst:
            return
        if lst.busy:
            print(f"    [bus] '{name}' is mid-dispatch; DEFERRING removal of token {token}")
            lst.pending.append(("remove", token))
        else:
            lst.listeners = [x for x in lst.listeners if x.token != token]

    # -- firing -------------------------------------------------------------------

    def fire(self, name: str, payload=None) -> None:
        """Deliver `payload` to every current subscriber of `name`."""
        eid = hash_event_name(name)
        lst = self._lists.get(eid)
        if not lst or not lst.listeners:
            print(f"  fire '{name}' (id {eid & 0xffff:#06x}..): no listeners")
            return

        print(f"  fire '{name}' (id {eid & 0xffff:#06x}..) -> {len(lst.listeners)} listener(s)")
        lst.busy = True                     # raise the guard: mutations now defer
        try:
            for entry in lst.listeners:     # safe to walk: no in-place mutation while busy
                entry.handler(payload)
        finally:
            lst.busy = False                # lower the guard
            self._drain_pending(lst)        # now apply anything that was deferred

    def _drain_pending(self, lst: _ListenerList) -> None:
        if not lst.pending:
            return
        print(f"    [bus] draining {len(lst.pending)} deferred mutation(s)")
        for op, arg in lst.pending:
            if op == "add":
                lst.listeners.append(arg)
            elif op == "remove":
                lst.listeners = [x for x in lst.listeners if x.token != arg]
        lst.pending.clear()


# ---------------------------------------------------------------------------------
# DEMO -- scripted, deterministic. This is the diagram, executed.
# ---------------------------------------------------------------------------------

def _demo() -> None:
    bus = EventBus()

    # Three unrelated consumers subscribe. None knows the others exist.
    bus.register("UNIT_HEALTH", lambda p: print(f"      unit-frame: redraw health bar -> {p}"))
    bus.register("UNIT_HEALTH", lambda p: print(f"      combat-log : record damage -> {p}"))
    bus.register("BAG_UPDATE",  lambda p: print(f"      bag-addon  : refresh slots"))

    print("1) A producer fires UNIT_HEALTH. It does not know who listens:")
    bus.fire("UNIT_HEALTH", "health=42")

    print("\n2) A producer fires BAG_UPDATE (a different id, a different list):")
    bus.fire("BAG_UPDATE")

    print("\n3) The re-entrancy case. A listener registers ANOTHER listener while the")
    print("   bus is still delivering UNIT_HEALTH -- the add must defer, not corrupt")
    print("   the list being walked:")

    def late_subscriber(payload):
        print(f"      boss-timer : saw {payload}, and now subscribes a NEW handler mid-fire")
        bus.register("UNIT_HEALTH", lambda p: print(f"      late-one   : (this only fires NEXT time) {p}"))

    bus.register("UNIT_HEALTH", late_subscriber)
    bus.fire("UNIT_HEALTH", "health=10")

    print("\n4) Fire once more. The deferred listener from step 3 is now live:")
    bus.fire("UNIT_HEALTH", "health=10 (again)")


if __name__ == "__main__":
    _demo()
