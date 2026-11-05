# Inside an MMO Client: An Architecture



---

# Part I — Why and How We Look

*The shape of a large client, and how to read this book.*



# The Shape of a Client


*A large MMO client is one of the more demanding pieces of consumer software ever shipped — and this book is a tour of how one is built.*

## The thing being built

Picture the problem from the engineering side. You are building the client for a massively multiplayer game: a single desktop application that has to render a continuous 3D world, talk to a server many times a second, hold thousands of game objects in memory at once, drive a dense interface, and stay responsive while all of it happens together. It must run for years, survive a decade of feature additions, and never show the player a seam. The result is a large, layered piece of software — tens of megabytes of code — that is far more than a game loop with graphics bolted on.

That size is the first thing to take seriously. A program this large is not designed once; it is designed continuously, by many hands, over a very long time. The interesting questions are architectural. How do you let the world, the renderer, the network, and the interface all run without tripping over each other? How do you add a modern storage layer to a codebase that predates it by fifteen years without rewriting everything beneath? How do you let players extend the interface without letting them break the game? This book is about those answers.

So this is not a tutorial on writing a game, and it is not a survey of graphics techniques. It is an attempt to explain *how a system of this kind is put together*: the design decisions a two-decade-old codebase accreted, the ones a modern rewrite imposed, and the places where the two meet awkwardly. The subject happens to be a game client. It could as easily be a browser or a trading terminal; the lessons about structure would transfer. The game is simply an unusually rich example.

## Why this kind of client is worth a book

Most software is either small enough to be uninteresting or so sprawling that no single reader can hold it in their head. A mature MMO client sits in a rare middle band: coherent enough to be understood, large and layered enough to be worth the effort. Several things in particular make it a good teacher.

**It runs untrusted code on purpose.** The client embeds a full scripting language and hands it to anyone. The interface is not a fixed, compiled thing; it is assembled at runtime from scripts, many of them addons written by strangers and loaded off disk, running against the same interface objects as the code the developers shipped. That is a genuinely hard design problem: let third-party code drive the real user interface, but never let it make the decisions the game reserves for the player. An entire subsystem exists to solve it: a taint-tracking guard that marks values touched by untrusted code and refuses those marks at the operations that matter. A system that chooses to run arbitrary foreign code *and then has to contain it* is a far better lesson in security design than one that simply walls the foreign code out.

**It is built to defend itself.** A client that interacts with a remote service cannot assume it runs in friendly territory, and this one is hardened accordingly. Parts of it carry anti-tamper machinery: control-flow flattening that turns a simple function into a state machine, a scattering of obfuscated identifiers over specific sensitive routines, and, most striking, a loader shell. The executable on disk advertises almost nothing; it carries only a handful of imports and leans on a companion loader module to resolve everything else and to bring most of its own code pages into memory at runtime. (That loader is a separate module with its own version stamp, and the two should never be conflated: this book is about the client executable.) The defensive layer is itself a design subject — a set of trade-offs between protection, performance, and maintainability that few applications ever have to weigh.

**It is layered in time.** The client's subsystem taxonomy descends, remarkably intact, from the game's first release twenty years ago — a console-variable registry initialized before anything else, a GUID-keyed object manager, an opcode-based world protocol — while newer layers sit directly on top of the old ones. A modern entity-component storage layer with cache-friendly archetype storage coexists with the original object-oriented hierarchy. A template-based rendering backend that generates per-API device classes at compile time replaced a virtual-dispatch design from a decade ago. Reading this client is reading an architecture's whole life at once: the original bones, the refactors layered over them, and the seams where a twenty-year-old decision still constrains a new one. That is a lesson a greenfield codebase cannot teach, because greenfield codebases have no past to argue with.

**It has real engineering taste in it.** Scattered through the client are decisions that reward a close reader: custom fixed-block allocators sitting on top of a tagged general heap, with separate leak-accounting threaded through nearly every destructor; a per-frame event bus in place of a classic game loop, so that rendering and world-update are themselves just handlers; a packet dispatcher that chose self-describing, per-subsystem components over a single central lookup table, trading a little speed for a lot of decoupling. None of these are the obvious textbook choice. Each one is a small argument about trade-offs, made by people shipping to millions of players, and each repays the work of reconstructing the argument.

## Architecture, not momentary state

One distinction runs underneath the whole book, so it is worth stating plainly: this is a book about *mechanism*, not about any particular run of the program.

The architecture of a client is a stable fact. The shape of a structure, the field a record holds, the wiring between subsystems, the branch a condition takes — these are properties of the design, true every time the program runs. What a given field *happened to hold* at one instant — which unit's health was live, which code path fired on some afternoon — is not architecture; it is a momentary value, and it tells you almost nothing about how the system is built. This book is about the former. When a chapter describes a unit frame, it describes the design that produces it, not the number it showed once.

That focus sets the standard for how confidently the book speaks. Where a claim about the design is solid, the text states it plainly and marks it `(Certain)`. Where something is known in shape but not in full — a count still being tallied, a path understood in outline — the text says so and marks it `(Likely)`. And where a mechanism is genuinely not pinned down — a function whose body resists analysis, a routine whose behavior is still open — the book marks it `(Unverified)`, names the boundary, and stops, rather than inventing what lies behind it. An honest "how it then does this is not established" is worth more than a confident fabrication, and you will find the honest version here every time.

Two boundaries hold everywhere and are worth fixing in mind before the chapters begin: the server is a black box (the book describes only what the client does, never what the server computes), and the exact byte-level layout of data on the wire or in memory is an implementation detail left aside — the architecture is the subject, not the encoding. As a quick key for the whole book:

```mermaid
flowchart LR
    subgraph KEY["Confidence key - every claim carries one"]
        direction TB
        C["(Certain): design is solid, stated plainly"]
        L["(Likely): known in shape, not yet in full"]
        U["(Unverified): mechanism not pinned down; boundary named"]
    end
    subgraph BOUND["Two fixed boundaries"]
        direction TB
        BB["The server is a black box: only the client side is described"]
        SCOPE["Exact byte layout (wire and memory) is out of scope: architecture, not encoding"]
    end
```

## What this book is, and is not

A few boundaries, set now so they hold for the rest of the book.

It is **architecture, told as a narrative.** Each chapter takes one subsystem — the scripting guard, the packet dispatcher, the memory allocators, the rendering backend — and walks how it actually works, in the client's own vocabulary where that vocabulary is available, with the mechanism shown rather than merely asserted. It is written for a reader who already knows what a hash map, a vtable, a thread pool, and a callback are, and who wants to see how a particular demanding program put those pieces together.

It is **not complete, and does not pretend to be.** A codebase this size is not fully understood by anyone outside the team that wrote it. Some subsystems are mapped end to end; others are known only in outline; a few sit behind the defensive layer and are harder to reach. The chapters that follow are honest about which is which. That honesty is not a disclaimer tacked on at the edges; it is the method. The value of studying a client of this kind is that you can afford to be exactly as certain as the design evidence lets you be, and no more.

The book is organized subsystem by subsystem — the containment of untrusted scripts, the packet protocol and its dispatcher, the memory allocators, the object and storage layers, the rendering backend, and the defensive machinery that wraps them. Each part can be read on its own, but they accumulate into a single picture: how a large, long-lived client holds a live world together. Before the chapters take those pieces apart one at a time, here is the whole shape in a single frame — the map every later chapter hangs on:

```mermaid
flowchart TB
    SERVER["THE GAME SERVER<br/>(black box: sends state, accepts commands)"]

    subgraph NET["The Network Boundary"]
        direction TB
        WIRE["The wire: sockets, one connection per traffic class"]
        SER["Serialization: decode bytes into messages"]
        DISP["Message dispatch: route each message to a handler"]
        WIRE --> SER --> DISP
    end

    subgraph DATA["The Object and Data Model"]
        direction TB
        UPD["The object-update message: apply server state"]
        WORLD["The live object world: entities keyed by stable name"]
        REF["Standing data tables: static reference data"]
        UPD -->|"applies to"| WORLD
        REF -->|"describes"| WORLD
    end

    subgraph SPINE["The Engine Spine"]
        direction TB
        LOOP["Per-frame loop and scheduler"]
        BUS["Event bus and timers"]
        LOOP --> BUS
    end

    subgraph UI["The UI and Scripting Runtime"]
        direction TB
        TREE["The frame tree"]
        SCRIPT["The embedded scripting language"]
        BRIDGE["The native-command bridge"]
        TREE --> SCRIPT --> BRIDGE
    end

    subgraph SUBS["Supporting Subsystems / Reading the World Back"]
        direction TB
        AWARE["Items, social rosters, world-awareness surfaces"]
    end

    PLAYER["THE PLAYER"]

    WOVEN["WOVEN THROUGH EVERY LAYER ABOVE<br/>(not a layer of their own):<br/>- The Security Model (taint): constrains every user-reachable surface<br/>- Hiding the Round-Trip (latency): speculate locally, reconcile with the server<br/>- Memory and Containers: the primitives every layer is built from"]

    %% Inbound spine: server state reaches the player
    SERVER -->|"sends state"| WIRE
    DISP -->|"decoded into"| UPD
    WORLD -->|"read by"| AWARE
    AWARE -->|"drawn into"| TREE
    SUBS -->|"shown to"| PLAYER

    %% The engine spine drives the per-frame work the UI runs on
    SPINE -->|"drives each frame"| UI

    %% Outbound return path: player action goes back out
    PLAYER ==>|"acts on"| BRIDGE
    BRIDGE ==>|"issues command"| WORLD
    WORLD ==>|"sends command"| DISP
    DISP ==>|"out over"| WIRE

    class WOVEN crosscut
    classDef crosscut stroke-dasharray:5 5,fill:#f6f6f6,stroke:#888
```

With that stance set, the rest of the book gets to work, one subsystem at a time.



---

# Part II — The Engine Spine

*The frame loop and the machinery every later subsystem runs inside.*



# The Execution Loop


*Every interactive client is driven by something that runs over and over; this one is driven not by a hand-written game loop but by a per-frame pump that drains an event bus and lets registered work run.*

## Why it exists

A client like this has to do a great deal, repeatedly, forever: read input, advance timers, step animations, talk to the server, lay out and draw a frame, and hand that frame to the display, and then do it all again, dozens of times a second, for as long as the player is logged in. Something has to sit at the center and drive that repetition. In the textbook design, that something is a *game loop*: an explicit top-level function, usually easy to find, that reads roughly

```
while running:
    poll_input()
    update(dt)
    render()
    present()
```

and calls each stage in a fixed order every pass. It is the first thing you look for when you open an unfamiliar engine, because it is the spine the whole program hangs off.

That is not the shape this client takes, or at least not the shape it *presents*. When you go looking for the spine, there is no single `update → render → present` sequence to point at. The per-frame work is not a hard-coded call list; it is a set of handlers that subsystems registered at startup, pumped each frame by draining an event bus. Rendering and world-update are not top-level calls at the head of a loop; they are themselves driven through the same per-frame dispatch everything else uses. The practical consequence, noted plainly in the architecture overview, is that there is no "main loop" to grep for. There is a dispatcher and a registration table, and the frame is what happens when the dispatcher runs.

This is not an accident of obfuscation. It is a design stance. A fixed call list couples the engine's innermost loop to every subsystem that wants a turn: add a feature that needs per-frame work and you must edit the loop. A registration-and-dispatch model inverts that. Each subsystem announces, at startup, the events it cares about; the per-frame pump then drains whatever has accumulated and lets the registered handlers run. The loop stops being a list of everyone's work and becomes a mechanism for *running* work that was declared elsewhere. For a client assembled from many independently-owned subsystems, that decoupling is the whole appeal: the same instinct that shapes the inbound packet dispatcher, met here at the level of the frame itself.

## The mechanism

### The frame is a drain, not a script

The thing that recurs each frame is best understood as a *pump*: a step that looks at what has queued up (timers that elapsed, input that arrived, events that subsystems raised) and lets the handlers registered for that work run, once, in order, before the frame moves on. Conceptually:

```
each frame:
    advance timers and clocks
    take in input and net events that arrived
    drain the event bus:
        for each pending event:
            run every listener registered for it
    lay out and render what changed
    present the frame
```

The important word is *drain*. The frame does not call a fixed set of subsystems by name; it works through a queue of events, and the contents of that queue are whatever the running subsystems and the outside world produced since the last pass. Two frames rarely do the same work in the same order, because two frames rarely have the same events pending. The shape is stable; the contents are not.

### The real event bus: a hashed listener map

The bus the frame drains is a concrete structure, and it needs naming precisely. The client's event system is **the UI event bus**: not a single central "fire" primitive that every event flows through, but a *map from event id to a list of listeners* (Certain). *The Event System* is the chapter that walks this structure in full; the execution loop needs only enough of its shape to say what the per-frame drain actually does to it.

In brief, then: the map is a chained hash map. An event id is hashed to a bucket, the bucket holds a list of listener entries, and firing an event means walking that one list and invoking each listener. The hash is not a throwaway; it is the same MurmurHash3 finalizer the client uses elsewhere for its data caches, reused here to key the event table. Registering a listener hashes the event id, finds or creates its listener list, scans it to avoid duplicating a listener already present, and appends the new one otherwise. Unregistering removes it with a swap-to-last. The map grows itself: when the ratio of entries to buckets crosses a load-factor threshold, it rehashes into twice as many buckets. All of this (the map identity, the key hash, the listener list, register and unregister) is settled (Certain).

So "drain the event bus" means, concretely: for each event that fired, look up its listener list in this map and call the listeners on it. That is the per-frame dispatch: not a switch over event types baked into one function, but a lookup into a table that every subsystem contributed to at startup.

### Mutating the bus while it is draining

The subtlety the client takes care to get right pins down how the per-frame dispatch actually behaves, so it earns a walk-through here even though *The Event System* covers the same guard from the subscription side. A listener, while it runs, may want to register or unregister listeners: a handler for one event decides it no longer cares about another, or wants to start caring. But the dispatch is in the middle of walking a listener list. Mutating that list underfoot (growing it, shuffling entries during a swap-to-last removal) while a loop is iterating it is the classic way to corrupt an iteration.

The client guards against this with a deferral mechanism (Certain). Each listener list carries a flag that is raised while that list is being dispatched. When a registration request arrives and finds the flag raised, it does not touch the live list. Instead it appends a small record, `{event id, listener, opcode}`, where the opcode says *register* or *unregister*, to a separate deferred-registration queue. The mutation is remembered, not applied. Once the dispatch unwinds and the list is no longer being walked, the queue drains and the remembered mutations take effect. The queue even cancels redundant pairs: a deferred register followed by a deferred unregister of the same listener, both arriving before the drain, annihilate rather than churn the list.

```
register(event, listener):
    list = listener_map[event]
    if list.is_dispatching:          # mid-drain: don't touch the live list
        deferred_queue.add(event, listener, REGISTER)
    else:
        if listener not in list:
            list.append(listener)

# after a dispatch finishes walking a list:
drain_deferred_queue()               # apply the remembered register/unregisters
```

This matters beyond its own correctness. A deferral-and-drain guard only exists because there is a dispatch to defer *around*; you do not build re-entrancy protection for a loop you never run. The presence of this machinery establishes that the per-frame model is a genuine *dispatch with drain* (Certain): fire an event, set the guard, walk the listeners, clear the guard, then flush the mutations that accumulated while the guard was up.

### The main thread runs this; the pool does not

All of the above runs on the **main thread**. The frame pump, the event-bus drain, the UI scripting-bridge dispatch that invokes handlers: that is the main thread's job, and it is the thread that advances the game each frame. This is the boundary worth drawing clearly, because the client is emphatically not single-threaded.

Alongside the main thread, the client runs a process-wide **thread pool** whose role is *offload*, not driving the frame. The pool is organized as three priority tiers, each an independent pool of worker threads fed by its own bounded queue; *The Threading Model* covers its internals. What matters to the execution loop is the division of labor. Workers never run the frame loop; when they have no job, they park and wait. The main thread, for its part, never blocks waiting on the pool's queue: it either submits work fire-and-forget, or, when it needs results before it can continue, it attaches a wait group and keeps itself busy running those very jobs rather than stalling. The clearest example of this handoff is per-frame text-effect build work (Certain): instead of computing it inline on the frame pump, the main thread hands a build job to the pool's low-priority tier every frame and moves on.

That is the real shape of "the execution loop" on a modern client. It is not one thread spinning a loop. It is a main thread pumping a per-frame drain of an event bus, with a pool of workers beside it absorbing the heavy, parallelizable build work so the frame pump does not have to do it inline.

```
main thread:                         worker threads (the pool):
  each frame:                          loop:
    drain event bus (run handlers)       take a job off my tier's queue
    submit heavy builds to the pool  --->   run it
    (optionally) wait, assisting         park when the queue is empty
    render + present
```

## Worked example: a per-frame handoff

Here is one concrete, proven path through the boundary, start to finish. Each frame, the text-effect manager has build work to do: the geometry and state for the floating text effects the client shows. It does not do that work on the frame pump itself. Its per-frame tick packages the work as a job and submits it to the thread pool's low-priority tier (Certain). The main thread's frame pump returns immediately from the submit and carries on with the rest of the frame.

On the other side of the boundary, a pool worker that was parked on its tier's queue wakes, takes the job, runs the build, and parks again. The result is ready for a later stage of the frame to consume. Nothing about the frame pump blocked; the expensive build happened on a worker; the main thread stayed free to keep draining events and advancing the frame. That is the characteristic main-thread-to-pool handoff in miniature, and it is the clearest end-to-end example of it, which is why it is the one told here rather than a composite.

## How it connects

The execution loop is the stage on which the rest of the book's subsystems perform, so nearly everything connects to it.

**It feeds, and is fed by, the event bus.** The per-frame drain is the consumer of the UI event bus; the subsystems that register listeners are the producers. *The Event System* owns that bus (its map, its hashing, its register/unregister path) and this chapter is the loop that drains it. The chapters on the UI and on individual gameplay systems are, from this chapter's point of view, descriptions of *who registered what* and *what their handlers do*; the loop is the thing that runs them.

**It borders the inbound network path.** Received packets do not interrupt the frame arbitrarily; the packet dispatcher's handlers frequently enqueue a net-event node to be drained rather than finishing all their work on the receive path, exactly so that state changes land on the main thread's terms during the frame rather than racing it. *The Packet Dispatcher* tells that story from the network side; this chapter is the other end of the same queue.

**It drives the timer sweep.** The "advance timers and clocks" step at the head of the drain is where the client's due-timer work runs — the once-per-frame pass that fires whatever deferred-timer work has come due. *Timers and Scheduling* owns that sweep and its registries; this chapter only places it in the frame, as the first thing the pump does before it drains events.

**It sits above the thread pool.** The loop is the pool's principal client. *The Threading Model* describes the pool's tiers, its lock-free queues, and its wait-group completion; this chapter only needs the boundary — main thread drives the frame, pool absorbs offload, and the two meet at submit-and-maybe-wait.

## What's open

The top-of-loop dispatch function is the gap that matters, so name it first.

**The top-of-loop invoke routine is not pinned (Unverified).** This is the central open item, and it must not be papered over. Everything above describes the per-frame model (the hashed listener map, the deferral-and-drain guard, the main-thread-versus-pool boundary) and every one of those pieces is settled (Certain). What is *not* established is the exact routine that sits at the top of the loop and invokes the listeners: the standalone fire/dispatch step. The dispatch is carved into the body of a larger routine rather than standing on its own, and the invoke loop itself has not been pinned to a single entry. So the honest statement is this: the client fires events through the UI event bus and dispatches them per frame with a re-entrancy-safe drain (Certain) — the deferral machinery could only exist to serve a dispatch — but the precise step that forms the invoke loop is undetermined (Unverified). This chapter deliberately describes the loop by its *behavior* and never claims a specific top-of-loop routine it cannot show.

**The per-frame-versus-global registration split is not fully mapped (Unverified).** The client distinguishes between an event registered globally and one registered against a specific frame (the per-frame registration path), and there is native-side filtering: a unit-event registration that narrows delivery to a particular unit token. How that split is represented in the listener map, and exactly how the filtering gates delivery, are not established. The mechanism of *registration and dispatch* is settled (Certain); this particular refinement of *which* listeners a given event reaches is left for later work.

## Design takeaway

**A loop that runs declared work rather than a loop that is the work.** A classical game loop hard-codes the order of operations and must be edited whenever a subsystem wants a turn. This client replaces that with a per-frame pump over an event bus: subsystems declare their interest at startup by registering listeners, and the frame simply drains whatever fired and runs what was declared. The cost is that there is no single readable spine — the "loop" is a dispatcher plus a registration table, not a call list — but the payoff is that the innermost loop is decoupled from everyone's features, and heavy work is pushed sideways onto a thread pool instead of being wedged into the pump. It is the same modularity-over-directness trade the client makes at its network seam, applied to the beat of the frame itself.



# The Per-Frame Scheduler


*Once per frame the client gives every active UI frame a turn to run its `OnUpdate` Lua handler, handing each the same elapsed-seconds delta — and it does so by walking a plain linked list of active frames with no throttle, no budget, and no cap, firing every one of them unconditionally.*

## Why it exists

The interface is full of things that have to update continuously rather than only when poked. A cast bar slides toward empty; a nameplate follows its unit across the screen; a cooldown swipe wipes around a button; an addon's custom clock repaints itself. None of these is driven by a discrete event; there is no "the bar moved a pixel" message from the server. They are driven by the passage of time, and the interface needs a way to say "give me a turn every frame and tell me how much time went by."

The interface-scripts contract for that turn is `frame:OnUpdate(self, elapsed)`: register an `OnUpdate` script on a frame, and the client calls it once per frame with `elapsed`, the number of seconds since the last frame. That one hook is the interface's entire heartbeat for time-shaped work. Most animated UI, and a great deal of addon logic, hangs off it.

The design question this chapter answers is how the client *delivers* that turn. There are tempting sophisticated answers: scan a hash of registered handlers, recurse the frame tree, budget the pass so a frame full of expensive `OnUpdate` handlers cannot blow the frame time. The client chooses none of them. It keeps an intrusive linked list of the frames that are currently active, walks it once per frame inside the UI pump, and calls each frame's update virtual unconditionally: no scan, no tree recursion, no budget. The simplicity is deliberate, and the cost of that simplicity is pushed somewhere specific: onto the addon authors who write `OnUpdate` handlers. This chapter is a sibling of *The Execution Loop* (which owns the per-frame pump this walk lives inside) and *Timers and Scheduling* (which owns the client's deferred-timer API, a scheduler layered on top of this very hook); it is the piece between them, the raw per-frame turn that both build on.

## The mechanism

Here is the whole single per-frame pass in one view: one tick computes one delta, the root-UI-frame pump walks the intrusive list of active frames firing each one's `OnUpdate` virtual unconditionally through the shared taint-instrumented pcall, and the pump's other steps follow — all sharing that one delta.

```mermaid
flowchart TD
    tick["Frame tick (per-frame unit tick)"] --> delta["Compute elapsed delta:<br/>(now - prev) ms * 0.001 seconds<br/>computed once, forwarded unchanged"]
    delta --> pump["The one root-UI-frame pump<br/>(called once per frame)"]
    pump --> head["Walk the intrusive list of active frames<br/>(follow next from head - NOT a hash scan)"]
    head --> more{"Reached head again?"}
    more -->|"no: next active frame"| fire["Call frame's OnUpdate virtual with elapsed<br/>(unconditional - no budget/throttle check)"]
    fire --> gather["Gather type-10 'onupdate' slots<br/>from the shared handler registry"]
    gather --> push["Push elapsed onto Lua stack"]
    push --> pcall["Shared taint-instrumented pcall<br/>(same spine as every frame script)"]
    pcall --> head
    more -->|"yes: walk done"| drain["Deferred-change drain"]
    drain --> layout["Layout recompute"]
    layout --> anim["Anim-group ticks<br/>(same elapsed delta)"]
    anim --> render["Render / paint"]

    note1["No throttle, no budget, no cap:<br/>the loop has no budget-check branch;<br/>every active frame fires every frame"]
    note1 -.-> fire
    note2["Likely: list membership policy<br/>(enqueue predicate) not fully established -<br/>the list is populated at runtime by show/hide"]
    note2 -.-> head
```

### One pump, called once per frame

The `OnUpdate` walk is not a loop of its own. It lives inside the client's single per-frame UI pump: the root-UI-frame pump that *The Execution Loop* describes as the per-frame drain. The root UI frame is the UI root, the frame manager singleton, and its pump is called once per frame from the in-game tick, the per-frame unit tick. The same pump is reached from the front-end (login/idle) path too, so the UI updates in both the in-game and menu loops.

The ordering around the pump is fixed (Certain): each frame, the game tick first advances the world and unit state, *then* calls the UI pump, and rendering follows. So `OnUpdate` fires after the frame's game-state update and before the frame is drawn: it sees this frame's world, and its effects land in this frame's picture.

Inside that single pump, the `OnUpdate` walk is one step among several, and they all share one thing: the same per-frame elapsed delta, loaded once at the top of the pump. The sibling steps in the same pump function are the deferred script/state-change drain, the layout-dirty recompute, the `OnUpdate` walk itself, the animation-group ticks, and the render/paint virtuals. The frame is this one pass; `OnUpdate` is a stop along it, not a separate loop competing with it.

### The walk is an intrusive list, not a scan

The structure the pump walks is the single most important design fact here, and it is the one most easily gotten wrong by assuming the client does the obvious thing. There is a global hash that maps a frame to its registered scripts, the handler registration table that `SetScript` and `HookScript` write into. The intuitive design would walk *that* every frame, looking for frames with an `OnUpdate` registered. The client does not. That hash is touched only by the registration family (`SetScript`, `HookScript`, and friends) and never read by the per-frame pump at all.

Instead, the client keeps an **intrusive linked list of active frames**, with the list head embedded directly in the root-UI-frame singleton and a list node embedded inside each frame. Walking it is cheap and pointer-pure: follow `next` from the head until you come back to the head. Because the node is embedded in the frame at a fixed position, recovering the owning frame from a node is just pointer arithmetic — subtract the node's offset and you have the frame itself. No hash lookup, no allocation, no indirection through a separate container.

```
pump(RootUIFrame):
    elapsed = RootUIFrame.frame_delta_seconds   # loaded once, this frame's delta
    node = RootUIFrame.active_list.head.next
    while node != RootUIFrame.active_list.head:  # circular list: stop at the head
        frame = containing_frame(node)          # node is embedded in the frame
        frame.vtable.on_frame_update(frame, elapsed)   # the per-frame virtual
        node = node.next
```

The call in the loop body is a virtual dispatch: the pump loads the frame's vtable and calls a fixed slot — the frame's "per-frame update" virtual — passing `this = frame` and `elapsed` as the float argument. This matters for two reasons. First, it means the pump itself is blind to *what* kind of frame it is walking: a plain frame, a scroll frame, a button, each is just "a thing with a per-frame-update virtual," and the frame's own class decides what that virtual does. Second, it is the seam between the generic C++ frame machinery and the Lua `OnUpdate` hook: for frame classes that can carry an `OnUpdate` script, that virtual is the thing that eventually calls Lua.

What the list contains is "active frames"; membership is managed by a separate routine that migrates frames into the active list, gated on a frame's shown/active bit. The precise enqueue predicate is the one genuinely open detail here, and it is addressed in the boundary section below; what is settled is that the pump walks whatever is in this list and calls every member's update virtual (Certain).

### The elapsed clock, forwarded unchanged

The `elapsed` the pump hands each frame is the client's global per-frame delta, in seconds. It is computed once per frame, before the pump runs, by the frame-time update: read the millisecond timer, take the difference from the previous frame's reading, and scale by one one-thousandth to convert milliseconds to seconds as a float.

```
# frame-time update, once per frame, before the pump
now_ms       = query_ms_timer()
frame_delta  = (now_ms - prev_ms) * 0.001    # seconds, as a float
prev_ms      = now_ms
frame_counter += 1
```

That single float is exactly the interface-scripts `elapsed` contract: seconds since the last frame. The pump loads this value once at its top, into a register, and forwards it *unchanged* to every frame it walks: the same delta goes to the first frame in the list and the last. There is no per-frame recomputation, no per-handler clock read; one number is stamped for the frame and shared by everything the pump touches, `OnUpdate` handlers and animation ticks alike.

(The underlying millisecond timer is a monotonic-clamped tick counter. Which operating-system primitive it ultimately wraps, a high-resolution counter or a coarse tick count, is an implementation detail beyond this discussion and does not matter to the `OnUpdate` contract; the delta is `(now − prev)` milliseconds scaled to seconds (Certain).)

### The dispatch spine: the same taint-instrumented pcall as everything else

When the pump calls a frame's update virtual on a frame that can carry Lua scripts, that virtual does a small amount of C++ bookkeeping and then funnels into the `OnUpdate` script-fire routine. And here is the key structural fact: `OnUpdate` is *not* special-cased. It fires through the exact same spine every other frame script uses: the same gather-slots → push-arguments → taint-instrumented pcall path that *Input Events and the Frame They Hit* describes for a button's `OnClick` and that *Timers and Scheduling* routes its deferred-timer callbacks through.

The update virtual first guards on a "blocked/forbidden" flag — if the frame is marked blocked, it returns without firing — and clears a dirty bit. Then it calls the `OnUpdate` fire with the frame, an error handler, and the elapsed delta. The fire routine does three things:

```
fire_on_update(frame, elapsed):
    slots = gather_scripts(frame, type = 10)        # type 10 == "onupdate"
    for slot in slots:                              # no-op if there are none
        lua_pushnumber(L, elapsed)                  # the one argument the handler gets
        taint = setup_taint(frame, slot.flag)       # same taint/aspect setup as any script
        taint_pcall(slot.ref, taint, nargs = 1)     # the shared taint-instrumented pcall
```

Three details pin this to the shared mechanism rather than a parallel one:

**Script type 10 is "onupdate."** The client holds a table of widget-script-type names, and slot index 10 in that table points at the string `"onupdate"`. The fire routine asks the gather step for type-10 slots specifically, so what it collects is exactly the frame's `OnUpdate` handlers. This is also why the walk is cheap even for frames with nothing to do: if a frame has no type-10 slot, the gather returns nothing and the fire is a no-op. The pump called the frame's virtual regardless; the virtual simply had no Lua to run.

**The handler lives in the shared handler-closure registry.** The per-slot handler is a reference into the same Lua registry table (`0xffffd8f0`) that the whole frame-script family uses: the table where `SetScript` stores handler closures, the table the attribute-change fire and the has-handler query both read. `OnUpdate` is a member of that table like any other script; it is not stored or resolved differently.

**The pcall is taint-instrumented.** The actual call into Lua goes through the shared, taint-aware fire, bracketed by the taint/aspect setup that governs whether the handler's writes are treated as tainted. This is the client's security barrier around untrusted Lua, and `OnUpdate` sits behind it exactly as a bound key's handler does. An addon's `OnUpdate` is governed no more loosely than its `OnClick`.

The only thing that distinguishes `OnUpdate` from its sibling fires is the one argument it pushes. The zero-argument scripts push nothing; a value-changed script pushes a float and a bool; a scroll-range script pushes two floats; `OnUpdate` pushes a single number, the elapsed seconds. Same spine, different payload. The scheduler does not reinvent dispatch; it reuses the frame-script fire and feeds it the frame delta.

### No throttle, no budget, no cap

The defining design decision of this subsystem is a negative (Certain): there is **no per-frame throttle, no time budget, and no handler cap** on the `OnUpdate` pass. The walk visits every node in the active list and calls every frame's update virtual, every frame, unconditionally. The loop has no clock check that would stop it early, no running tally of how many handlers it has fired, no "we have spent enough time this frame, defer the rest" bail. The only gates anywhere in the path are the two already described: the blocked/forbidden flag on the frame, and the no-op when a frame has no type-10 slot. Neither is a budget; the first is a per-frame correctness guard, the second just means "nothing to run here."

This is not an oversight; it is the simplicity the design is built on. A budget would make `OnUpdate` delivery *conditional* and *unpredictable*: a handler might run this frame or might be deferred, depending on how much the frames ahead of it in the list consumed. By refusing a budget, the client makes the contract dead simple and perfectly predictable: *every* active frame's `OnUpdate` runs *every* frame, full stop. An addon author can reason about it exactly: your handler fires once per frame, you get the real elapsed delta, and nothing silently skips you.

The cost of that predictability is pushed onto the addon authors. Because nothing throttles the pass, a slow `OnUpdate` handler directly lengthens the frame; there is no engine-side safety net absorbing it. The classic interface-scripts discipline of accumulating `elapsed` inside a handler and only doing real work every so often ("sum the deltas, act when they cross a threshold") exists precisely because the engine will otherwise call you unconditionally on every single frame. The client provides the raw, unthrottled heartbeat; the responsibility for using it cheaply is the handler's.

There *is* per-handler cost accounting in the fire path, but it is measurement, not throttling. Each pcall is bracketed by timestamp reads that accumulate into per-addon CPU-usage counters, the plumbing behind the client's script-profiler and its "CPU usage" readouts. It records how long a handler took; it never uses that number to gate or skip execution. (One nearby constant that looks like it might be a throttle — a `0.75` value sitting near the handler registration hash — is the hash's load factor, unrelated to this pump.)

## Worked example: a cast bar slides for one frame

Follow one `OnUpdate` from the tick to the Lua handler. A cast bar is on screen, animating toward full as a spell casts; it has an `OnUpdate` script registered that advances its fill based on elapsed time.

1. The in-game tick, the per-frame unit tick, runs this frame. It advances world and unit state first. Just before that, the frame-time update has already computed this frame's delta — say the frame took 16 milliseconds, so the delta is `0.016` seconds.
2. The tick calls the root-UI-frame pump. The pump loads the frame delta — `0.016` — once, into a register.
3. The pump starts walking the active-frame list from the head. The cast bar frame is shown and active, so its node is in the list.
4. Reaching the cast bar's node, the pump recovers the frame from the node by pointer arithmetic, loads the frame's vtable, and calls its per-frame update virtual with `this = cast bar` and `elapsed = 0.016`.
5. The cast bar's update virtual checks it is not blocked, clears its dirty bit, and funnels into the `OnUpdate` fire with the frame, an error handler, and `0.016`.
6. The fire gathers the frame's type-10 ("onupdate") script slots — the cast bar has one. For that slot it pushes the number `0.016` onto the Lua stack, sets up the taint context for the handler, and calls the handler closure through the shared taint-instrumented pcall. The cast bar's Lua `OnUpdate(self, 0.016)` runs, nudging the bar's fill forward by `0.016` seconds' worth of progress.
7. The pump moves to the next node and does the same for the next active frame — with the *same* `0.016`. Every frame in the list this pass sees `0.016`.
8. The pump finishes the list and returns. Later in the same frame, the UI is drawn, and the cast bar appears a notch fuller than last frame.

Note what did not happen: no hash was scanned to find frames with an `OnUpdate`; no budget check decided whether the cast bar "deserved" its turn; no clock was re-read per frame. One delta, computed once, forwarded unchanged, delivered to every active frame through a virtual call and the common script-fire spine.

## How it connects

**It lives inside the execution loop.** The `OnUpdate` walk is not a loop of its own — it is one step of the single per-frame root-UI-frame pump that *The Execution Loop* owns. That chapter describes the pump as the per-frame drain; this chapter is the specific step inside it that gives frames their per-frame Lua turn, sharing the one frame-delta the pump loads.

**It fires through the scripting runtime's taint barrier.** The final mile — calling the Lua handler — is the same gather → push → taint-instrumented pcall spine that *Input Events and the Frame They Hit* uses for a bound key's handler and that the broader scripting-runtime machinery uses for every frame script. `OnUpdate` is the type-10 member of that family; it differs only in pushing the elapsed delta as its one argument.

**It is what the deferred-timer API is built on.** *Timers and Scheduling* describes the client's deferred-timer API — its fire-next-frame, one-shot, and repeating-timer calls — as a native per-frame timer registry. In this client, that registry is driven from the Lua side — the standard interface-scripts pattern of a dedicated manager frame carrying an `OnUpdate` handler that services the timers each frame. In other words, the deferred-timer callbacks fire *because* a manager frame rides this very `OnUpdate` pump. (The native pump shows no C-side timer-ring drain, which is consistent with the Lua-driven model; confirming the exact manager frame is an interface-scripts trace and is left to that chapter.)

**It shares the pump with animation ticks.** Animation-group ticks are a sibling step in the same pump and route through the same `OnUpdate` fire to run an animation group's own `OnUpdate`, using the same frame delta (Certain). So "an animated frame" and "a frame with an `OnUpdate` script" are two faces of the same per-frame, single-delta pass.

## What's open / the boundary

**The exact enqueue predicate of the active list (Unverified).** The pump walks whatever is in the active-frame list, and frames are migrated into that list gated on a shown/active bit. What is *not* fully settled is the precise membership predicate: whether a frame with no `OnUpdate` handler is also enqueued (and merely no-ops at the fire) or is excluded from the list entirely. The fire-gate is settled (Certain) — a frame with no type-10 slot runs nothing — but whether the list is "all shown frames" versus "all shown frames that need per-frame service" is not established, because membership is built up at runtime by show/hide (Likely). The chapter does not assert which it is; it asserts only what is settled — the pump calls the update virtual for every member of whatever is in the list (Certain).

**The deferred-timer servicing site is cross-chapter.** That the deferred-timer API is driven by an `OnUpdate` handler on an interface-scripts manager frame is consistent with the absence of any C-side timer drain in this pump (Likely), but the Lua manager frame itself belongs to *Timers and Scheduling*. It is out of scope for this native-side chapter; stated here only as the connection, not as a native mechanism.

**The identity of the millisecond timer is immaterial.** The delta is `(now − prev)` milliseconds scaled to seconds (Certain); which OS primitive the millisecond counter wraps is an implementation detail beyond this discussion, because it does not change the `OnUpdate` contract.

Everything else in the chapter — the pump is called once per frame from the tick, the walk is an intrusive active-frame list rather than a hash scan or tree recursion, the single frame delta forwarded unchanged, the type-10 dispatch through the shared taint-instrumented pcall, and the absence of any throttle, budget, or cap — is settled from the tick down to the pcall (Certain).



# The Threading Model


*The client does its interactive work on one main thread and offloads the rest; this chapter is about the offload engine — one thread pool, three priority tiers, each a pool of many workers — and the lock-free plumbing that feeds it.*

## Why it exists

A game client has a hard real-time obligation it cannot miss: it must produce a frame on a steady cadence. Everything the player feels as responsiveness (the camera turning, the action bar lighting up, the world redrawing) hangs off a single pump that runs once per frame on the main thread. (That pump is the subject of *The Execution Loop*.) The main thread's time budget inside a frame is tiny and non-negotiable.

But plenty of the work the client must do does not fit in that budget and does not need to. Building the geometry for floating combat-text effects, preparing model and animation data, standing up a newly streamed chunk of world, resolving a movement route across a zone: these are chunky, bursty jobs. Doing any of them inline on the main thread would stall the frame. So the client does what almost every modern interactive engine does. It keeps the frame loop on the main thread and shoves the heavy, deferrable work onto a pool of background worker threads.

The interesting part is not *that* it has a thread pool (that much is unsurprising) but the specific shape the client chose, and one misreading that shape invites. It is easy, from a one-line summary, to picture "a three-tier pool" as *three threads*, one per tier. That is wrong, and getting it wrong changes how you reason about everything downstream. The client runs **one pool with three priority tiers, and each tier is itself a pool of many worker threads.** The rest of this chapter is about how that pool is built, how work gets into it without locks, and how a submitter waits for its results without ever deadlocking.

## The mechanism

### Three tiers, each a pool of workers

The pool has exactly three priority tiers: **Low (0), Mid (1), High (2)** (Certain). The tier count is structural — the initializer runs a loop over exactly three tiers, and that "3" is a constant, not a configured value. This is the one number about the pool that is genuinely fixed.

What is *not* fixed, and what the "not three threads" correction turns on, is how many workers live inside each tier. Each tier is an independent pool of **N worker threads**, and N comes from console variables — a separate per-tier thread-count limit for the High, Mid, and Low tiers respectively — clamped against the machine's CPU topology. At startup the pool queries the CPU, computes a ceiling, and sizes each tier under it:

```
maxThreadsForCpu = clamp(coreCount - reservedThreads, 2, 64)

for tier in {Low, Mid, High}:          # exactly three, structural
    want   = cvar_limit_for(tier)       # per-tier thread-count console variable
    count  = (want < 2) ? sharedMinimum : min(want, maxThreadsForCpu)
    spawn 'count' worker threads for this tier
```

So a given tier is somewhere between two and sixty-four threads, depending on the player's hardware and settings. The exact live count is a runtime value (console-variable settings multiplied against core count) and is therefore out of scope here; the research deliberately reports the *configured limits and the clamp logic*, not a single number that would only be true of one machine. On top of the pool, the client runs several dedicated, non-pool threads for specific jobs (a watchdog, route resolution, voice, networking), each created directly rather than drawn from a tier. The practical upshot: a real session runs a dozen-plus threads, not three.

Laid out in space, the anatomy makes the "not three threads" point unmistakable: the pool is three *tiers*, and each tier is itself a work ring fed to many workers, with all tiers sharing one recycle stack.

```mermaid
flowchart TB
    MT["Main thread<br/>(runs the frame loop;<br/>submits work, never blocks on a ring)"]

    subgraph POOL["The worker pool (one process-wide singleton)"]
        direction TB
        subgraph HIGH["High tier (2)"]
            direction TB
            HR["Work queue (bounded MPMC ring)"]
            HW["N worker threads<br/>(count set at startup)"]
            HR --> HW
        end
        subgraph MID["Mid tier (1)"]
            direction TB
            MR["Work queue (bounded MPMC ring)"]
            MW["N worker threads<br/>(count set at startup)"]
            MR --> MW
        end
        subgraph LOW["Low tier (0)"]
            direction TB
            LR["Work queue (bounded MPMC ring)"]
            LW["N worker threads<br/>(count set at startup)"]
            LR --> LW
        end
        RS["Shared recycle stack (free list of job objects)"]
    end

    MT -->|"submit to a tier"| HR
    MT -->|"submit to a tier"| MR
    MT -->|"submit to a tier"| LR

    HW -.->|"return finished job"| RS
    MW -.->|"return finished job"| RS
    LW -.->|"return finished job"| RS
    RS -.->|"reuse job object"| MT
```

Each tier gets its own fixed-size control block — a contiguous region holding that tier's queue, its ticket counters, and its running-worker accounting. The three blocks sit back to back in one global array, so "tier N" is just an index into that array. When the pool spins up a worker, it hands it a one-megabyte stack and a tier-and-index name like "pool High 0". A failure to create a worker is treated as fatal, which tells you the pool is considered core infrastructure, not a nice-to-have. One console variable, a per-thread-allocator toggle, when enabled gives High-tier workers a dedicated per-thread heap arena so that allocation-heavy high-priority jobs do not contend on the global allocator. (The arena exists and is installed per worker, gated on the High tier specifically (Certain); how that arena manages its blocks internally is an implementation detail beyond this discussion — see *Allocators and Object Lifetime* for the client's broader allocator machinery.)

### Two lock-free structures, kept deliberately separate

A background pool needs two things that are easy to conflate: a way to pass *work items* to workers, and a way to *recycle the little objects* that describe those work items. The client uses a different lock-free structure for each, and keeping them separate is a design decision worth naming, because the two have different access patterns.

**The per-tier work queue is a bounded MPMC ring:** a fixed array of 131,072 cells, each carrying a sequence number, in the Vyukov single-array style. Many producers (any thread submitting work) and many consumers (the tier's workers) share it with no lock, coordinating purely through atomic ticket counters and per-cell sequence words. It is *bounded* (a fixed ring, not a growable list) and it is the queue of *work*.

**The job objects themselves are recycled through a Treiber free-stack** — a lock-free LIFO of free job slots. When a submitter needs a job object it pops one off this stack; when a job finishes it is pushed back. The job slots are a fixed pool of fixed-size records (the deferred-work job), and the free-stack's nodes are tagged pointers: the node address lives in the low bits and a 16-bit counter, the ABA tag, lives in the high bits, re-stamped on every push and pop. That tag is the classic guard against the ABA problem, where a pointer is popped, reused, and pushed back so fast that a competing compare-and-swap cannot tell the stack changed underneath it.

Why two structures and not one? Because the work queue needs *ordering and backpressure within a tier* (a ring with sequence cells gives you exactly that, a bounded, FIFO-ish hand-off), while job recycling just needs a fast, order-indifferent pool of reusable slots (a stack is the cheapest thing that works). Conflating them — say, a single Treiber stack used as the work queue — would have thrown away the ring's bounded backpressure: workers only ever touch their own tier's ring, with no per-worker deques and no cross-tier stealing (Certain). So this is *not* a work-stealing scheduler; it is a fixed set of per-tier MPMC rings.

### The ring: producer publishes, consumer waits

The ring's correctness is the heart of the design, and the producer's writes line up with the consumer's reads cell-for-cell (Certain). Both sides compute the *same* cell from a ticket using the *same* bit-spread hash (which scatters consecutive tickets across cells so adjacent submissions do not thrash the same cache line), and they rendezvous on that cell's sequence word.

The producer — invoked when work is submitted to a tier — claims a ticket, finds its cell, writes the job, and publishes:

```
enqueue(tier, jobIndex):
    loop:
        t    = atomic_load(tier.producerTicket)
        cell = ring[ hash(t) ]
        if cell.seq == t:                      # cell is free for this generation
            if CAS(tier.producerTicket, t, t+1):   # claim the ticket
                cell.jobIndex = jobIndex
                cell.seq = t + 1                   # PUBLISH: now visible to a consumer
                wake_one_parked_worker(tier)       # futex wake
                return
        # else cell not ready (ring full this generation): retry / run inline
```

The consumer — the worker loop — mirrors it exactly, claiming a consumer ticket, waiting for the matching cell to be published, taking the job, and then advancing the cell into its next generation so a future producer can reuse it:

```
worker_loop(tier):
    install_priority_and_optional_arena(tier)
    loop:
        t    = atomic_load(tier.consumerTicket)
        cell = ring[ hash(t) ]                  # same hash as the producer
        if cell.seq - (t + 1) is available:     # producer has published this cell
            if CAS(tier.consumerTicket, t, t+1):
                job = jobSlots[ cell.jobIndex ]
                cell.seq += RING_SIZE           # advance generation: cell reusable
                run_job(job)
                continue
        park_on_futex(tier)                     # ring empty: sleep until woken
```

What makes these two the same ring is that the hash, the sequence-word location, and the generation stride (the ring size added to the cell's sequence to retire it) are identical between the producer and the consumer (Certain). When a worker finds its ring empty it decrements the tier's running count and parks on a futex-class wait; the producer's `wake_one_parked_worker` is what rouses it. This is a textbook bounded MPMC ring, and it earns the name from its matched operations, not from a label.

### Waiting for results without deadlocking: the job-count barrier

Fire-and-forget submission is the easy case — hand the job to a tier and move on. The harder case is a submitter that needs its batch of jobs *finished* before it proceeds. For that the client has a **job-count wait group**: a small object carrying a growable list of (tier, job) descriptors and a single job-count word.

A submitter that wants to wait builds a wait group, submits its batch against it, and blocks until the count hits zero. Each job, as it finishes, decrements the count; the last one to reach zero wakes the waiter. So far this is an ordinary countdown latch. The subtlety is what happens when the submitter is *itself* one of the pool's threads, or when every worker is already busy. A naive countdown latch here can deadlock: the submitter blocks waiting for jobs that can only run on workers that are all blocked (possibly on *their* own wait groups), and nothing drains the queue.

The client avoids this with a **wait-assist**: while blocked on its count, the submitting thread does not merely sleep — it dequeues and runs *its own group's* jobs itself.

```
wait_for(group):
    flush_batch_to_tier_rings(group)            # commit all descriptors under the group lock
    while group.jobCount > 0:
        job = try_dequeue_own_job(group)        # a job whose owner == this group
        if job != none:
            run_job(job)                        # the waiter does the work itself
        else:
            block_briefly()                     # nothing of ours to run; yield
```

A dequeued job is matched to the group by an owner field stored on the job, so the assisting thread only runs work that belongs to the group it is waiting on. The effect is that a wait can never deadlock under saturation: the thread that needs the result becomes, if necessary, the thread that produces it. This is the single most important robustness property of the whole design, and it is what lets the main thread safely use a wait group at all. It keeps making forward progress instead of surrendering the frame to a stall.

## Worked example: the text-effect manager hands a build job to the Low tier

The clearest end-to-end submitter is the text-effect system, the machinery behind floating combat numbers and similar on-screen effects, and it is the characteristic example of the main-thread-to-pool handoff (Certain).

Once per frame, as part of the main-thread pump, the text-effect manager's per-frame tick runs. Rather than build each effect's geometry inline (which would spend the main thread's scarce frame budget on work that can finish a frame or two later without anyone noticing), it packages the build work as a job and submits it to the pool with a **priority byte of 0 — the Low tier** (Certain).

```
textEffectManager.perFrameTick():          # runs on the MAIN thread, once per frame
    describe build work as a job
    submit(job, priority = Low)            # priority byte 0
    # ... main thread continues the frame immediately; it does not wait here
```

From there the job rides the path the previous sections described: the submission is a producer write into the Low tier's ring; a Low-tier worker, parked on the futex, is woken, claims the job via its consumer ticket, and runs the build off the main thread. The result is that per-frame visual build work happens *beside* the frame rather than *inside* it.

It is worth being careful about how much this one example settles. The text-effect manager offloads to the Low tier every frame from the main-thread pump (Certain); that is the anchor for "the main thread submits; the pool executes." It does **not** let us assign tiers to the other known submitters. Rendering and world-object/liquid initialization, the animation and model-submit cluster, and route resolution all *reach the pool* (Certain), but the exact priority byte each one passes is **not established** (Likely) — the specific tier for each is an open detail at each submission site. The honest statement is: the categories of offloaded work are known (per-frame visual build, model and animation prep, world-stream initialization, route resolution), but only the text-effect→Low mapping is settled (Certain); the others' specific tiers are open.

## How it connects

**Upstream**, the pool is stood up once, as part of core service bring-up — the message-handler registration path drives the pool's initialization — and torn down once at shutdown, which drains and frees every tier. It is a process-wide singleton: one set of three tier blocks for the whole client.

**The main thread** is the pool's primary customer and its counterpart. The frame loop and the UI event drain — the subject of *The Execution Loop* — run exclusively on the main thread; workers never run the frame loop, and when idle they sleep on a futex rather than spin. The main thread, for its part, never blocks on a ring the way a worker does: it either submits fire-and-forget (as the text-effect tick does) or uses a wait group whose wait-assist keeps it progressing. That asymmetry *is* the threading boundary: the main thread owns the frame; the pool owns the offload.

**Downstream and sideways**, the pool touches the allocator subsystem: the optional per-thread arena for High-tier workers is a deliberate move to keep allocation-heavy background jobs off the shared allocator's lock, and the job slots themselves are a fixed recycled pool rather than per-job heap churn. The client's broader allocator and object-lifetime story is told in *Allocators and Object Lifetime*; the pool is one of its tenants.

## What's open / the boundary

Two things are deliberately out of scope, and two are honestly open boundaries.

- **Per-tier worker counts are a runtime value, out of scope by design.** The tier *count* is fixed at three (Certain), but the number of workers inside each tier is set by console variables and the CPU clamp at startup. There is no single true number to report; the chapter gives the configured limits (the per-tier thread-count console variables) and the clamp (two to sixty-four, core-count-driven) instead, which is what is actually static.
- **The exact tier for the render, animation, and route submitters is an open detail (Likely).** These all submit to the pool (Certain), but the specific priority byte each one passes is not established. Only the text-effect manager's Low-tier submission is settled (Certain); the specific tier for the rest is left to the reader.
- **The per-thread allocator arena's internals are an implementation detail beyond this discussion.** That High-tier workers install a dedicated heap arena when the console variable is set is settled (Certain); how that arena manages its blocks beyond "a per-worker heap is enabled" is out of scope here.
- **Work-stealing is absent as far as the design shows (Unverified).** No per-worker deques and no cross-tier job migration appear anywhere; workers only touch their own tier's ring (Certain). The design therefore does not use work-stealing — but "there is definitively no stealing anywhere" is a negative that cannot be fully closed, so it is stated as what the design shows rather than as a proof of absence.

## Design takeaway

**Separate the queue of work from the recycling of work descriptors, and make a blocked waiter help itself.** The client pairs a bounded per-tier MPMC ring (ordered, back-pressured work hand-off) with a Treiber free-stack (cheap, order-indifferent object reuse) because the two jobs have different needs, and it adds a wait-assist so that depending on the pool can never stall the thread that depends on it. The three-tier structure is the coarse priority knob on top; the fine engineering is in the lock-free rendezvous and the deadlock-proof wait. It is a clean example of an engine spending its complexity budget exactly where the real-time obligation demands it: at the seam between the one thread that must never stall and the many that do the heavy lifting.



---

# Part III — The Network Boundary

*How bytes get on and off the wire and become messages.*



# The Wire


*This is where the game stops being an idea and becomes bytes on a socket: the thin seam at which the client reads a server message off the wire and writes its own commands back.*

## Why it exists

Everything else in this part of the book assumes a supply of messages. The dispatcher assumes a decoded message with an opcode in hand; the handlers assume a payload already sitting in a buffer. Something has to actually move the bytes — pull them off the network connection on the way in, push them back out on the way out — and that something is the subject of this chapter.

The job sounds trivial and mostly is: the client is, at bottom, a program holding open a TCP connection to a realm server, reading from it and writing to it. But two things make the seam worth a chapter. The first is that the client does not call the operating system's networking functions the way an ordinary program does; it reaches them through a layer of deliberate indirection that hides even the fact that a `recv` is happening. The second is a question that matters for everything built on top: *is the realm game stream encrypted on the wire?* The client is full of TLS machinery, so the natural assumption is yes. The answer, for the realm stream specifically, is no (Certain), and getting that right changes how you read every byte above this layer.

A note on "the connection," because the plural matters later. A modern client does not hold a single socket to the server; it holds more than one, and the game deliberately routes different message types down different connections. A realm connection carries one class of traffic and an instance connection carries another, and because they are independent TCP streams, ordering is only guaranteed *within* one connection, never *across* the pair (Certain). That split is the architectural fact behind a whole family of client-side timing quirks. This chapter is about the mechanism of one such socket — how bytes get on and off it — and treats the multi-connection routing as context rather than its subject.

## The mechanism

### The shim: calling Winsock without naming it

The client does not call a networking function through its name. It calls it *through a constant* that looks, at first, like a bug:

```
recv_count = (*(code*)0x8000000000000010)(socket, buffer, length)
```

A call through a constant, and an impossibly large one at that, with the top bit set, far outside any address the program's own code lives at. It is not a bug. It is the client's import-hiding scheme, and it is the same scheme everywhere on the networking path.

The constant decodes in two halves. The high bit (`0x8000000000000000`) is a tag that means "this is an unresolved import slot, not a real pointer." The low byte is an **export ordinal** — the numeric index of a function in `ws2_32.dll`, the Windows Sockets library. So `0x80` `...` `10` is "ordinal 16," and ordinal 16 of `ws2_32.dll` is `recv`. The client never links `recv` by name; it tags each networking call with the ordinal of the Winsock function it wants, and a runtime patch — the same indirection the loader uses for its own imports — rewrites the tagged constant into the real function pointer before the call executes.

There is a table behind this, a dispatch array where each eight-byte slot holds either one of these `0x80`-tagged ordinals (still waiting to be resolved) or an already-patched pointer. The slots are reached by computed index at runtime, so nothing names them directly — the same deliberate opacity. The ones that carry the realm stream are the ones this chapter needs:

```
0x80..10   ordinal 16   recv        read bytes from the socket
0x80..13   ordinal 19   send        write bytes to the socket
0x80..0a   ordinal 10   ioctlsocket query the socket (FIONREAD backpressure)
0x80..6f   ordinal 111  WSAGetLastError   read the error after a failed call
```

A fair caution: the "low byte equals ws2_32 ordinal" rule holds for the pure socket calls (Certain). `recv`, `send`, `socket`, `connect`, `ioctlsocket`, `setsockopt`, and `WSAGetLastError` all match both the ordinal map and their call-site argument shapes. It is *not* a universal law. At least one slot in the family resolves to a generic read/write primitive that operates on kernel handles as well as sockets, not to a pure Winsock export, which is why attribution here rests on call-site behavior and not on the ordinal number alone. For the realm recv and send that this chapter traces, the behavior is unambiguous (Certain).

### Reading: the recv loop

The inbound side lives in a single connection method — call it the data-available handler — that the socket layer invokes when the connection has bytes ready. The method is a small state machine; the branch that matters is the one for a fully connected realm socket. In that state it runs a read loop, and the read is exactly the shim call above:

```
on data available, while connected:
    n = recv(socket, stack_buffer, 4064)       # shim ordinal 16
    if n < 1:
        err = WSAGetLastError()                 # shim ordinal 111
        if err is WOULDBLOCK: break             # nothing more to read right now
        else: tear the connection down
    account for n bytes received
    frame = { stack_buffer, n }                 # wrap as an iovec
    hand frame to the pipe                       # -> the reassembly sink
    if over the time budget: break              # ~15 ms, then yield
```

Three details here are load-bearing for what sits above.

**The buffer is a plaintext stack buffer.** The `recv` reads straight into a four-kilobyte buffer on the stack and hands those bytes onward with nothing in between — no `SSL_read`, no decrypt filter, no AEAD call anywhere on this path (Certain). This resolves a tempting contradiction: the client is unquestionably full of OpenSSL and TLS 1.3 code, and it would be natural to assume the realm stream rides through it. It does not. The TLS machinery belongs to the login-service connections and to the client's QUIC paths; the realm game socket reads cleartext. Whatever protects that stream, it is not transport encryption at the socket.

**The read loop is cooperative, not greedy.** It does not drain the socket dry and block waiting for more. It reads what is available, and it carries a time budget — on the order of fifteen milliseconds — after which it breaks out and returns, even if more might arrive. A game client cannot afford to sit in a networking call while frames are due, so the budget is the client refusing to let the network starve the render loop. When the socket genuinely has nothing left, `recv` returns a would-block error, `WSAGetLastError` confirms it, and the loop exits cleanly rather than treating it as a failure.

**The error channel is out-of-band.** Notice there is no errno. A failed Winsock call returns a sentinel, and the actual reason is fetched by a *second* call, `WSAGetLastError` (shim ordinal 111). The loop leans on this to tell a routine would-block ("try again later") apart from a real teardown condition: the same two-step every Winsock program performs, here wearing the shim's disguise.

Each chunk the loop reads is wrapped as a small descriptor — a pointer-and-length pair — and handed to a receive pipe hanging off the connection. In the synchronous case the pipe's reassembly entry is called inline; in an alternate mode the bytes are copied into a queued node for a drain thread to pick up later. Either way, what leaves this loop is raw bytes plus a count. The work of finding message boundaries in that byte soup and extracting an opcode happens *inside* the pipe, one layer up, and that layer is where this chapter's honesty section plants its flag.

### Writing: the send drain

Outbound is the mirror image, and simpler. When the client has a command to send, the bytes ultimately leave through a thin wrapper around a single Winsock call:

```
send_raw(socket, buffer, length):
    if length > INT_MAX: length = INT_MAX       # clamp
    return send(socket, buffer, length, flags=0) # shim ordinal 19
```

That wrapper sits directly beside the `recv` wrapper — same shape, same argument layout, same clamp, referenced from the same connection transport table, one calling the `send` slot where the other calls the `recv` slot. They are plainly a sibling pair: one reads the socket, one writes it. And the socket they operate on is the *same* handle (Certain). The outbound `send` runs on the identical connection socket the inbound `recv` reads from, which is exactly what you would expect of one bidirectional TCP connection.

State this flatly. The client *does* contain the "scatter/gather" overlapped-send Winsock function, `WSASend`, and it would be a reasonable guess that a high-throughput game client drains its outbound queue through it. The guess is false for the realm path. That function's slot is referenced from exactly one place — a standalone blocking client unrelated to the game connection — and no code in the realm connection's family touches it. The realm stream is written with plain `send`, ordinal 19 (Certain). The fancier primitive is present but unused here.

A second caution: the *lowest* link — how a queued outbound command threads from the send queue through to that `send` wrapper — is known in outline but not every intermediate step (Likely). What *is* settled is the endpoint: the realm socket's outbound bytes leave via `send` (ordinal 19) on the connection's own socket handle (Certain). The identity of the write primitive does not depend on that one intermediate hop.

### What the seam does and does not do

Step back and the shape is clean. This layer is a pair of Winsock calls wearing an import-hiding disguise, wrapped in a cooperative read loop with a time budget on the way in and a thin clamp-and-send on the way out, both operating on one plaintext TCP socket. It moves bytes. It does not interpret them. It does not know what an opcode is. Finding message boundaries, pulling out the opcode, and routing to a handler all happen *above* it — in the reassembly pipe and then in the dispatcher, which is the next chapter. The seam's entire contract is: bytes in, bytes out, cleanly and without blocking the game.

## Worked example: a melee-swing result arrives

Follow one real message inbound as far as this layer carries it. The server has resolved a melee swing and sends the client a swing-result message — the melee-swing combat-log message, in the client's own opcode space. On the wire it is just bytes in the realm stream's TCP flow.

1. **The socket becomes readable.** The OS signals that the realm connection has data. The socket layer invokes the connection's data-available handler, which finds the connection in its fully-connected state and enters the read loop.

2. **`recv` pulls the bytes into cleartext.** The loop issues `recv(socket, stack_buffer, 4064)` through shim ordinal 16. The swing-result bytes land in the plaintext stack buffer, with no decryption step touching them here. `recv` returns the count.

3. **The chunk is wrapped and handed up.** The loop wraps the buffer and count as a descriptor and passes it to the connection's receive pipe. The read loop's job for this chunk is done; it checks its time budget and either reads again or yields.

4. **The seam's story ends; the opcode's begins.** Inside the pipe, the byte stream is reassembled into a framed message and its opcode is recovered. From there the dispatcher routes it into the combat subsystem, which eventually writes a predicted health value onto the struck unit. That onward path is the dispatcher chapter's and the object model's to tell. What *this* chapter establishes is the first, physical step: the swing-result message existed as cleartext bytes in a stack buffer, read off a plain TCP socket by a `recv` the client took pains not to name (Certain).

The outbound mirror is the same story in reverse: when the client sends a command (a cast request, a movement update), the bytes are handed to `send_raw`, clamped, and written to the identical socket with `send`, ordinal 19. Server message in via `recv`; client command out via `send`; one plaintext socket for both.

## How it connects

**Above this layer** sits the reassembly pipe and then **The Packet Dispatcher**. This seam hands up raw bytes; the pipe turns the byte stream into discrete opcode-tagged messages; the dispatcher's chain walk routes each message to the one subsystem that claimed its opcode. The dispatcher chapter explicitly assumes "a decoded message with an opcode in hand" as its input; this chapter is the layer that begins producing the bytes that become that input. The two chapters meet exactly at the pipe.

**Beside this layer** is the multi-connection structure. A realm connection and an instance connection are independent sockets, each running its own copy of the read loop described here, each a separate plaintext TCP stream. Because they are separate, a message on one cannot be ordered against a message on the other — TCP only orders within a single connection. That is the architectural root of the reversed-arrival timing effects documented elsewhere (a health update and an attacker-state update riding different connections, for instance); the seam this chapter describes is where that independence physically lives, one read loop per socket.

**Below this layer** is the operating system and the import-hiding scheme shared with the loader. The `0x80`-tagged ordinal trick is not unique to networking. It is the client's general method for reaching external functions without naming them in a way static analysis can follow, and the loader uses the same mechanism for its own imports. Networking is simply the most legible place to watch it work, because the ws2_32 ordinal map is public and fixed.

## What's open

The reassembly body one hop up is the gap that matters most; two narrower ones follow it.

**Whether the framing applies a header transform is undetermined (Unverified).** This is the important one. Everything this chapter establishes stops at "raw cleartext bytes handed to the receive pipe." The pipe's reassembly entry — the routine that finds message boundaries in the byte stream and extracts the opcode — is out of this chapter's reach. Two things follow. First, *plaintext-at-the-socket is settled* (Certain): the `recv` reads into cleartext with nothing between the socket and the buffer. But that does **not** establish that the realm stream carries no obfuscation at all: whether the reassembly routine applies a legacy per-packet header transform (a legacy length-prefix-and-header scheme, or a lightweight per-packet cipher) before yielding an opcode is **undetermined** (Unverified). "No TLS on the socket" and "no framing transform anywhere" are different claims; only the first is established. The chapter deliberately describes the seam's behavior independently of that gap, because the gap sits one hop above it.

**The exact kernel identity of one shim slot is an implementation detail beyond this discussion.** The `send`/`recv`/`ioctlsocket`/`WSAGetLastError` ordinals used on the realm path are settled by call-site behavior (Certain). But the family contains at least one slot whose low byte does *not* cleanly map to a ws2_32 export; it resolves to a generic read/write primitive that also works on kernel handles. Its precise identity (which Windows file-I/O export it patches to) is left to the reader. It does not affect the realm recv/send identities, which are unambiguous; it is a caveat on the general "low byte is an ordinal" rule, not on this chapter's two load-bearing calls.

**The last hop of the outbound drain is known in outline (Likely).** The write primitive (`send`, ordinal 19, on the connection socket) is settled (Certain). The exact chain from an enqueued outbound command through to that call is known in outline but not step by step. The endpoint is certain; the one intermediate hop is inference, and is marked as such (Likely).

## Design takeaway

**Indirection as concealment, layered over an ordinary mechanism.** Strip the disguise and this is the most conventional networking code imaginable: a TCP socket, a `recv` loop with a yield budget, a `send` on the way out. The client's effort went not into a clever transport but into making a *boring* transport hard to see; every external call is routed through a tagged-ordinal slot rather than a named import, so that even the simple fact "the client calls `recv` here" is obscured behind a dispatch table of ordinals. The design separates two things it deliberately conflates: *what the code actually does* (something simple) and *how legible it is* (a deliberate opacity layer that has nothing to do with the mechanism underneath). Here the mechanism is plaintext bytes over plain Winsock; the opacity is the only sophisticated thing about it.



# Serialization: The Auto-Generated Half-Megabyte


*Between the wire and the rest of the client sits a mechanical translation layer — a half-megabyte of code-generated readers and writers that turn raw bytes into typed message structs and back, one tiny function per message type.*

## Why it exists

The dispatcher chapter left a deliberate gap. It described how a decoded message reaches the one handler that claimed it — but it took the word *decoded* for granted. Something had to turn the bytes the socket delivered into the typed structure the handler reads fields out of, and something has to run the same translation in reverse when the client sends. That something is the serialization layer, and it is one of the largest single things in the client by sheer code volume.

The problem is one of scale. The client speaks a protocol with thousands of distinct message types; the opcode census runs to 2,685 of them, spanning clusters from housing to combat to auctions. Each message type has its own shape: a spell cooldown is an id, a duration, a category, and a flag; a crafting order is a far larger nested record; a movement update packs its fields tightly to save bytes. Every one of those shapes needs code that knows, field by field, how to lay it out on the wire and how to pull it back off. Writing that by hand for thousands of message types, and keeping the read side and write side in step as the protocol changes release to release, is exactly the kind of work no team does by hand twice.

So the studio does not write it by hand. The message definitions live in an interface-description language (an IDL), and a code generator emits the C++ for every message type from those definitions. The generated types carry a family name with a per-direction prefix — a server-to-client tag (the movement-force message struct, the housing message struct, the crafting-order message struct) and internal names for the client-to-server direction (Certain). There are 179 distinct server-to-client type tags alone, and the full census names over 300 unique packet structs. The "half a megabyte" in the title is not hyperbole about a single function; it is the aggregate weight of thousands of tiny, near-identical serialize and deserialize routines, each generated for one message type. The layer is enormous precisely because it is boring: the same handful of patterns, stamped out one per field, once per message.

This chapter is about those patterns — the small set of primitives the generated code is built from, and the shape every generated routine takes. It is a separate machine from the dispatcher that routes a decoded message (covered in the packet-dispatcher chapter) and from the reactive caches that store the result (the reactive data-cache framework). Its single job is the translation itself: bytes on one side, a typed struct on the other.

## The mechanism

### The Stream object: a buffer with a cursor

Underneath every generated routine is one humble object. Both directions, reading and writing, run against a **Stream** (the client's own stream-buffer class), and its layout is compact. A Stream carries a pointer to its byte buffer, a capacity, a cursor into that buffer, and a vtable whose relevant slot is a *grow/refill callback*. Everything the serialization layer does is some arrangement of "look at the cursor, touch the buffer there, move the cursor."

The write side is the cleaner of the two, so start there. The innermost encode primitive is `Stream_WriteU32` — append a 32-bit value and advance. Its entire body is a bounds-checked append:

```
write_u32(stream, value):
    if stream.cursor + 4 > stream.capacity:        # would overflow the buffer
        stream.vtable.grow(stream, cursor, 4, ...)  # callback grows/reallocs it
    *(u32*)(stream.buffer + stream.cursor) = value  # store the value at the cursor
    stream.cursor += 4                              # advance past it
```

That is the whole thing. There is no cipher, no framing magic, no per-field bookkeeping. A value goes in at the cursor, the cursor moves forward, and the only branch is the overflow check that calls the vtable's grow hook when the buffer is too small. The grow hook is where the client's tiered buffer strategy lives (the stream-buffer classes come in small, large, and super sizes), but the primitive itself does not care how the buffer grew; it just re-reads the capacity and writes. There is one of these primitives per wire width — a byte writer, a two-byte writer, this four-byte writer, and so on — and they are identical but for the size constant.

The read side mirrors it, with one honest wrinkle. The innermost decode primitive, `Stream_Read1Byte`, has the same three-part shape (bounds-check, maybe-call-a-callback, access-at-cursor-then-advance) but it is not a byte-for-byte dual of the writer. The reader keeps its *own* cursor field, distinct from the writer's, and its refill callback sits in a different vtable slot. Conceptually:

```
read_byte(stream, out):
    if stream.position + 1 > stream.size:           # past the filled region
        stream.position = stream.size + 1            # clamp (read fails gracefully)
        return
    if stream.position + 1 > stream.capacity:        # buffer needs more data
        if not stream.vtable.refill(stream, ...):    # callback tops it up
            stream.position = stream.size + 1
            return
    *out = *(u8*)(stream.buffer + stream.position)   # read the byte at the cursor
    stream.position += 1                             # advance
```

The reader is a touch more defensive than the writer. It has two guards, one for running off the end of the data it was handed and one for needing the callback to supply more, but the skeleton is the same: check, maybe-callback, access, advance. "The writer mirrors the reader" is true at the level of *pattern* (Certain); the claim is about structure rather than fields, since the two primitives are not literally symmetric in their layout. They are two sides of one design, not one function run backwards.

### One routine per message type

Above the primitives sit the generated routines, and this is where the half-megabyte accumulates. Each message type gets a serializer that is nothing more than a fixed sequence of primitive calls, one per field, in wire order. The pattern is visible in the smallest cases. A one-field realm-protocol message serializes like this, start to finish:

```
serialize_message(stream, msg):
    write_u32(stream, OPCODE)            # the opcode, written first
    write_u32(stream, msg.field0)        # the single payload field
```

That is a complete, real serializer. A message with more fields is the same idea with more lines: read each field off the message struct, hand it to the primitive of the right width, in the order the wire expects. There is no loop over a schema at runtime, no reflection, no table of field descriptors consulted on each call. The *generator* did the schema walk once, at build time, and emitted straight-line code. That is why the layer is big and fast at the same time: every message type pays the cost in code size (one bespoke routine) rather than in runtime (a generic interpreter walking a descriptor table). Multiply one small routine by thousands of message types and the half-megabyte is simply the sum.

The deserializers are the same shape in reverse: a straight-line sequence of `Stream_Read*` calls, each pulling one field off the wire and storing it into the message struct, in the same wire order. When the dispatcher chapter spoke of a handler receiving a message "already deserialized into `ClientSpellCooldownStruct`," this is the code that did it: a generated reader for that struct, called before the handler, filling the struct field by field from the stream.

### The serialization bridge: finding the routine for a type

A message object does not carry its serializer inline; it reaches it through a vtable, and this is the part most likely to be misread. Each generated message *class* has a vtable, and one of its slots is the serialize routine. On the client-to-server send path, the send entry does not know or care which concrete message it is holding — it calls through a fixed vtable slot and lets the generated routine for that class do the work:

```
send_command(connection, command):
    stream_reserve(buf, HEADER_SIZE)         # reserve a length-prefix header
    command.vtable.serialize(command, buf)   # the generated routine for THIS class runs
    ...                                       # (length backfill + enqueue — below)
```

The important subtlety here is that **a fixed vtable slot does not mean the same thing for every class.** The message classes come in more than one vtable shape. On a short packet-struct vtable, the slot that sits where the serializer would be (slot[2]) is in fact the class *destructor* (Certain): a routine that frees the message's embedded allocations and, on the deleting variant, releases the object itself. The destructor for a spawn-tracking message is one example: it charges the heap tracker to free one embedded buffer, nulls the pointer, and conditionally frees the object, writing nothing to any stream. A serializer is a run of `Stream_Write*` calls; a destructor is a run of frees. The identity of a routine is defined by what its body does, not by the position of a slot — and the serializer claims in this chapter are about routines that do stream writes (Certain).

### Framing: the length-prefix backfill

One field of every outbound message is not known until the message is fully written: its own length. The client handles this with the standard trick — reserve space for the length up front, write the body, then go back and fill in the number once you know it. The send entry does exactly this. Before invoking the message's serializer it reserves a fixed-size header; after the serializer returns and the encoded length is known, it backfills the length into that header (the payload length is the total minus the header it reserved) and hands the finished buffer to the connection's per-slot send object to be enqueued and, eventually, flushed to the socket.

```
reserve HEADER_SIZE bytes               # placeholder for the length
run the message serializer              # body is written; final length now known
header.length = total_length - HEADER_SIZE   # backfill the placeholder
enqueue(buffer)                         # hand off to the connection's send queue
```

This reserve-then-backfill is the one piece of real *framing* in the outbound path; everything else the serializer does is plain field-by-field appends. The backfill is a property of the send path that *wraps* the generated routine, not of the generated routine itself: it belongs to the send entry rather than to the per-message serializers (Certain).

## Worked example: a one-field command goes to the wire

Trace the smallest complete case, a realm-protocol command — the serialized-message example — carrying a single 32-bit field. It is deliberately tiny — the point is that the mechanism is identical whether the message has one field or fifty.

1. **The send entry reserves a header.** The native send entry is handed the command object and a stream buffer. It first reserves the fixed-size length-prefix header, leaving a placeholder it will fill in later.

2. **It calls through the vtable to the generated serializer.** The entry invokes the command's serialize slot. For this class that routine is a two-line body: it writes the opcode with `Stream_WriteU32`, then writes the one payload field — read off the command struct — with a second `Stream_WriteU32`.

3. **Each `Stream_WriteU32` is a bounds-checked append.** For each of those two writes the primitive checks whether the cursor plus four would exceed capacity; if so it calls the vtable grow hook; then it stores the value at `buffer + cursor` and advances the cursor by four. Two calls, eight bytes appended.

4. **The entry backfills the length.** With the body written and the final length known, the send entry writes the payload length (total minus the reserved header) back into the placeholder it left in step 1. The message is now a self-describing, length-prefixed frame.

5. **The buffer is enqueued.** The finished buffer is handed to the connection's per-slot send object and queued; the actual socket flush happens downstream on the transport layer. The serialization layer's story ends at the enqueue — it produced the bytes; getting them onto the wire is the connection's job.

The same sentence, in reverse on the inbound side, is the mirror image: bytes arrive, a generated `Stream_Read*` sequence pulls each field off into the typed struct, and the dispatcher hands that struct to the handler that claimed the opcode. Encode and decode are the same straight-line walk over the same Stream primitives, pointed in opposite directions.

## How it connects

**Upstream of the decode side** is the receive path and the dispatcher. The socket layer and framing layer deliver a decoded, opcode-tagged message region; the dispatcher's chain walk (the packet-dispatcher chapter) picks the owning subsystem. The generated deserializer runs to turn that region into a typed struct either just before or inside the claimed handler — the serialization layer is the translation step the dispatcher chapter assumed was already done.

**Downstream of the decode side** is wherever the typed struct goes. Often it is one of the reactive data-cache instances: the message-to-cache bridges keyed on GUID or id, which fire registered callbacks when an entry updates so that subscribed UI widgets wake only when their data changes. Sometimes it is a plain subsystem cache, like the spell-cooldown list the dispatcher chapter traced. The serialization layer does not know or care which; it produces the struct and is done.

**On the encode side**, the layer is fed by whatever native code builds an outbound command — a movement update, a spell cast request, a query — and it feeds the connection's send queue. The command objects and the registration of their serializers mirror the inbound component registration exactly: the same startup routine that builds the server-to-client handler registry builds the client-to-server one, and the client-to-server message classes carry the serialize routines the send entry calls.

## What's open

The transport chain is settled; two genuine boundaries and one census caveat follow.

**The transport-level chain is settled end to end (Certain).** The encode primitive `Stream_WriteU32` and the socket-drain send are ordinary, un-obfuscated code with no cipher and no framing magic; the append primitive and the WSASend drain are both settled. The outbound path from a field write through to the socket drain holds end to end.

**The Lua-to-native origin of an outbound command is not fully traced (Unverified).** Outbound messages go through the native send entry and the native movement dispatcher rather than being emitted raw from script, which supports the point that outbound traffic originates in native code (Certain). But the exact per-action hop — a Lua cast-spell-by-id call reaching the specific native builder that constructs the command object — is not established end to end (Unverified). It is a tractable gap, not a mechanism wall; it is simply not yet filled in.

**The bulk object-update stream is a separate machine and is not described here.** The single largest inbound message, the object-update message, carries the client's bulk object-field stream, and — as the dispatcher chapter also warned — it does *not* flow through this serialization layer. Its reader is a distinct mechanism and its decoding is out of this chapter's scope (Unverified). Nothing in this chapter should be read as describing how that path works; the generated `Stream_Read*`/`Stream_Write*` pattern documented here is not known to apply to it.

A smaller honesty, too, on the census itself: the full census names over 300 unique packet structs and resolves class names for roughly 1,088 of the 2,685 opcodes via a destructor-chain technique, but that technique has a known failure mode. It extracts the *first embedded field type* a destructor cleans up, not always the containing class name, which is why a handful of names come out as the global-object-id type or a primitive type rather than the real message name. The shape of the layer is settled (Certain); the exact class name for some fraction of the opcodes is a known-imperfect extraction (Likely), not ground truth.

## Design takeaway

**Generate the code, don't interpret the schema.** Faced with thousands of message types that each need a read routine and a write routine kept perfectly in sync, the client does not ship a generic serializer that walks a field-descriptor table at runtime. It ships a code generator that emits one small, straight-line routine per message type at build time. The cost is paid in binary size (a half-megabyte of near-identical functions) and bought back in two things that matter more here than code size: runtime routines with no interpretation overhead, and a read side and write side that stay in sync because they are generated from the same definition. It is the classic space-for-simplicity trade, made at the exact seam where a large, frequently-revised protocol meets code that must never disagree with itself about what a message looks like.



# The Packet Dispatcher


*A single inbound byte stream carries hundreds of different message types; the dispatcher is the piece that decides, for each decoded message, which subsystem's code gets to handle it.*

## Why it exists

By the time we reach the dispatcher, the hard networking work is already done. The socket layer has read raw bytes off the realm connection (that is the subject of the receive-path chapter), and the framing layer has sliced the stream into individual messages and tagged each one with an opcode — a small integer that names the message type. What arrives at the dispatcher's doorstep is one decoded server message (an SMSG, in the server-to-client direction) with its opcode in hand.

The problem is routing. The client registers code for hundreds of distinct message types: a spell cooldown update, a melee swing result, a chat line, an auction listing, a housing decoration, a quest-giver's gossip text. These live in dozens of unrelated subsystems. Each decoded message needs to reach exactly the one piece of code that knows how to interpret its payload and change the game accordingly. Something has to stand between "here is a message of type *N*" and "the spell subsystem's cooldown handler runs." That something is the dispatcher.

A reader who has built a protocol server will expect a familiar answer here: an array indexed by opcode, `handlers[opcode]()`, O(1) and done. That is the obvious design, and it is *not* what this client does. The real mechanism is a linear chain walk (Certain), and because it defies the obvious expectation it is worth walking carefully.

## The mechanism

The whole inbound path, from socket bytes to the one handler that claims the message, is a single top-down flow — solid where the step is settled, dashed where it is undetermined.

```mermaid
flowchart TD
    A[Bytes arrive on realm socket<br/>raw recv, plaintext] --> B[Framing / reassembly<br/>extract opcode]
    B --> C[Dispatcher gets the S2C handler vector]
    C --> D[Walk vector front to back<br/>next component record]
    D --> E{classifier opcode<br/>is this one mine?}
    E -- "false" --> F{more records?}
    F -- "yes" --> D
    F -- "no" --> G[No component claimed it<br/>fell off the end]
    E -- "true: consumed, stop" --> H[Call this record's handler]
    H --> I[Handler decodes typed payload<br/>and applies: cache write / net-event enqueue]
    I --> J["Example: the spell-cooldown message to the spell<br/>subsystem switch to cooldown handler<br/>spell-history node + UI event"]
    K["the object-update message / bulk object-field stream<br/>separate reader, NOT this path"] -.-> L((out of scope))

    classDef undet stroke-dasharray: 5 5;
    class B,K undet;
```

The opcode-extraction box is dashed because the reassembly body one hop upstream is out of this chapter's reach (see *What's open*); every step from the handler-vector getter down through the first-true-wins walk is settled (Certain). The object-update box sits off to the side, dashed, because the client's bulk object-update stream does **not** travel this dispatch path — its reader is a separate machine, and the apply chain it feeds belongs to the update-packet chapter, not here.

### Two tables, one per direction

At process startup the client builds two handler registries — a server-to-client handler table (the inbound side) and a client-to-server handler table (the outbound side) (Certain). A startup routine walks a list of roughly fifty per-subsystem *component records* and pushes each one into the appropriate registry: inbound components into the S2C vector, outbound components into the C2S vector. This chapter follows the inbound side, the S2C handler vector, because that is the path a *received* packet travels. The C2S side is its mirror image and exists so the client can route its own outgoing messages through the same component structure.

Each entry in the vector is a component record: a small fixed-size structure owned by one subsystem (the spell subsystem, the combat subsystem, the housing system, and so on). Two fields of that record matter to the dispatcher. One is a **classifier**, a tiny function that answers a single yes/no question: *is this opcode one of mine?* The other is the **handler**, the function to call when the answer is yes. The classifiers are deliberately cheap. Each is a few instructions that subtract the component's opcode base and do a range check:

```
classifier(opcode):
    local = opcode - MY_OPCODE_BASE      # e.g. the spell cluster's base
    return local <= MY_RANGE_WIDTH       # the spell subsystem owns a fixed range
```

The opcode space is partitioned so these ranges never overlap: the Combat cluster owns one base, the Spell cluster another, and so on across the registered components. No two classifiers can both say yes to the same opcode. That disjointness is what makes the next part correct rather than merely lucky.

### The chain walk

When a decoded message needs routing, the dispatcher fetches the S2C handler vector through its getter and walks it from front to back. For each component record it calls that component's classifier with the opcode. The first classifier that returns true wins: the dispatcher calls that component's handler and stops. If a classifier returns false, the dispatcher advances to the next record and tries again.

```
dispatch(opcode, message):
    vec = get_s2c_handler_vector()
    for record in vec:                   # front to back, linear
        if record.classifier(opcode):    # "is this one mine?"
            record.handler(opcode, message)
            return                        # consumed — stop here
    # fell off the end: no component claimed this opcode
```

This is the key point. The loop does not index a table at `handlers[opcode]`; it *walks* the vector, record by record, invoking classifiers until one consents. The contract is **"return true means consumed — stop."** Exactly one handler fires per message, because the walk breaks on the first match and the ranges are disjoint (Certain). There is no indexed dispatch table anywhere in this path; the behavior is the chain walk shown above. The classifier-and-handler fields, the one-fires-and-stops rule, and the getter that produces the vector are all settled (Certain).

### Why a chain walk, and not a table

It is fair to ask why a client that could afford an indexed table chose a linear scan. What the dispatcher *does* is settled (Certain); the designers' reasoning is not, so what follows is a reading of the trade-off rather than a documented rationale (Likely).

An indexed table is fastest, but it couples the whole opcode space to one central structure: every subsystem must agree on the global opcode numbering, and the table must be sized and populated for the entire range. A chain of self-describing components inverts that. Each subsystem ships a record that carries its *own* opcode range inside its *own* classifier, and registration is just "push my record onto the vector." Adding or removing a subsystem touches nothing central — no shared table to resize, no indices to renumber. The cost is a linear scan of a few dozen classifiers per message, each only a subtract-and-compare. For a client that receives on the order of thousands of packets per second, not millions, that is a cheap price for keeping subsystems decoupled. The design reads as a deliberate lean toward modularity over raw dispatch speed — which, for a code base assembled from many independently-owned subsystems, is a defensible call.

### Below the dispatcher: a second routing hop

Claiming a packet is not the same as handling it. When a component's classifier says "mine," the component still holds a *range* of opcodes, not one. So the handler the dispatcher invokes is frequently a second, smaller dispatcher internal to that subsystem: a switch-style table keyed on the opcode's low bits that selects the specific per-opcode handler. The Combat and Spell clusters both work this way: the chain walk gets the message into the right subsystem, and the subsystem's own switch gets it to the right function. This two-level shape — a coarse chain walk across subsystems, then a fine switch within one — is the complete routing picture.

### Handlers don't run entirely inline

One more property matters before we trace a packet. The handler the dispatcher reaches does not always do all of its work on the spot. In several paths the handler enqueues a net-event node onto a net-event queue that is drained elsewhere (Certain). The dispatch decision (which subsystem, which handler) is made synchronously on the receive path; some of the resulting state change is finished later, when that queue is drained. For the worked example below we follow a handler whose state write is direct and observable, so the queue nuance does not obscure the "packet arrived, world changed" moment. But it is part of the honest shape of the system.

## Worked example: a cooldown packet becomes a live cooldown

Take one real message: the spell-cooldown message, whose payload the client deserializes into a structure it calls `ClientSpellCooldownStruct`. We follow it from the dispatcher's decision to the moment a cooldown is live in the client and the UI is told. Every hop here is settled (Certain), not inference.

**1. The chain walk picks the spell subsystem.** The spell-cooldown message's opcode falls in the spell cluster's range. As the dispatcher walks the S2C vector, the spell component's classifier is the one that returns true, so its handler is invoked and the walk stops.

**2. The subsystem's own switch selects the cooldown handler.** The spell subsystem's internal switch routes the spell-cooldown message to its cooldown-set handler. This handler is small and clean, on the order of twenty instructions, which is exactly why it makes a good teaching trace: there is no obfuscation to see through.

**3. The handler reads the typed payload.** By now the wire bytes have been deserialized into the `ClientSpellCooldownStruct`, and the handler reads its fields directly: a spell/cooldown id, a duration in milliseconds, a category/recovery value, and a small flag that selects which of two parallel cooldown sub-lists to use. (The field *layout* — which read pulls which value — is settled (Certain); the human-readable *meaning* of each field is a reasonable inference from how the handler uses it (Likely).)

**4. The handler finds its store and gets a node.** The destination is a named, startup-created cache: an intrusive linked list of spell-history records — the client's spell-cooldown history list (Certain). The handler calls a node acquire-or-recycle helper that either reuses a free node or allocates a fresh fixed-size spell-history record and splices it into the list. The list head is a subsystem-lifetime global written only by the spell subsystem's init and shutdown routines — precisely the signature of a cache head (Certain).

```
on_spell_cooldown(packet):               # the spell subsystem's cooldown-message handler
    id       = packet.spell_id            # must be non-zero (guarded)
    duration = packet.duration_ms         # must be non-zero (guarded)
    category = packet.category
    list     = spell_cooldown_list_head + (packet.flag ? CHARGE_SUBLIST_OFFSET : 0)   # pick sub-list
    node     = acquire_or_recycle(list)   # a spell-history node
    node.id       = id
    node.start    = now()                 # client clock, for remaining-time math
    node.duration = duration
    node.category = category
    fire_ui_cooldown_event()              # hand off to the UI
```

**5. The write is the world changing.** The handler writes the packet's fields into the node with a run of direct stores: the id, the duration, the category, and a start timestamp taken from the client clock. That record, `{ id, start = now, duration, category }`, *is* the cooldown. From this point the UI can compute remaining time as `(start + duration) − now`. An incoming server notification has become a live entry in a client cache.

**6. The UI is notified.** With the node written, the handler fires a cooldown-update event through the client's Lua UI scripting bridge — specifically a spellbook cooldown-update event (Certain). Action-bar cooldown swipes and any addon listening for that event wake up on the next UI frame. The Lua side proper belongs to the UI chapter; the dispatcher's story ends at the event fire.

The whole sentence, start to finish: *the decoded spell-cooldown message → the chain walk picks the spell subsystem → the spell subsystem's switch picks the cooldown handler → a spell-history node is written with `{id, start, duration, category}` → a UI cooldown event fires.* That is "a packet arrived and the world changed," settled end to end (Certain), with no reliance on any unresolved part of the system.

This is not the only such path. A melee-swing result, the melee-swing combat-log message, runs through the combat cluster's switch into a predicted-health write on a unit, and that write reproduces exactly across several damage values (Certain). The cooldown packet is used as the primary example here because its destination is a plainly named, self-contained cache rather than a unit field that borders the heavier object-model machinery; it reads cleaner end to end.

## How it connects

**Upstream**, the dispatcher is fed by the receive and framing layers. The socket read loop pulls raw, plaintext bytes off the realm connection into a buffer; the framing/reassembly layer turns that stream into individual opcode-tagged messages. Only once a message is framed and its opcode extracted does the dispatcher's chain walk begin. Those layers are the subject of the receive-path chapter; this chapter assumes a decoded message as its input.

**Downstream**, handlers are where the inbound path finally touches game state. Some, like the cooldown handler, write a plain subsystem cache. Others feed the client's reactive data-cache framework: a generic reactive cache keyed on GUID or id that fires registered callbacks when an entry updates, so that UI widgets subscribed to a specific entry wake up only when their data actually changes. Still others reach into the object model to mutate a unit. The dispatcher itself is agnostic to all of this: its single job is to get each message to the one handler that claimed it. What that handler then does — cache write, object-model mutation, UI event — is the subsystem's business, and is covered where each subsystem is.

## What's open

The dispatcher's own behavior is settled, but two things around it are open and one is out of scope.

**Whether the framing applies a header transform is undetermined (Unverified).** Between the raw socket read and the dispatcher sits a reassembly/opcode-extraction routine that is out of this chapter's reach. That the bytes arrive at the socket in plaintext is settled (Certain); whether that routine applies a legacy per-packet header transform before handing up an opcode is undetermined (Unverified). The dispatcher's behavior holds independently of that gap, but the gap is real and sits one hop upstream.

**The heavy object-update path is a separate mechanism and is out of scope here.** The largest inbound message, the object-update message, carries the client's bulk object-field stream, and it does *not* flow through the deserialization layer the other packets use — its reader is a distinct, heavier machine described in the update-packet chapter, not here (Unverified for this path). Nothing in this chapter should be read as describing how that path works. The full per-opcode handler catalog is likewise only partly mapped: the dispatch *shape* is settled (Certain) and a representative slice of handlers is classified, but the complete per-subsystem handler census is an implementation detail beyond this discussion.

## Design takeaway

**Self-describing components beat a central index.** Instead of one authority that knows every opcode, each subsystem ships a record that carries its own opcode range (in its classifier) and its own entry point (its handler), and registration is a single push onto a shared vector. Routing becomes a cheap linear ask-each-in-turn — "is this yours?" — that stops at the first yes. It trades a little dispatch speed for a lot of decoupling, and it is a clean example of a system choosing modularity at the exact seam where many independent teams' code has to meet one inbound stream.



# The Connection Object as a State Machine


*A live connection to the server is not a passive pipe the client reads from whenever bytes show up; it is a small state machine, and almost every decision about whether to read, whether to deliver, and whether a packet may touch the world is a check against a current state.*

## Why it exists

A naive client treats a socket as a faucet: open it, and read whatever comes out. That model breaks the moment a real session has phases. The connection to the client's realm server is not a single steady condition; it is a sequence. First the socket is still being established and accepted. Then bytes are flowing but the player is not yet in the world; the client is still loading, still negotiating what it is connected *for*. Only later is the player standing in the world, and only then does a stream of gameplay messages make sense to act on.

Those phases are not cosmetic. A melee-swing result that arrives before the player has a world to stand in has nowhere to land. A recv call issued against a socket that is mid-teardown is a crash waiting to happen. The client needs, at every instant, a cheap and authoritative answer to two different questions: *is this socket in a condition where reading is safe?* and *is the player in a condition where gameplay packets mean anything?* The answer to each is a state value, and the client's design leans on that heavily: it would rather compare an integer against a known constant than infer its situation from the shape of the data arriving.

This chapter is about treating the connection as that state machine. Two state fields do the work, and it matters that they are two, not one, because they live on different objects and answer different questions. One rides on the connection object itself and governs the socket: may I read right now? The other rides on the client's lifecycle dispatcher and governs gameplay: am I in the world yet? The two are independent, and conflating them is the single easiest mistake to make here.

## The mechanism

The two state machines this chapter walks are shown below: the connection's own socket state (left) gating whether bytes may be read, and the client's separate lifecycle state (right) gating whether gameplay packets mean anything — two independent gates the prose then takes in turn.

```mermaid
stateDiagram-v2
    direction LR

    state "Connection socket state (per connection object)" as SocketSM {
        [*] --> Accepting: socket being established
        Accepting --> Connected: accept loop completes
        Connected --> Connected: recv loop runs (reads only here)
        Connected --> Closing: recv error (genuine failure)
        Closing --> Dropped: drain + release socket slot
        Dropped --> [*]
    }

    state "Client lifecycle state (on the lifecycle dispatcher)" as LifecycleSM {
        [*] --> Connecting
        note right of Connecting
            Intermediate states and their order
            are Likely (reconstructed from the
            transition shape); see What's open.
            Only IN_WORLD is Certain as the
            dominant terminal gate.
        end note
        Connecting --> Authenticating: login flow
        Authenticating --> RealmCharSelect: login flow
        RealmCharSelect --> Entering: login flow
        Entering --> InWorld: fully loaded, playing
        InWorld --> [*]: session ends
    }
```

### The connection's own state: may I read?

The receive path for realm traffic lives in a single method on the connection object — the client's connection class, its wrapper around one socket. When the socket signals that data is available, this method runs. The very first thing it does, before touching the socket, is branch on the connection's own state field:

```
on_data_available(conn):
    acquire conn.recv_lock
    switch conn.socket_state:
        case ACCEPTING:          # still establishing
            run_accept_loop(conn)
        case CONNECTED:          # the live state — read is allowed
            recv_loop(conn)
        # any other state: fall through, do nothing with the socket
```

The read loop runs *only* in the connected state. This is not a courtesy check; it is the gate that makes the rest of the method safe. In the accepting state the method hands off to the accept machinery instead; in a closing or already-dead state it does not read at all. The state field is the authority on whether this object currently owns a readable socket, and the method defers to it every time it is entered.

Inside the connected branch, the loop itself is deliberately plain. It issues a raw socket read into a fixed stack buffer (on the order of four kilobytes) and the bytes come back in the clear. There is no transport decryption on this path: the realm game stream is read with an ordinary receive and handed onward as plaintext (Certain). The realm data socket does not carry the TLS machinery that the client's login-service connections use. (Where, if anywhere, a legacy per-packet framing transform is applied to those bytes is a separate question, handled in the receive-path and dispatcher chapters, and deliberately not claimed here.)

Each read returns a chunk, and the loop wraps that chunk in a small descriptor (a pointer, a length, and a couple of bookkeeping fields) and hands it to the next stage. The loop keeps reading until the socket has no more to give or until a short time budget expires, so that one connection draining a flood of data cannot monopolize the thread. If the read returns an error, the loop consults the socket error code; a would-block result simply ends this pass, while a genuine failure walks the connection into its teardown states: the method sets the state to a closing value, releases the socket slot, and runs the drain-and-cleanup path. So the state field is not only read at the top of the method; it is *written* by the same machinery as the connection's condition changes, which is exactly what makes it a state machine rather than a flag someone sets once.

### Two ways to deliver a chunk: the sync/async fork

Having a chunk is not the same as delivering it. The loop makes one more decision, on a per-connection selector, about *how* the chunk leaves the receive method:

```
deliver(conn, chunk):
    if conn.delivery_mode == SYNCHRONOUS:
        pipe = conn.sync_pipe              # the synchronous-delivery pipe slot
        refcount_guard(pipe)
        pipe.vtable.on_chunk(pipe, chunk)  # reassemble + extract opcode, here, now
    else:
        node = alloc_packet_node(chunk.len)
        copy_bytes_into(node, chunk)
        link_onto_drain_list(conn, node)   # a background thread finishes it
```

In synchronous mode the chunk goes straight into a reassembly sink — the *pipe* object hanging off the connection — on the receive thread, right now. That sink is where the raw byte stream is reassembled into whole messages and each message's opcode is recovered, after which the dispatcher routes it to a handler. In asynchronous mode the loop instead copies the bytes into a freshly allocated packet node and links that node onto a per-connection list, leaving a background drain thread to finish the work later. The decision between the two is a single field on the connection, read once per chunk. It is another small piece of connection state — not a lifecycle phase, but a mode — and it determines whether a received message is processed inline or deferred.

### The receive owner, and the defer-while-busy slot

The sync pipe does not do the delivery itself; it forwards to an *owner* — the object that actually wants the reassembled messages. This indirection is what lets the thing interested in a connection's traffic be swapped without disturbing the connection or its socket. The pipe holds a single owner pointer, and on each chunk it does the obvious thing:

```
on_chunk(pipe, chunk):
    conn = pipe.connection
    mark_dispatch_in_progress(conn)        # record thread id, bump a depth count
    owner = conn.receive_owner             # the live receive-owner slot
    if owner != null:
        owner.vtable.deliver(owner, conn, timestamp, chunk)
    end_dispatch(conn)
    if conn.pending_owner != null:         # installed while we were busy
        conn.receive_owner = conn.pending_owner
        conn.pending_owner = null
```

The interesting part is the tail. Installing a receive owner is not a simple pointer store, because a chunk may be in mid-delivery on the receive thread at the exact moment some other thread wants to change who receives. Overwriting the owner pointer underneath an in-progress delivery would be a race. The client solves this with a second slot — a *pending* owner — and a rule about when each is used:

```
set_receive_owner(conn, new_owner, defer_if_busy):
    acquire conn.owner_lock
    if a dispatch is in progress on another thread and defer_if_busy:
        conn.pending_owner = new_owner     # don't disturb the live delivery
    else:
        conn.receive_owner = new_owner     # safe to install directly
        conn.pending_owner = null
    release conn.owner_lock
```

So there are two slots: the live owner the chunk path reads, and a pending owner that acts as a one-deep hand-off buffer. If the setter runs while a delivery is active on another thread, it parks the new owner in the pending slot rather than yanking the live one; the chunk path, on its way out, notices the pending slot is occupied and promotes it. If nothing is in flight, the setter installs directly. The live owner is only ever changed at a safe point, either under the lock with no delivery running or by the delivery itself as it finishes. This is a clean, small piece of concurrency design: a single-slot deferral that turns "change the owner" from a race into an ordered hand-off, without a heavyweight queue.

One honest limit here. The public setter that performs this install-or-defer is understood, and the one directly-reachable caller of it installs a *null* owner: the teardown case, clearing the owner as the connection goes away. The code that installs a *live, non-null* owner for a running realm connection is reached indirectly, through a table of packed function references. The install-or-defer mechanism itself is settled (Certain); *who* calls it to wire up a playing connection's owner is an open boundary (Unverified), and the "what's open" section names it as such.

### The other state field: am I in the world?

The connection's socket state answers "may I read this socket." It says nothing about whether the player is actually in the world, and most of the client's gameplay code does not care about the socket at all; it cares about the world. That question is answered by a *different* state value, on a different object: the client's lifecycle dispatcher, which holds a single integer tracking how far along the session is. Its values run through a login-shaped progression (early connect, authenticating, realm and character selection, entering the world) and terminate at one dominant value that means **in-world: fully loaded, playing**.

The client checks that one value constantly. The in-world state is compared against its terminal "playing" value at dozens of sites spread across combat, UI, chat, and general gameplay code — on the order of eighty distinct comparisons, far outnumbering checks against any other lifecycle value (Certain). The pattern is almost always the same defensive shape:

```
if lifecycle.state != IN_WORLD:
    take the fallback path / skip      # not safe to assume a loaded world
# ...otherwise do the in-world work...
```

The lopsidedness is the point. Intermediate lifecycle states — connecting, authenticating, selecting a character — only matter to the login-flow code that drives them. Everything downstream of "am I playing yet?" just needs a single yes-or-no, and the in-world state gives it in one integer compare. A spell handler, a nameplate update, a chat line: each guards itself with the same question, and the answer comes from the lifecycle state field, not from the connection. This is the client making a recurring, performance-sensitive decision as cheap as it can possibly be (a load, a compare against a constant, a branch) and placing that decision everywhere a feature might run before the world is ready.

### How the two states relate

The two states are sequential in practice but independent in code. A connection must reach its connected socket state before any realm bytes are read; the lifecycle only advances toward in-world once the right messages have flowed over such a connection. So the connection's state is, loosely, upstream of the world state. But nothing ties them in a single structure: the connection object does not know the lifecycle state, and the lifecycle dispatcher does not know about any particular socket. A gameplay handler that has already been reached (because its message was read, reassembled, dispatched, and delivered) still independently asks the lifecycle "am I in the world?" before it acts. The connection's state got the bytes to the handler; the world state decides whether the handler should do anything with them. Two gates, two owners, two questions.

## Worked example: a realm connection comes alive and delivers

Follow one connection from readable socket to a handler that chooses to act.

**1. The socket signals data; the connection checks its own state.** The platform reports the realm socket readable and the connection's data-available method runs. It takes its receive lock and branches on the connection's state field. The connection is in its connected state, so control enters the recv loop. (Had the state been the accepting value, the accept machinery would have run instead; had it been a closing value, the method would have touched the socket not at all.)

**2. The loop reads plaintext bytes.** A raw receive pulls a chunk into the stack buffer, in the clear, no transport decryption on this path, and the loop wraps it in a descriptor.

**3. The delivery fork picks synchronous.** The connection's delivery-mode selector is the synchronous value, so the loop calls straight into the sync pipe's chunk sink rather than allocating a packet node for a background thread. Reassembly and opcode extraction happen inline, on this thread.

**4. The chunk sink forwards to the receive owner.** The sink marks a dispatch in progress and reads the live owner pointer; it is non-null, so the sink calls the owner's delivery entry with the connection, a timestamp, and the chunk. On the way out it checks the pending-owner slot; nothing was installed mid-delivery, so the live owner stands. The reassembled message, now with an opcode, reaches the dispatcher, which routes it to exactly one subsystem handler. (That routing is the subject of the packet-dispatcher chapter; here it is enough that delivery lands in a handler.)

**5. The handler consults the *other* state before acting.** The handler now has a decoded gameplay message, but it does not assume a world. It compares the client's lifecycle state against the in-world value. If the player is fully in-world, it proceeds to mutate game state; if not, it takes the fallback path and declines. The socket state got the message here; the world state decides whether it changes anything.

The whole sentence, start to finish: *the socket goes readable → the connection's state says connected, so the recv loop runs → a plaintext chunk is read → the sync fork delivers it inline → the sink forwards to the live receive owner → the message is dispatched to one handler → the handler checks the in-world state and only then touches the world.* Two independent state checks bracket the entire path: one at the socket end deciding whether to read, one at the gameplay end deciding whether to act.

## How it connects

**Upstream of the socket state** is the platform's readiness signal: the connection's data-available method is invoked because the socket layer says there is something to read. The connection's state field decides what to do about that signal. This is the boundary with the lower networking layers, covered in the receive-path chapter.

**Downstream of the socket state** is the reassembly-and-dispatch machinery. The sync pipe's chunk sink feeds reassembled, opcode-tagged messages to the dispatcher, and the dispatcher routes each to one handler — the subject of *The Packet Dispatcher*. The connection's state machine is what gets a readable socket's bytes into that pipeline in the first place; the dispatcher's chain walk is what happens after.

**The in-world state** is the client-wide gate that nearly every gameplay subsystem leans on, so it reappears throughout the book: any chapter describing a handler that mutates the world is implicitly describing code that first checks this one value. It is the connection between the networking layer's "a message arrived" and the subsystems' "and the player is actually here to receive it."

**The dual-connection architecture** sits alongside all of this. A live session runs more than one realm/instance connection at once, and different message types are assigned to different connections by design: some gameplay traffic rides an instance connection, some rides the realm connection. Each such connection is its own instance of exactly the state machine described here, with its own socket state, its own sync pipe, and its own receive owner. The state machine is per-connection; the in-world lifecycle state is one global the handlers on every connection consult.

## What's open

Who installs a live receive owner is the gap to name first (Unverified). The install-or-defer mechanism (the two slots, the defer-while-busy rule, the promote-on-exit) is settled (Certain). But the one directly-reachable caller of the public setter installs a null owner, the teardown case. The code that wires up a *non-null* owner for a running realm connection is reached through a table of packed function references rather than ordinary call instructions. The owner mechanism is established (Certain); the full owner *lifecycle* (specifically who installs the live owner and when) is not (Unverified), and nothing in this chapter should be read as claiming it.

**Whether the chunk sink's reassembly body applies a transform is undetermined (Unverified).** This chapter describes what the sync pipe's chunk sink *does at its boundaries* (it reads the owner, forwards the chunk, and promotes any pending owner on exit), all of which is settled (Certain). What happens *between* those boundaries, inside the reassembly step itself (how the byte stream is cut into whole messages, and whether any legacy per-packet transform is applied before an opcode is handed up), is the receive-path chapter's open question, not this one's. The state machine's behavior holds independently of that gap.

**The lifecycle state enum is named by reconstruction, not confirmed value by value (Likely).** That the in-world terminal value is the dominant gate, and that the intermediate values form a login-shaped progression, is well supported by the comparison sites and the transition handler (Certain). The specific human-readable name attached to each intermediate value (which number is "authenticating" versus "character select," and whether the enum has gaps) is a reasonable reconstruction from the transition shape (Likely), not a confirmed value. The chapter leans only on the settled part: there is one dominant terminal state the whole client treats as "am I in the world," and it is checked everywhere (Certain).

## Design takeaway

**Separate the transport's state from the application's state, and make each one a cheap integer the rest of the code can interrogate.** The connection object answers a mechanical question — may I touch this socket right now — and guards its own receive method with it. A different object, far from the socket, answers the application question — is the user actually in a position to care about this data — and the whole client guards its gameplay on that. Neither gate knows about the other, and that independence is a feature: the socket machinery can churn through connect and teardown without the gameplay code having to track it, and the gameplay code can ask one global "am I playing?" without caring which socket, in which state, delivered the message. The receive-owner slot pair is the same instinct applied to concurrency: rather than lock out all delivery to change a pointer, keep a one-deep pending slot and promote it at the next safe point. Small, cheap, local decisions — a state compare, a mode byte, a pending slot — composed into a connection that is safe to read, flexible about who receives, and honest about when the world is ready.



---

# Part IV — The Object & Data Model

*What a game entity is, how server state lands on it, and where static reference data lives.*



# Object and Entity Lifecycle — The World Model


*The world model is the client's standing picture of everything that exists in the world — the units, players, items and game objects it currently knows about — and the machinery that turns a server's 128-bit name for a thing into a live pointer to that thing, cheaply and without ever following a stale one.*

## Why it exists

Everything the server tells the client is phrased in GUIDs. A GUID — a 128-bit globally-unique identifier — is how the server names a specific entity: *this* player, *that* creature, the game object you just clicked. A combat packet says "the unit with GUID X took damage"; a cooldown update names the caster by GUID; the target of your current spell is a GUID. The server never sends a pointer, because it has no idea where anything lives in the client's memory, and it should not. The GUID is a stable, portable name; the pointer is a local, volatile fact.

So the client needs a registry: a thing that, given a GUID, hands back the live in-memory object for that entity — or tells you, honestly and fast, that no such object exists right now. This sounds like a plain hash map from GUID to pointer. It is not (Certain). The problem a plain map does not solve is the one that actually bites a long-running game client: **stale names**.

Entities come and go constantly. A creature dies, its object is freed, and its memory is handed to the next creature that spawns. But a GUID for the dead creature can still be sitting in a packet that is in flight, in a UI widget that has not refreshed, in an addon's saved variable from a minute ago. If the registry were a bare GUID-to-pointer map and it recycled storage, a lookup of that dead GUID could return a pointer into memory now owned by a *different* entity. That is the classic dangling-handle bug, and in a world where the server streams thousands of entity references per second it is not a corner case — it is the common case. The world model's central design job is to make a lookup of a dead GUID return "nothing" rather than a plausible-looking wrong answer.

## The mechanism: a two-stage slot-map

The client reaches for the pattern a systems programmer will recognize as a **slot map** (also called a handle table or an indirection table): external keys never point at storage directly; they point at a *slot*, and the slot carries a generation counter that lets a lookup prove the slot still holds what the key thinks it holds. The client builds this in two chained stages (Certain). The two strides involved — a 16-byte stride in one stage and a 32-byte stride in the other — are not two views of one array; they are two tables, chained.

### Stage one: the GUID hash table

The top six bits of a GUID's high half are a **type tag**: player, item, creature, game object, dynamic object, area trigger, corpse, conversation, and so on. The same convention the server uses. The first thing a lookup does is read those six bits and use them to pick *which* table to search, because the client keeps a separate hash table per GUID type inside the object-manager singleton, with a catch-all for the rarer types.

Keeping one table per type is a deliberate choice, not an accident of layout. GUID ranges never collide across types, so there is no reason to pay for one giant shared table; splitting by type keeps each table small and cache-dense, and it means a "walk every player" query touches only the player table instead of filtering the whole world. The type tag is a free index into the right table.

The chosen table is an open-addressing hash map over the full 128-bit GUID. Its entries use the larger of the two strides — each one stores the GUID's two halves for comparison plus a payload. The lookup hashes the GUID, probes the table (triangular probing, so a collision steps forward by a growing stride to spread clusters out), and compares the stored GUID halves against the one it is looking for. A match yields the entry's payload, which is **not the object pointer**. It is a *slot reference*, a compact index into the second table, with some generation bits packed alongside it.

```
stage1_lookup(guid):
    type  = guid.high >> 58              # top 6 bits = GUID type tag
    table = per_type_table[type]         # or the catch-all table
    i     = hash(guid) & (table.capacity - 1)
    step  = 0
    loop:
        entry = table.base + i * STAGE1_STRIDE
        if entry.guid_low == guid.low and entry.guid_high == guid.high:
            return entry.slot_ref        # a reference, NOT a pointer
        if entry.is_empty:
            return NOT_FOUND
        step += 1                        # triangular probe
        i = (i + step) & (table.capacity - 1)
```

Why resolve to a reference instead of storing the object pointer here directly? Because a pointer can move or die, and the hash table is the wrong place to notice. The reference plus a generation counter (which live in stage two) are what let the client detect a dangling GUID for the cost of a single compare.

### Stage two: the generational slot array

The slot reference from stage one indexes a second, flat array whose entries use the smaller stride. Each entry holds a packed validity word and the actual object pointer. This is where the generation check lives, and it is the load-bearing heart of the whole world model:

```
stage2_resolve(slot_ref, guid):
    if slot_ref.index == 0:              # index 0 means "no slot"
        return NULL
    entry = slot_array.base + slot_ref.index * STAGE2_STRIDE
    # the generation / identity check:
    if (entry.validity_word XOR slot_ref.identity) & GENERATION_MASK != 0:
        return NULL                      # slot was recycled — this GUID is stale
    return entry.object_ptr              # entry + pointer offset
```

The generation check is the thing that makes the slot map worth building. When an entity dies and its slot is later reused for a new entity, the slot's stored validity word is bumped so that it no longer matches the identity bits of any reference that pointed at the old occupant. A stale GUID still resolves through stage one (its entry may linger) and still indexes a real slot in stage two, but the XOR of the stored word against the reference's identity bits comes out non-zero under the generation mask, and the resolver returns NULL instead of the pointer to whatever lives in that recycled slot now. A dead GUID gets you *nothing*, never a wrong-but-plausible object. That single compare is the difference between a correct world model and a fountain of use-after-free bugs.

Note what the two stages buy together. Stage one gives you stable external keys (GUIDs the server hands out) resolving to compact internal indices. Stage two gives you those indices resolving to pointers *with a liveness proof*. Neither half alone is enough: a bare hash-to-pointer map has no liveness proof, and a bare slot array has no way to find a slot from a 128-bit name. Chained, they are a textbook handle-indirection table.

### What you get back: class identity vs. spawn category

The pointer the resolve returns is an instance derived from the base game object — the base class of the client's object hierarchy. The object carries its runtime class as a one-byte **TypeID**, and that TypeID indexes a hierarchy-mask table: one word per type whose bits encode the is-a relationships (is-a UNIT, is-a PLAYER, is-a GAMEOBJECT, and so on), matching the server's own type-hierarchy table for the shared types.

Here is a subtlety that is easy to conflate. The GUID carries the entity's *spawn category* in its type tag, the axis the server uses to bucket things. The object carries its *class identity* in its TypeID, the axis the client's code uses to decide what methods apply. These are related but not the same axis: the GUID type tag tells you which table to search; the object's TypeID tells you what the object *is* once you have it. A lookup uses the first to find the object and the second to interpret it.

## The second registry: the client-side entity layer, an archetype ECS

The object manager just described is the classic, object-oriented world model, and for the entities that have always existed in the game (units, players, items, game objects, containers, corpses, pets, dynamic objects) it is the whole story. Each is a subclass of the base game object, with health, auras, movement and mirrored fields living as object fields.

Alongside it sits a second registry built on a completely different philosophy: **the client-side entity layer**, an archetype-based entity-component system (Certain). It is a dedicated entity-system subtree with an archetype registry, an entity memory store, and a shared types header, and the vocabulary is textbook ECS: archetypes, fragments, fragment bitsets, entity records, an opaque entity-id handle. In an ECS, an entity has no class and no object; it is just an identity, its state is plain-data "fragments," and entities that share the same set of fragments share an *archetype* that stores them contiguously so the system can iterate them with cache-friendly sweeps.

The obvious question is why a mature client would carry two entirely different models of "an entity" at once. The answer is that this is a **staged refactor, not a replacement**. The ECS is used for the newer systems (the housing and neighborhood family, mesh objects, cursor-mode interaction) where there was no legacy object-oriented code to break, and where data-oriented bulk iteration is a real win. The old entities keep their battle-tested object-oriented implementation untouched. Rewriting every legacy entity into the ECS in one move would be enormous and risky for no immediate gain; introducing the ECS only where new systems live costs nothing to the old path and lets the new systems be data-oriented from day one. Two registries coexisting is what a careful migration looks like mid-flight, not a design smell.

Crucially, the entity layer's entity-id reuses the **same top-six-bits type-tag layout as a GUID**. That shared convention is not a coincidence; it is what lets a single bridge hash GUIDs and entity-ids consistently.

### The bridge, lazily populated

Neither registry stores a reference to the other. The link between them is a third, separate singleton: a hash map from GUID to entity-id. Given a GUID, you can look up *either* the classic object pointer (through the two-stage slot map above) *or* the ECS entity (through this bridge), independently.

The bridge is **lazily populated**, and this is the honest shape of the thing, not an optimization bolted on. Only GUIDs that belong to an ECS-managed system ever get a bridge entry. A classic player or creature typically has no entry in the bridge at all, because nothing about it is ECS-managed. An entry is added when an ECS system adopts a GUID and removed when that entity dies or phases out, through dedicated unlink and drain paths (Certain). When legacy object-oriented code needs to read data that an ECS system owns, it goes through an object-dispatch interface that lets it query ECS-managed state without knowing anything about archetypes or fragments.

```
resolve_classic(guid)  -> two_stage_slot_map(guid)     # the OO object, or NULL
resolve_entity(guid)   -> bridge_map.get(guid)         # the ECS entity-id, or absent
# the two are independent; most GUIDs resolve on the classic side only
```

## Worked example: a combat packet names a unit

Here is the common path, start to finish. A combat packet arrives naming its subject by GUID, say a unit that just took a melee hit. (Getting the packet to the right handler is the packet dispatcher's job, covered in its own chapter; pick up the story at the point where a handler holds a GUID and needs the unit.)

1. **Type dispatch.** The handler calls the object-manager resolve with the GUID. The resolver reads the top six bits of the GUID's high half, the creature type tag, and selects the creature hash table inside the singleton.

2. **Stage one — hash to a slot reference.** It hashes the 128-bit GUID, probes the creature table, and finds the entry whose stored GUID halves match. The entry's payload is a slot reference, not a pointer.

3. **Stage two — resolve and validate.** The slot reference indexes the generational slot array. The resolver XORs the slot's stored validity word against the reference's identity bits under the generation mask. If the creature is still alive, the bits match, and the resolver returns the base-game-object pointer for that unit. If the creature had died and its slot been recycled, the bits would not match and the resolver would return NULL, and the handler would correctly do nothing rather than scribble on a stranger.

4. **The handler acts on the live object.** With a validated pointer in hand, the handler reads the object's TypeID to confirm it is dealing with a unit and proceeds to act on it.

The honest boundary here is step four's *field data*. This chapter establishes how you get a correct, live object pointer from a GUID. It does **not** describe how that object's fields — its health, its auras, its position — are filled in from the server's bulk object-update stream. That path (the bulk object-field deserializer behind the object-update message) is a separate, heavier machine, and it is deliberately out of scope here (Unverified for this path). What the world model establishes is *where* those updates land: the object that the two-stage resolve hands back (Certain). *How* they land is that other machine's story.

The resolution flow below traces that same path once more — a stable name resolving to a live object through the object manager's two-stage lookup, and the separate join from the live object's id into the standing data tables for its display and reference data.

```mermaid
flowchart TD
    GUID["Stable name (GUID)\ntop 6 bits = type tag"]
    OM["The object manager\n(two-stage lookup)"]
    S1["Stage one: per-type hash table\nhash the GUID, probe, compare both halves"]
    S2["Stage two: generational slot array\ngeneration / validity check"]
    STALE["Return nothing\n(stale name: generation mismatch)"]
    OBJ["Live object\nruntime fields: id, counts, flags"]
    TABLES["Standing data tables\n(static templates)"]
    STATIC["Display / reference data\nname, icon, quality"]

    GUID -->|"type tag picks the table"| OM
    OM --> S1
    S1 -->|"slot reference (not a pointer)"| S2
    S2 -->|"generation check fails"| STALE
    S2 -->|"generation check passes (Certain)"| OBJ
    OBJ -.->|"id keys into the tables (join is Unverified: keying, not a proven offset computation)"| TABLES
    TABLES --> STATIC
```

The solid path is the GUID-to-live-object resolve, settled end to end. The dashed edge is the join the book reuses everywhere: the live object carries an id, and that id *keys into* the standing data tables to pull a static template. How the id maps onto a table row — whether it is a computed offset or some other lookup — is not established (Unverified); the diagram draws it as a single labeled join and no more.

## How it connects

**Upstream**, the world model is fed by the inbound packet path. The receive and framing layers turn bytes into messages; the **packet dispatcher** routes each message to the subsystem handler that owns its opcode; and those handlers are the primary callers of the GUID resolve, because almost every server message names its subjects by GUID. The world model is the thing those handlers consult to turn a name into an object.

**Downstream**, the world model is what nearly everything else is a *view* of. The UI reads it to draw unit frames and nameplates; targeting reads it to find what you clicked; the combat and spell subsystems read it to apply their effects to the right object. When another chapter in this book says a handler "writes a unit field" or "updates a cooldown on the caster," the unit and the caster are objects the world model resolved. It is the standing state; the rest of the client is queries against it.

## What's open

The resolve path is settled end to end (Certain); what the chapter does not establish falls into three areas.

**The bulk object-field path is a separate machine, out of scope here (Unverified for this path).** As said in the worked example, this chapter covers GUID-to-object resolution, not how an object's field data is streamed in. The object-update message's bulk object-field deserializer is a distinct, heavier machine. Nothing here should be read as describing it.

**Two internal details are undetermined and non-load-bearing (Unverified).** The stage-one hash entry carries a secondary value whose meaning in the *core* object-manager tables is undetermined (it is clearly the mapped value in the ECS's own reuse of the same hash-map template, but the core path only consumes the slot-reference payload). And it is undetermined whether the object-manager singleton pointer and the per-type dispatch table are the same singleton viewed two ways or two cooperating globals — both drive the identical resolve. Neither affects the mechanism this chapter describes; both are flagged so the gap is visible rather than hidden.

**The ECS side is mapped in outline (Likely).** The archetype registry, the entity memory store, the entity-id layout and the bridge's unlink/drain paths are settled (Certain). The entity create/destroy entry points and the exact slot layout of the object-dispatch interface are an implementation detail beyond this discussion. The *design* — two coexisting registries, a shared type-tag convention, a lazy bridge — is established (Certain); some of the ECS's internal plumbing is left to the reader.

## Design takeaway

When a system hands out long-lived external names for things whose storage is short-lived and recycled (exactly the situation of a game client receiving a firehose of entity references from a server) the clean answer is not a direct name-to-pointer map but an indirection: **a generational slot map**. Names resolve to slots, slots carry a generation counter, and a lookup proves liveness with a single compare before it ever dereferences. The client pays one extra indirection and one XOR to make "look up a dead thing" return nothing instead of garbage. In a world model that fields thousands of references a second, that is one of the best trades in the whole client.



# The Update Packet: Applying Server State to Live Objects


*The object-update message is the message that carries the server's version of reality into the client — who exists, what changed about them — and the client applies it through one uniform per-component reflection mechanism rather than a special case per entity type. This chapter is how that mechanism works.*

## Why it exists

The world model chapter established how the client turns a server's 128-bit GUID into a live pointer. This chapter is about what the server does with that pointer once the client has it: it streams *changes*. A unit took damage, a player changed zones, a game object opened, a new creature came into view; all of it arrives as the object-update message, a batch message that either creates objects or mutates fields on objects that already exist.

Volume and variety arrive together, and that is the problem. The server sends thousands of these updates per second, and the things they touch are wildly heterogeneous: a player has hundreds of fields a creature does not; an item has a stack count and an owner; a game object has an animation state; a housing decoration has a placement. A naive client would write one apply routine per entity type (`apply_player_update`, `apply_unit_update`, `apply_item_update`), each a hand-maintained wall of field assignments, each a place to introduce drift against the server's wire format, each a function somebody has to remember to edit when a new field is added.

The client refuses that shape. Instead it treats every object as a bag of **components** (the client's own term is *fragments*), and it applies updates one component at a time through a single uniform path. Add a new kind of thing to the game — a new housing piece, say — and you register its component; you do not touch the netcode. The apply loop never learns the names of entity types. It knows only: *here is a component id, here are its changed bytes, go find the routine registered for that id and let it deserialize itself.* This is an entity-component-system (ECS) design, and the client's name for it is **the client-side entity layer**, a Fragment/Archetype system (Certain).

## The mechanism

### From opcode to a blob span

The decode half is deliberately thin. The handler for the object-update message reads a short header off the wire — a count/flags word, a 32-bit id (a map or area identifier, consumed downstream as a routing key), a flags byte — and, if present, a list of destroyed-object GUIDs (16-byte global object ids, the objects that just left view). Then it does the one thing that matters for apply: it reads a length, reserves that many bytes out of the receive buffer, and stores a **(pointer, length) span** over the raw object-field payload. It does not copy the payload and it does not decode it. The decoded message is a header plus a *reference* to the bytes still sitting in the recv buffer.

This mirrors the pattern the serialization chapters described: the reader's job is to produce a typed shape over the wire bytes, not to interpret the whole thing eagerly. Here the "typed shape" is intentionally shallow: everything interesting about a unit's health or a player's inventory is still, at this point, undifferentiated bytes behind that span. The per-field decode is deferred to the apply stage, where the component machinery lives.

The decoded message is then handed to a dispatcher. One important fact about that dispatcher: it is **single-threaded by design and re-entrancy-guarded, not lock-protected** (Certain). It carries a non-atomic depth counter — increment on enter, decrement on exit — and when the depth returns to zero it compacts its listener list and drains a deferred add/remove queue. The non-atomic read-modify-write on that counter means there is no concurrent access to a given bus instance; the client never contends this path across threads. (Which thread owns it — the main thread or a dedicated wire thread — is an implementation detail beyond this discussion and does not matter for apply; what matters is "one thread per bus object, re-entrancy not concurrency.")

### The per-record loop

The dispatch lands in the mirror-system apply processor. From there the batch is walked one record at a time. Each record begins with a single opcode byte that forks the whole apply:

```
apply_batch(message):
    cursor = message.blob_span          # the raw object-field bytes
    while records remain:
        record_op = read_u8(cursor)
        if record_op == 0:              # VALUES — mutate an existing object
            apply_values(object, cursor)
        elif record_op in (1, 2):       # CREATE — build a new object
            create_object(record_op, cursor)   # op distinguishes the two create variants
        else:                           # >= 3
            error("bad object update record")
```

This one byte is the pivot of the entire design, and it names the two reconcile strategies the client runs:

- **CREATE** re-applies *all* of an object's fields, the dense path. When an object first comes into view the client has nothing, so the server sends a full snapshot and the client walks every component the object has, applying each in full.
- **VALUES** walks only the fields that changed, the sparse path. For an object the client already knows, the server sends a changed-field mask and only the bytes for the set bits, and the apply loop touches only those.

Both paths are real and distinct (Certain); they are not two guesses about one mechanism. They are two code routes, forked by this record byte, writing into the same object storage from the same component machinery. The difference is only *how much* of the object gets re-applied.

### The component walk

The heart of the chapter is the VALUES path, the sparse apply. It is a two-level walk. The outer level decides *which components* of the object are present in this update; the inner level, inside each component, applies that component's changed fields.

The present-component list is read straight off the blob as a run of 1-byte component ids terminated by a sentinel (`0xFF`), and diff-merged against the components the object already carries. Then, for each present component id, the loop does the dispatch that this whole chapter orbits:

```
apply_values(object, cursor):
    present = read_component_id_list(cursor)   # bytes until 0xFF, merged into the object
    for component_id in object.components:
        if component_id not in present:
            continue
        meta      = component_meta[component_id]     # static-shape metadata row
        component = object.get_component(component_id)
        apply_fn  = component_table[component_id].apply   # the per-component deserializer
        apply_fn(component, &object_handle, flags, cursor, meta)
```

The whole apply path, end to end (dashed edges and the parenthesised labels mark the one piece that is installed/resolved at runtime rather than fixed in the on-disk image):

```mermaid
flowchart TD
    A["object-update message handler"] --> B["decode: header + (ptr,len) blob span<br/>no eager decode of payload"]
    B --> C["mirror-system dispatcher<br/>single-threaded, re-entrancy-guarded"]
    C --> D["per-record loop:<br/>read 1-byte record opcode"]
    D --> E{record_op?}
    E -->|"0: VALUES"| F["mutate existing object"]
    E -->|"1 or 2: CREATE"| G["full snapshot:<br/>build new object"]
    E -->|">= 3"| H["error: bad update record"]
    F --> I["walk present-component list<br/>(ids until 0xFF sentinel)"]
    I --> J["index component table<br/>by RAW wire id (no remap)"]
    J -. "apply fn-ptr<br/>(installed at boot / resolved at runtime)" .-> K{"marker or<br/>data-bearing?"}
    K -->|"marker fragment (17 tag fragments)"| L["generic metadata / cell apply<br/>(health rides here)"]
    K -->|"data-bearing fragment (13)"| M["bespoke deserializer"]
    M -. "base object: vtable-indirect<br/>(target resolved at runtime)" .-> N["concrete per-fragment reader"]
    L --> O["GUID-keyed notification sweep<br/>refreshes bound UI"]
    N --> O
    G --> O
```

Three things about this dispatch matter, because each is a deliberate design decision (Certain).

**The index is the raw wire id, with no remap.** The component id pulled off the wire is used *directly* to index both the metadata table and the function-pointer table. There is no translation layer between "what the server calls this component" and "what the client calls it." The wire id *is* the local id. This is the branchless, indexed dispatch an ECS wants: no switch on entity type, no hash lookup, no per-session translation. Multiply the id by the row stride, load the slot, call it. Adding a component means adding a row; it does not mean editing a dispatcher.

**The call is through a function pointer in a per-component table.** The apply routine for a component is not reached by name; it is a slot in a table keyed by component id. The dispatch is, in effect, `component_table[id].apply(component, handle, cursor)`. This is what makes the netcode blind to entity types: the apply loop calls a pointer; the pointer knows how to deserialize its own component's fields out of the blob cursor. The whole point of the table is that the loop never branches on *what* the component is.

**The storage model behind it is static and uniform.** Where a field actually lands in memory is not runtime-dependent (Certain). Unit fields live in a struct-of-arrays layout — parallel `int32` arrays, stride 4, indexed by a field id run through a static resolver (`offset = array_base + resolver(field_id) * 4`), with wide fields (the `int64` health family) pulled out into dedicated qword slots because they do not fit an `int32` cell. None of that layout is runtime-built. Given a field id and an object's type, the byte offset is computable offline. What is runtime is only the *dispatch* — which function fires for a given component — not *where* the field lives once that function runs.

### The two kinds of component: markers and deserializers

The client registers roughly thirty component fragments, and they split cleanly into two kinds. That split is the key to understanding how something as specific as a unit's health rides this generic machinery.

Seventeen of the fragments are **pure markers** — the client's own tag strings for unit, player, game object, item, corpse, area-trigger, conversation, the housing tags, and so on. These register the *default no-op* routine in their apply slot. A marker fragment does not carry a bespoke deserializer; its fields are applied by the **generic metadata-driven path** — the apply loop reads the fragment's static metadata (which tells it each field's element size and where its cell sits) and copies the changed bytes into the computed cell. The marker's only job is to say "this object is-a Unit / is-a Player"; the data application is generic.

The other thirteen are **data-bearing fragments**: the base game object and the mesh/vendor/housing/player-component set. These install a *bespoke* apply routine that tail-calls a concrete, hand-written per-fragment deserializer. The base game object, for instance, binds its apply to a virtual method on the component instance's own vtable. The housing and player fragments bind directly to concrete deserializers, and those readers are hand-written: they do presence-masked, mixed-width field pulls (a byte here, a 16-byte GUID there, a variable-length block) and raise change-notifications as they go — categorically unlike the generic cell-copy the marker fragments ride.

Here is the payoff, and it is the surprising part: **the health field rides the generic path, not a bespoke one.** The unit-marker fragment, the one that owns the `int64` health family, installs the *default no-op* in its functor slots. There is no bespoke "set unit health from the wire" routine to find, because the client did not write one. The health qword is written by the generic metadata/cell apply: the loop reads the unit marker's metadata, sees a field whose element size is 8, and copies the eight wire bytes into the cell the resolver computes from the component instance base. Health is special to a *reader* (it has prediction, a secret-value branch, a usePredicted flag — see the health-prediction chapter) but on the *apply* side it is just "a field whose size is 8" in a fragment's metadata. The uniformity is total: the single most-watched field in the game has no special apply code at all.

## The worked example: a creature takes damage

A creature you are fighting takes a hit. The server decrements its authoritative health and, on its next update tick, sends you an object-update message; here is that update, start to finish.

1. The object-update handler reads the header, finds no destroyed-GUID list, reads the payload length, and stores a (ptr, len) span over the changed bytes still in the recv buffer. No decode of the payload yet.
2. The message goes to the mirror-system apply processor, single-threaded, re-entrancy-guarded.
3. The per-record loop reads the first record's opcode byte. The creature already exists in your world model, so the byte is `0` — a VALUES update.
4. `apply_values` resolves the creature's object pointer (via the slot-map the world model chapter describes), reads the present-component list off the blob, and finds the unit-marker fragment among the components with changed fields.
5. The loop indexes the component table at the unit marker's id — raw, no remap — and finds the *default no-op* in the bespoke slot, so application falls to the generic metadata path.
6. The generic path reads the unit marker's metadata, walks the changed-field mask, and for the health field — element size 8 — copies the eight wire bytes into the authoritative health qword at the computed cell.
7. Downstream, a notification sweep keyed by GUID refreshes any UI listeners bound to that object, so the health bar updates.

The authoritative health is now the server's number. Note what did *not* happen: no `apply_unit_update` function ran, no code branched on "this is a creature," nothing in the netcode knew what health was. A component id indexed a table, a generic routine copied a sized cell, and a UI refresh fired. The exact same seven steps, with a different component id and a different cell size, apply a player's inventory slot or a game object's animation state.

## The apply table and the seam that wasn't

The dispatch the worked example glided over has one seam in it: the per-component function-pointer table that `apply_values` indexes starts all-zero in the on-disk image, and the routines are installed at runtime. This raised a question worth its own telling — could the routing be rewired per session, by the anti-cheat module or some other anti-tamper piece? The short version for this chapter: it is wired **once at engine boot, from the exe's own code, and is reconstructible offline** (Certain) — the per-session rewrite hypothesis is dead, and the binding is resolved. The full story, and why it is a methodology lesson rather than a mechanism detail, is told in *The One Seam That Wasn't*.

## How it connects

This chapter sits downstream of the connection and decode machinery and upstream of the UI. **Upstream**, the packet dispatcher chapter explains how the object-update message is routed to its handler in the first place, and the serialization chapters explain the reader that produces the shallow decoded shape and the blob span this chapter consumes. The world model chapter is the other half of apply: before a VALUES update can mutate a creature, the slot-map it describes must resolve the creature's GUID to a live pointer, and CREATE records are how objects enter that slot-map to begin with. **Downstream**, once a field changes, the GUID-keyed notification sweep refreshes the UI listeners bound to that object — the path the health-prediction chapter picks up, where the authoritative value this apply loop just wrote reconciles against the client's local guess. And *The One Seam That Wasn't* is this chapter's methodology companion: it takes the one runtime-installed piece of the apply mechanism — that initially-zero table — and tells how it is boot-time and local rather than remote-controlled.

## What's open / the boundary

The mechanism is settled end to end (Certain): decode to blob span, the per-record CREATE/VALUES fork, the present-component walk, the raw-id indexed dispatch, the marker-vs-bespoke split, and the static storage layout the generic path writes into. The binding that looked runtime-only is resolved — boot-time, local, reconstructible offline.

What remains genuinely not-settled is narrow and named: (1) runtime immutability of the apply table against a hypothetical *injected* external writer is not established, and is marked not-yet-confirmed rather than closed (Unverified); (2) the live component-instance base pointer that the generic cell apply writes through for marker fragments is a runtime value — the *path* is generic and settled (Certain); only the live base is runtime. Neither is a wall; both are the honest edge of the mechanism. (How the project reached that verdict — and why it is a methodology point — is the subject of *The One Seam That Wasn't*.)

## Design takeaway

The transferable pattern is **uniform reflection over a component table, indexed by a raw wire id.** The client does not special-case entity types in its netcode; it turns "apply server state" into "for each present component, call the deserializer registered under its id." That buys a single apply path, the ability to add a component without touching the dispatcher, and a branchless indexed call instead of a type switch. The cost is one all-zero table filled at boot and a layer of indirection — the piece that looked runtime-only and sent the project on the chase recounted in *The One Seam That Wasn't*.



# Reference Data — The Standing-Data Contract


*Half of everything the client knows about the game was decided by the studio, shipped as tables, and never changes while you play; the standing data tables are those tables, and the way the client and server agree on their shape is a contract neither side can quietly break.*

## Why it exists

The client holds two very different kinds of truth about any game concept, and the whole of this chapter follows from keeping them apart. Take a particular defensive cooldown spell. Some facts about it are true for *every* copy of that spell, on *every* machine, until the next patch ships: its cast time, its school, its icon, the attribute flags that mark it as the particular kind of spell it is. Other facts are true only right now, for this one cast, on this one unit: whether it is active, how many seconds remain, who cast it on whom.

The first kind is **standing data**. It is immutable during play, identical on every client, and enormous: one spell table alone carries over four hundred thousand rows. The second kind is **live state**, and it is tiny by comparison: a handful of values that change constantly and differ from unit to unit. The receive-path and dispatcher chapters in the previous part were entirely about live state, packets arriving and mutating the world. This chapter is about the other half, the standing data, and the files that hold it: the **standing data tables**.

Keeping standing data out of the live-state machinery is not an accident of organization; it is the design decision that lets the rest of the client be small. A client that baked every spell's properties into live state would ship those properties over the wire on every cast. A client that compiled them into code would need a patch to change a single spell's icon. The standing-data layer exists so that neither of those is true: the standing data lives in tables, the tables are shared by both ends of the connection, and a reference to a row is enough to stand in for everything the row contains. Four consequences follow from that arrangement, and they are the spine of this chapter.

## The mechanism

### The client ships data, not logic

The first consequence is the one a reader feels immediately when they go looking for the game's rules inside the client and cannot find them. The client does not contain a line that says *if the spell is this particular id, it is a big defensive cooldown*. There is no hardcoded list of defensive spells, no switch over spell IDs, nowhere a designer's balance decision is frozen into an instruction.

What the client has instead is a pair of generic pieces: a **row loader** that, given a table and an ID, hands back that row, and a set of small **predicates** that ask one question of one column. The question "is this a big defensive?" is answered not by consulting a list but by reading one bit out of one column of the spell's row. The row is data; the predicate is a bit-test; the list of which spells qualify lives entirely in the table.

```
is_big_defensive(spell_id):
    row = standing_data_lookup(spell_table, spell_id)   # generic loader, any table
    if row == null:
        return false
    return bit_is_set(row, BIG_DEFENSIVE_FLAG)   # one bit of one column
```

This is why the predicate is a bit-test over table data and not a hardcoded spell list, and the pattern repeats across the whole client. Every "is this spell / item / effect the special kind?" question has the same shape: a generic lookup followed by a cheap test on a column. The behavior of the client is therefore *authored in the tables*. A designer at the studio flips a bit in a row, the next patch ships the new table, and the client's behavior changes with no code change at all. The logic the client runs is fixed; the data it runs that logic over is where the game actually lives.


### The layout signature is the contract

If both the client and the server are going to lean on the same standing data, they need a way to be certain they hold the *same* standing data — not just the same values, but the same shape. This is the deep reason the file format is built the way it is, and it is the second consequence.

Every standing-data table carries a **layout signature**: a hash computed over the table's column layout, how many columns, of what widths, in what order. It is a content hash of the schema, not of the data. For the spell-properties table the client uses, that signature is a specific 32-bit value, and here is the fact that makes it load-bearing: **the same signature appears in the on-disk table file and in the client's own descriptor for that table, byte for byte (Certain).** The file and the code that reads it are locked together by that number: the client carries the layout it expects, the file carries the layout it has, and the two match.

The point of a content hash of the layout is that a mismatch is detectable *immediately*, before a single row could be misread. The server is authoritative for live state (it decides what actually happens in the world) but it is not shipping the standing data on every packet. Both ends must agree on the shape of that standing data, because a packet that says "this spell, effect 3" has to mean the same thing when the client expands it as it did when the server composed it. If the client's table had a different column layout than the server expected, "effect 3" would point at different data on each side, and the two ends would silently disagree about the world. A content hash of the layout is exactly the tool for making that agreement checkable rather than hoped-for: a layout mismatch becomes a single failed comparison instead of a drift that surfaces one misread column at a time. (That the client carries and checks such a signature is settled (Certain); that the *server* performs the matching comparison on its side is the design premise this format is built around (Likely), not something the client itself establishes.)

The match has a second consequence: because the signature in the on-disk file equals the signature in the client's descriptor, the file's column layout *is* the client's record layout — the two describe the same table (Certain). Everything the following consequences say about a specific column rests on that one equality.

### Why the wire can be thin

The third consequence is the structural link back to the previous part. The inbound packets in the receive-path and dispatcher chapters were strikingly small: the server would send a spell ID and a few live values and consider a complex game event fully communicated. That economy is *paid for* by the standing-data layer.

Because both ends share the standing data, the server never has to describe a spell. It does not send "a defensive cooldown aura with these forty properties, this icon, this school, this cast time." It sends an **ID** and whatever live state is genuinely particular to this moment — a duration, a stack count, a caster. The client takes the ID, looks up the row locally, and expands it into the spell's full meaning on its own side. The server did the same expansion against its own copy of the same table. Neither side had to transmit the properties, because the properties were agreed in advance and verified by the layout signature.

So the reference table is what makes an ID a *sufficient* reference. An ID is only a compact handle if both ends can independently turn it into the same thing, and that is exactly what shared, hash-checked standing data guarantees. The wire stays thin because the tables carry the weight: Part II's packets deliver IDs and deltas, and this layer is what gives those IDs meaning without putting the meaning on the wire.

### The runtime indirection is the shape of a generic engine

The fourth consequence is a direct result of the generic design: no column's position is a compile-time fact.

The client does not "know," as a compile-time constant, that the big-defensive flag lives at a particular byte of the spell record. It cannot, because the same loader code serves *every* table. A generic row engine (one function that loads any table given its descriptor) cannot have any table's column offsets baked into it. Instead it reads the table's **descriptor** when the table loads, and from that descriptor it builds a column-to-offset map at runtime. "Where is column N?" is then a lookup in that per-table map, not a fixed number in the code.

That runtime column-to-offset computation has a hardening side effect — no fixed byte position names a column — but it is, more fundamentally, just the natural shape of a generic table engine. Write the loader once, make it work for four hundred tables, and no column offset *can* be a compile-time constant; every one has to be computed from the descriptor the table carries (Certain). The indirection is not a trick laid over an otherwise simple design; it is what "one loader for every table" necessarily looks like from the inside.

The only way to know a column's position is the one the client itself takes at load time: read the table's descriptor and compute the layout from it. There is no shortcut that the client's own design does not also have to take.

## Worked example: the big-defensive predicate is one bit of one column

The four consequences converge on a single traced example, compact and settled end to end (Certain). The client exposes a Lua-facing predicate — a big-defensive check — that answers whether a given spell is one of the game's designated major defensive cooldowns. It is the perfect specimen because it is almost nothing: a lookup and a one-bit test.

Follow it through all four.

**It is data, not logic.** The predicate does not consult a list of defensive spells. It takes the spell ID, runs it through the generic row lookup to get the spell's standing-data row, and tests a single bit. There is no spell-specific code anywhere on the path: the same handful of instructions would answer the question for any spell; only the table data differs.

**It rests on the layout signature.** The row the predicate reads is a row of the spell-properties table, and the identity of that table is not a guess. The client's descriptor for the table carries a specific 32-bit layout signature, and the on-disk table file carries the identical signature in its header. That equality is (Certain), and it is what licenses everything that follows, because it establishes that the file and the table the client reads are the same table with the same column layout.

**The thin wire delivered only the ID.** Nothing about "big defensive" ever crossed the network. The server referred to the spell by ID; the client turned that ID into the full spell row locally, exactly as this predicate does, and the "is it defensive?" question was answered entirely client-side from shared standing data.

**The bit's position is a runtime-resolved column.** Here is where confidence shades from certain to inferred. Reading the column the predicate tests against the matching descriptor, it resolves to a specific, sparsely-set flag: a single bit that is set on only fifty rows out of more than four hundred thousand. That it is a sparse boolean flag (the exact profile of a special-category marker, not a dense numeric column) is (Certain). The *name* of that bit is where certainty ends and inference begins: by the community-maintained schema for this table, the flag array it lives in is the spell's attribute-flags array, and the tested bit is bit 0 of the seventeenth attribute word (the sixteenth, zero-indexed). The bit is settled (Certain); the human-readable name for that attribute word is an inference from the community schema (Likely). Fifty spells carry it, and those fifty are the client's designated big-defensive auras.

```
big_defensive_check(spell_id):
    row = spell_row_lookup(spell_id)        # generic cache over the spell-properties table
    if row == null: return false
    return attributes_bit(row, 16, 0)       # attribute word 16, bit 0 — a sparse flag
#   ^ bit set on 50 of ~417k rows (Certain); the "big defensive" name is Likely (community schema)
```

The whole example in one sentence: a designer marks fifty spells by setting one bit in one column of a table, the table ships with a layout signature that both ends verify, the server refers to a spell by ID alone, and the client answers "is this a big defensive?" by reading that one bit out of the row it expanded locally. No spell list in the code, no properties on the wire, no fixed column offset anywhere in the client; the whole behavior lives in the data and the shared contract over its shape.

## How it connects

Reference data sits structurally *between* the two subsystems the rest of the book covers, and it is cleanest to see it as the middle layer.

**Upstream** is the inbound packet path from Part II: the receive path and the dispatcher. Those layers deliver IDs and live deltas and almost nothing else; their thinness, as the consequences above argued, is exactly what the shared reference tables buy. The dispatcher chapter's cooldown example is the companion to this one: there, a spell-cooldown packet arrived carrying a spell ID and a duration; here is where that ID becomes a spell with a school, an icon, and attribute flags.

**Downstream** is the live world model: the object manager and the unit fields that hold per-entity mutable state. The relationship between the two is complementary and deliberately non-overlapping. The standing-data row is read-only on the client and identical across every copy of the thing; the object-manager state is mutable and particular to one entity. A spell's row says what that defensive spell *is*; a unit's live state says that *this* unit has it active with eight seconds left. The hinge between them is an ID: a live entity carries the ID of its template, and the template is the standing-data row that ID names. Neither side is a substitute for the other, and the design keeps them in separate namespaces precisely so that one can be shared-and-immutable while the other is per-instance-and-live.

How the tables are physically stored, cached, and kept resident in memory (the format internals and the residency machinery) is a separate chapter. This chapter is about the *contract*: what the tables are for, why both ends must agree on their shape, and how that agreement makes the wire thin. The on-disk encoding is its own subject and is cross-referenced rather than walked here.

## What's open

The worked example sits right on top of the first boundary, so start there.

**The in-memory offset does not arithmetically map to the standing-data column (Unverified).** The predicate reads a flag at a fixed position in the client's *in-memory* record, and the file's field map resolves the *file's* column layout, but these are two different structures. The in-memory record is a repacked, cached form of the row, not the raw table bytes, and the two have different sizes and field orders. The claim this chapter makes is the settled one (Certain): the predicate tests a sparse flag bit on a standing-data-sourced spell row, and the file (locked to the client by the layout signature) shows that row carries exactly such a sparse flag at the matching logical position. What is **not** established is a byte-for-byte arithmetic bridge from the in-memory offset to a standing-data column index (Unverified): the generic loader reorders and repacks fields as it fills the in-memory record, so "in-memory byte X equals file column Y" does not hold in general and is not claimed here.

**The name is inference (Likely).** As the worked example says plainly: that the tested bit *is* set on exactly fifty spells is settled from the file (Certain); that those fifty are "big defensives" and that the bit is attribute word 16, bit 0 is read from the community schema. The schema is well-established and the inference is low-risk (the inline flag array is self-evidently the attributes region, and the fifty-row sparseness fits a special-category marker) but it is inference, and stating it as certain would overreach.

**How the studio's build pipeline populated the bit is undetermined (Unverified).** The client's read-and-load path is settled (Certain): at runtime the client reads a column out of a standing-data row and never consults any other table to answer the question. Whether the studio's *authoring* pipeline derived that column upstream from some other source is a data-build question outside what this chapter can establish, and it is left open rather than guessed.

**The format internals and residency are out of scope here.** The compact columnar encoding, the external ID list, the bitpacked scalar tail, and how tables are cached and evicted in memory are a distinct mechanism with its own chapter. This chapter deliberately stops at the contract.

## Design takeaway

**A content-hashed shared schema is the contract between two programs that must agree without talking.** The client and server never negotiate the shape of the standing data at runtime; they each compute a hash of the layout they hold and refuse to proceed if the hashes differ. That one number turns "do we agree on the shape of four hundred thousand rows?" into a single comparison, and it is what lets everything else be cheap: the wire can send bare IDs, the client can ship data instead of logic, and a designer can change the game by flipping a bit in a table instead of patching code. The reference tables are not a database bolted onto a game client; they are the shared source of truth that makes a thin protocol and a small client possible at all.



---

# Part V — Memory & Containers

*The allocators and data structures the object model and UI are built out of.*



# Allocators and Object Lifetime


*The client builds and tears down interface objects constantly as you play; this chapter is about where those objects' memory comes from, and where it goes when they die, which turns out not to be the heap.*

## Why it exists

A running client is a churn of objects. Open your bags and a few dozen item buttons come into being; close them and they are gone. Target a new enemy and a unit frame reconfigures; mouse over a spell and a tooltip is born and dies in the space of a second. The interface is not a static scene. It is a population that is constantly being created and destroyed, and much of it is driven by addon Lua calling the frame-creation call in loops. An action-bar addon might build a hundred frames at login; a combat-log addon might churn through thousands of short-lived rows in a single fight.

The naive way to back that churn is to lean on the general heap: every frame-creation call becomes a `malloc`, every teardown a `free`. That works, and for a slow-changing scene it would be fine. But it has two costs that matter at interface scale. The first is speed: a general-purpose allocator has to search size-class structures, split and coalesce blocks, and touch bookkeeping that is shared across every subsystem in the process. The networking layer, the renderer, the crypto library all contend for the same heap. The second is fragmentation: a steady stream of same-sized objects that are allocated and freed in no particular order will, over hours of play, leave a general heap pocked with holes that no single later request fits neatly.

An interface object is an unusually good candidate for a better approach, because it has two properties the general heap cannot exploit. Every object of a given class is *exactly the same size*: the base UI frame is 560 bytes every time. And objects of a class are created and destroyed over and over, so the memory a dying object vacates is almost certainly wanted again, soon, by another object of the same class. The client's memory design for the interface is built entirely around those two facts. It layers a per-class recycling pool over the shared heap, so that the common case (make a frame, destroy it, make another) never touches the general allocator at all.

## The mechanism

The design is two tiers. At the bottom is one general-purpose heap shared by the whole process. On top of it sit many small fixed-block *pools*, one per object class, each of which hands out and takes back blocks of exactly one size and recycles them through a free list. A frame is born by taking a block from its class's pool and constructing an object into it; it dies by running its destructor and handing the block back to the pool, not to the heap. The heap is touched only when a pool runs dry and has to grow.

### The bottom tier: a tagged general heap

The shared allocator is the client's own in-house heap library, split into two cooperating paths: a **large-block path** and a **small-block path**, the latter a per-thread, size-bucketed small-block allocator used for the rest. Every block it returns carries a sixteen-byte inline header immediately before the usable memory. That header stores the block's size and size-class bucket, and it is stamped with a magic sentinel so that the free path can validate, on every release, that the header has not been trampled by an overflow from the block before it. The heap is emphatic about this: its own corruption diagnostic says, in as many words, that once the header is damaged it is *impossible to know which of the two paths an allocation came from*. The magic is the client's line of defence against silent heap corruption.

The entry point the pools actually call is a tagged allocator — one that takes, alongside the size, a small diagnostic tag naming the call site. It rounds the request up to a sixteen-byte boundary, optionally notifies an accounting hook, and then calls the small-block-path routine that writes the magic header and returns the block. If the allocation fails it reports out-of-memory rather than returning a silent null.

One clarification matters here, because it is an easy trap to fall into. There is a separate function, the *heap-tracker charge* routine, that the destructor path calls, and it is **not** an allocator. It is leak accounting: a bookkeeping call, invoked at tens of thousands of sites across the binary, that records charges against a running total so the client can report leaks. It never allocates a block and never returns memory. The real allocation goes through the tagged allocator described above (the client's in-house tagged allocation entry point); the charge routine is destructor-side accounting that happens to sit near the free path. Confusing the two would make the whole model wrong: *the thing that gives you memory and the thing that counts your leaks are different functions.*

### The top tier: a per-class fixed-block pool

Each heavy interface class gets its own pool, a data allocator in the client's own terms. A pool is a small structure that knows four things that matter: the fixed block size it hands out, how many blocks live in one slab, the head of a list of slabs it has grown from the heap, and the head of a *free list* of blocks currently available for reuse. The free list is intrusive: a free block stores, in its own first bytes, the address of the next free block. There is no separate index or bitmap; the free blocks themselves are the list, threaded through one another.

The two-tier shape is easiest to see as a picture: the shared tagged heap at the bottom, a per-class pool sitting on top of it, and within the pool a slab carved into fixed-size cells with the free list threading the ones currently available.

```mermaid
flowchart TB
    subgraph POOL["Per-class pool (one fixed block size)"]
        direction TB
        FH["free_head"]
        subgraph SLAB["Slab (one heap allocation, carved into cells)"]
            direction LR
            C0["cell 0 (live)"]
            C1["cell 1 (free)"]
            C2["cell 2 (live)"]
            C3["cell 3 (free)"]
            C4["cell 4 (free)"]
        end
        FH -->|"points at first free cell"| C1
        C1 -->|"next-free stored in cell"| C3
        C3 -->|"next-free stored in cell"| C4
        C4 -->|"end of free list"| NIL["null"]
    end
    subgraph HEAP["Shared tagged heap (bottom tier)"]
        direction TB
        HDR["16-byte tagged header per block, then usable memory"]
    end
    POOL -->|"grow: one heap allocation when free list is empty"| HEAP

    ALLOC["acquire: pop free_head"] -.->|"recycle (LIFO)"| POOL
    FREEOP["release: push cell back onto free_head"] -.->|"recycle (LIFO)"| POOL
```

The live cells hold constructed objects; the free cells hold nothing but the pointer to the next free cell. Acquiring pops a cell off the free list and hands it to a constructor; releasing pushes a dead object's cell back onto the same list, to be reused rather than returned to the heap. The heap underneath is reached only on the grow edge, when the free list is empty.

Acquiring a block is a decision with two branches:

```
acquire(pool):
    if pool.free_head != null:             # the common case
        block = pool.free_head             # pop the LIFO free list
        pool.free_head = *block            # next free block was stored in this one
        pool.live_count += 1
        return block
    else:                                  # free list empty: grow
        slab = heap_alloc(pool.block_size * pool.blocks_per_slab + header)
        thread slab into pool.slab_list
        carve slab into blocks_per_slab fixed blocks,
            each block's first word pointing at the next   # build a fresh free list
        pool.free_head = first block of slab
        pool.live_count += 1
        return first block                 # (then pop as above)
```

The fast path is a few instructions: test the free-list head, pop it, patch the head to whatever the popped block was pointing at, bump the live count, done. No search, no size-class math, no contention with the rest of the process. Only when the free list is empty does the pool fall through to the slow path and *grow a slab*: a single heap allocation large enough for many blocks at once, which it then slices into fixed-size blocks and threads into a fresh free list. Growing is amortised: one trip to the general heap buys thousands of future acquisitions. (The pools also carry a high-water cap: a pool that has grown past a large slab count sets a flag, which is the machinery behind the client's "no additional frames can be created" guard.)

Releasing a block is the exact mirror, and it is the crux of the whole design:

```
release(pool, block):
    *block = pool.free_head                # store current head inside the freed block
    pool.live_count -= 1
    pool.free_head = block                 # pushed back onto the LIFO free list
```

A destroyed object is **not freed to the heap.** Its block is pushed back onto the pool's free list, where it waits to be handed to the very next object of that class. The LIFO discipline (last freed, first reused) is deliberate: the most recently released block is the one most likely to still be warm in cache. Memory leaves a pool and returns to the general heap only when the pool itself is torn down and its slabs are released, which is a rare, wholesale event, not something that happens per object.

### Placement construction into a recycled block

The pool deals in raw, untyped blocks; it knows a size and nothing else. Turning a block into a live object is a separate step. The factory, having acquired a block, *constructs into it in place*: it runs the class's constructor against the memory the pool just handed over, which installs the object's vtable pointer and initialises its fields. Because the block may be a recycled one that a now-dead object used moments ago, construction overwrites whatever stale bytes remained; the constructor, not the allocator, is responsible for leaving the object in a valid initial state. This is the classic split between allocation and initialisation: the pool answers "where does it live," the constructor answers "what is it."

There is one pool per concrete class, and the pools are genuinely separate. The base UI frame and the web-view frame are different classes of different sizes (560 bytes versus 2,968) and each draws from its own pool with its own block size, slab count, and free list. They share the *mechanism* (the same acquire and release code runs for both) but not the *memory*: a freed base-UI-frame block can only ever become another base UI frame, never a web-view frame. That separation is the whole point of the per-class split, and it is easy to miss: a web-view-frame factory looks enough like a base-UI-frame factory to be mistaken for one, but it draws from a different pool entirely. The per-class split is exactly what makes the fixed-block trick work: a pool can only hand out one size because everything it will ever hold is the same class.

## Worked example: the birth and death of a base UI frame

Trace one frame from the moment an addon asks for it to the moment it is gone.

**1. The request.** Addon Lua calls the frame-creation call for a plain `"Frame"`. The call lands in the client's frame-creation dispatcher, which reads the frame-type string and routes to the per-type factory: for a plain frame, the base-UI-frame factory.

**2. Acquire a block.** The factory calls the pool's acquire routine against the global base-UI-frame pool. In the common case the pool's free list is non-empty (some earlier frame has died and left a 560-byte block behind) so acquire pops that block off the free list, repoints the head, bumps the live count, and returns the block. No heap allocation happens. If instead this is one of the first frames of the session, or the free list has been exhausted by a burst of creation, the pool grows a slab: it makes one heap allocation sized for thousands of blocks, carves it into 560-byte pieces, threads them into a free list, and hands back the first one.

**3. Construct in place.** With a raw block in hand, the factory runs the base-UI-frame constructor into it. The constructor writes the object's vtable pointer (the table whose first slot is the frame's own destructor) initialises the frame's fields, and increments a live-frame counter the client keeps for diagnostics. The 560 bytes are now a valid base UI frame.

**4. Life.** The frame registers into its parent's child list (an intrusive linked list the parent owns), lays itself out, draws, responds to events, and does whatever the addon built it to do. None of this touches the allocator; the object simply lives in the block it was given.

**5. Death, logical teardown first.** When the frame is destroyed, a logical-teardown step runs before any memory is reclaimed: it clears the frame's state flags, detaches it from its parent, walks its own child list to tear those down, fixes up strata and visibility, and finally invokes the destructor slot in the vtable. This stage is pure bookkeeping; it unwires the object from the interface graph but frees nothing.

**6. Death, recycle not free.** The destructor runs. It releases any auxiliary buffers the object owned (strings and the like) back through the tagged free path, and then (this is the payoff) it calls the pool's *release* routine, handing the 560-byte block back to the base-UI-frame pool's free list. The block is not returned to the general heap. It sits at the head of the free list, and the next frame-creation call for a plain frame will pop it straight back out at step 2. The frame is dead; its memory is already queued to be reborn.

The whole arc, in one line: *pop a recycled block from the class pool (or grow a slab if the pool is dry) → construct the object into it → live → run the destructor → push the block back onto the pool's free list.* The general heap is involved exactly once, at the slab grow, and not at all on the steady-state make-destroy-make cycle that dominates a session.

## How it connects

**Upstream**, this machinery is driven by the UI scripting layer. Addon and built-in Lua call the frame-creation call, and the frame-creation dispatcher routes each call to the right class factory — the same dispatcher that the interface-object and interface-scripts chapters describe from their side. The allocator does not know or care that Lua is upstream; it sees only a factory asking for a block of a known size.

**Downstream**, the lifetime model ties into the object graph the UI-as-a-tree chapter builds. A frame's blocks belong to its pool, but a frame's *children* belong to the frame, threaded on the intrusive child list that logical teardown walks. Ownership is therefore split cleanly: the parent frame owns the shape of the tree (who is whose child), while the per-class pools own the backing storage (what memory each node sits in). Destroying a parent walks the tree to destroy children, and each destruction is an independent release back to that child's own class pool.

The pattern is not unique to frames, either. The same shape, a typed free list recycling fixed-size records over the shared heap, appears elsewhere in the client wherever one kind of record churns. The spell-cooldown history list in the packet-dispatcher chapter is the same idea with a different record type: acquire-or-recycle a fixed node, use it, recycle it. The per-class data-allocator pool is the interface's instance of a client-wide habit.

## What's open

Three things this chapter leaves unestablished, named rather than papered over.

**The coverage of the pool census is partial (Likely).** Two pools are established in full — the base-UI-frame pool and the web-view-frame pool — and both confirm the one-pool-per-class model (Certain). Whether *every* concrete frame class (buttons, edit boxes, and the rest) has its own distinct pool, or whether some lightweight classes share a pool, is an implementation detail beyond this discussion. The mechanism is settled (Certain); the full roster of which class maps to which pool is left to the reader. In particular, whether the texture region draws from the same pool as the base UI frame is undetermined (Unverified) and was not load-bearing for establishing the model.

**The eviction and teardown triggers are out of scope.** This chapter establishes how a block is acquired, constructed, and recycled. *When* a pool's slabs are finally released back to the heap — the runtime conditions that trigger a wholesale pool teardown — is a separate question this chapter does not answer. The slab-teardown path exists and does reach the general heap free (and the leak-accounting charge), but what drives it at runtime is not the subject here.

**The general heap's internals are summarised here, not detailed.** That the in-house heap's large-block and small-block paths are the backing heap, that it stamps the magic header, and that the pools' slab growth bottoms out in it are all settled (Certain). The fuller anatomy of the small-block path's per-thread buckets and size-class logic is the general allocator's own story and is out of scope here; this chapter needs only the fact that the pools sit on top of it and reach it solely on slab growth.

## Design takeaway

**Recycle, don't free.** When a system churns through many objects that are all the same size and all the same type, the general heap is the wrong tool for the steady state: it is general where the workload is specific. A per-class fixed-block pool exploits what the heap cannot know (that every block is identical and that a freed block is almost certainly wanted again) to turn creation and destruction into a free-list pop and push, with the heap reached only to grow. The cost is a little memory held in reserve on the free list and one pool per class to maintain. The payoff is that the operation the interface does most, make a frame, destroy it, make another, never pays general-allocator prices, and never fragments the shared heap doing it.



# Hashed Containers


*Three of the client's most-reused containers are hash tables, and almost all of them hash with the same algorithm — so the hash function is as good as a label for which container you are looking at.*

## Why it exists

The same two-line snippet of integer arithmetic sits in front of container after unrelated container across the client. It guards the spell system's cooldown lookup; it guards the event bus's listener table; it guards the object manager's GUID index. That repetition is the thread this chapter pulls on. A code base this size faces a quiet, recurring decision every time a programmer needs to hold a collection of things: write a container for the job, or reach for a shared one. The client answers the same way almost every time: reach for a shared one. Its subsystems are assembled out of a small toolkit of general-purpose containers, each written once and instantiated over and over against different element types. The spell system's cooldown list, the event bus's listener table, the object manager's GUID index, the combat log's active-filter set look, at a glance, like four unrelated pieces of engineering. They are four uses of a handful of containers from one shelf.

This chapter covers the hashed half of that shelf; its sibling, *Ordered and Intrusive Structures*, covers the ordered tree, the slot-map, the intrusive thread-safe-container family, and the sequence-and-ownership primitives. Together they are the memory mini-part's "data structures" pair.

The containers carry their own identity. The toolkit's shapes are named by in-house type strings — a chained-hash-node template in the client's in-house container namespace, a thread-safe string-keyed hash table, and the like — and those names double as the tags the client's own heap tracker stamps on each allocation. A separately-chained hash map is therefore always distinguishable from an open-addressed one, by its type tag and by its access pattern alike.

One fact belongs before anything else, because it is the single most useful disambiguator in the entire set and because it is genuinely surprising: **the client hashes almost everything with one algorithm (Certain).** Not a different hash per container, not a zoo of ad-hoc mixers, but one primitive, reused across every major hash table, with a single well-defined exception reserved for case-insensitive string keys. That is the spine of this chapter, so we settle it first.

## The hash-function map

Every container below is a hash table, so the first question to settle about each of them is the same: hashed how? Answer that once and the rest of the toolkit reads faster.

The answer is that the client uses essentially **one hash-function family**, appearing at two widths, plus one genuinely different function for strings.

The workhorse is a 64-bit integer mixer that the client applies to a key before masking it down to a bucket index. It is three rounds of the same shape: a right-shift-by-33 XORed back into the value, then a multiply by a large odd constant.

```
mix64(k):
    k = (k ^ (k >> 33)) * C1
    k = (k ^ (k >> 33)) * C2
    k =  k ^ (k >> 33)
    return k
```

Anyone who has read hashing code will find this instantly familiar: this is the **`fmix64` finalizer from MurmurHash3's 128-bit variant** (Certain), used here as a standalone integer mixer. The two multiply constants are the well-known `0xff51afd7ed558ccd` and `0xc4ceb9fe1a85ec53`, and the shift of 33 is Murmur's signature. The client did not invent a hash; it lifted a known-good finalizer and used it directly.

There is a second, narrower appearance of the same idea: a 32-bit mixer with the same structure (XOR-shift, multiply, XOR-shift, multiply, XOR-shift) and the 32-bit Murmur constants. This is **`fmix32`**, Murmur3's 32-bit finalizer, and the client uses it for the one hash table whose keys are 32-bit. So the 64-bit and 32-bit mixers are not two different hash functions; they are the same algorithm at two key widths.

The exception is strings. An integer finalizer is the wrong tool for a variable-length byte key, so for case-insensitive string maps the client uses **FNV-1a**, the classic byte-at-a-time hash: start from a fixed basis, and for each byte, XOR it in and multiply by a fixed prime. The only client-specific twist is a fold applied to each byte before it is mixed (uppercase `A`–`Z` are mapped to lowercase) so that two spellings that differ only in case hash to the same bucket. That fold is what makes the attribute map case-insensitive, and we will see it again in its own section below.

So the whole map is short enough to memorise:

| Where | Hash |
|---|---|
| Every major integer-keyed hash table (64-bit keys) | MurmurHash3 `fmix64` |
| The one 32-bit-keyed hash table | MurmurHash3 `fmix32` |
| Case-insensitive string maps | FNV-1a, with an uppercase→lowercase fold |

This is the disambiguator promised above: the multiply by that large odd constant and the shift of 33 mark a 64-bit-keyed `blz` hash table; the 32-bit constants mark a 32-bit-keyed one; an FNV basis with a per-byte fold marks a case-insensitive string map. The hash function alone tells you which container family you are in. (A 32-bit FNV variant also exists, but only in crash-reporting and anti-cheat machine fingerprinting, never in a general-purpose container; noted only so it is not mistaken for the string-map hash.)

With the hashing settled, the hashed containers divide into the pointer-chained map, its case-insensitive string cousin, the structure-of-arrays map, and the open-addressed table that backs the object manager's GUID index.

## The pointer-chained hash map

The client's default general-purpose map is a separately-chained hash table (Certain), named by the in-house container namespace's chained-hash-map type tag. It is the most-reused map in the client, and its layout is the textbook one: an array of bucket heads, each head pointing at a singly-linked list of nodes, with each node holding a `next` pointer, a key, and a value laid out contiguously after it.

Lookup is exactly what the shape implies: hash the key with `fmix64`, mask to a bucket, and walk that bucket's chain comparing keys. The interesting part is the combined get-or-create path, because it shows the client's standard growth discipline:

```
get_or_create(map, key):
    b = mix64(key) & (map.bucket_count - 1)      # power-of-two mask
    for node in chain(map.buckets[b]):
        if node.key == key:
            return &node.value                    # hit
    node = alloc_node()                           # miss: new node, head-insert it
    node.next = map.buckets[b]                    # head-insert
    map.buckets[b] = node
    node.key = key;  zero(node.value)
    map.count += 1
    if map.load_threshold < (float)map.count / map.bucket_count:
        rehash(map, map.bucket_count * 2)         # double and re-bucket
    return &node.value
```

Three details recur across the whole hashed family. The bucket count is **always a power of two**, so the modulo is a single bitwise `and` rather than a division. Insertion is a **head-insert**: the new node becomes the front of the chain, which is O(1) and does not care how long the chain already is. And growth is **load-factor-triggered doubling**: the map stores a floating-point threshold, and when the average chain length (live count over bucket count) exceeds it, the table doubles its buckets and re-hashes. Removal, where it exists, is the mirror of insertion: find the node in its chain, splice it out by repointing its predecessor's `next`, free it, and decrement the count.

This is the container behind the UI event bus's listener map (the event bus that the UI's whole event system rides on) and behind the standing-data spell-row cache, among others. When a subsystem needs "a map from an integer id to a thing," this is almost always the thing it reaches for.

## The case-insensitive string map (and the FNV exception)

A near-identical chained map, but keyed by a *string* compared case-insensitively, is the home of the FNV exception from the headline. It is the structure behind the frame **attribute map** — the store behind Lua's attribute setter and attribute getter. Because an integer finalizer is the wrong tool for a variable-length key, its hash is FNV-1a-64, with the uppercase-fold applied per byte:

```
hash_ci(s):
    h = FNV_BASIS                                  # 0xcbf29ce484222325
    for each byte b in s (until NUL):
        if 'A' <= b <= 'Z':  b = b + 0x20          # fold to lowercase
        h = (h ^ b) * FNV_PRIME                    # 0x100000001b3
    return h
```

Both sides of every key comparison get the same fold, so `"myAttr"` and `"MYATTR"` land in the same bucket and resolve to one entry — exactly what addon authors rely on when they set and read frame attributes without worrying about case. The map is generic, not attribute-specific: it is simply the client's standard case-insensitive string→value map, and the attribute store is its most visible user.

## The structure-of-arrays hash map

The second hashed map solves the same problem with a cache-conscious twist: it stores **no per-node pointers at all.** Instead of each element carrying a `next` field, the chain links live in a parallel array of indices that runs alongside the element storage. This is a structure-of-arrays layout, and its payoff is that the hot bucket-head array stays small and dense (good for the cache) while the chain bookkeeping sits in its own array that is only touched on a collision.

This is also the one container keyed by 32-bit values, so it is the one that hashes with `fmix32` rather than `fmix64`. The find-or-insert walk looks like this:

```
find_or_insert(t, key):
    b   = mix32(key) & (t.bucket_count - 1)
    idx = t.bucket_head[b]                 # index into storage, or EMPTY
    while idx != EMPTY:
        if t.storage[idx] == key:
            return { slot: &t.storage[idx], is_new: false }
        idx = t.next[idx]                  # chain lives in the parallel array
    idx = alloc_slot(t)                    # append to storage, maybe grow
    t.storage[idx] = key
    t.next[idx]    = t.bucket_head[b]      # head-insert, index-style
    t.bucket_head[b] = idx
    if t.bucket_count < t.element_count:
        rehash(t, t.bucket_count * 2)
    return { slot: &t.storage[idx], is_new: true }
```

The growth mechanics are the same spirit as the pointer-chained map (double and re-insert) but the reallocation is array-shaped: when the packed storage fills, capacity doubles, fresh key and link arrays are allocated through the container's own allocator interface, the old contents are bulk-copied, and the old arrays are freed. A rehash rounds the requested bucket count up to the next power of two, allocates a new head array, and fills it with the empty sentinel: every bucket head and every unused link slot is marked with an all-ones index value, which is the "empty" marker for this family. One caveat travels with this container: its exact in-house name is not settled (Unverified). A candidate appears in the type-tag list but has not been matched to the container itself, so we describe it by its shape, the structure-of-arrays hash map, rather than commit to a name (the boundary is spelled out in *What's open*).

## The open-addressed hash with triangular probing

The third hashing style abandons chaining entirely. An open-addressed table stores its entries inline in one flat array and resolves collisions by probing to a different slot in the same array. The client's version (the registry that backs the UI scripting bridge's object system, among others) is a clean, instructive example, and its probe sequence is the detail worth seeing:

```
lookup(t, key):
    i = mix64(key) & t.mask          # power-of-two table, so mask = size-1
    step = 0
    loop:
        e = t.entries[i]             # 32-byte entries: key, then value
        if e.key == EMPTY:  return NOT_FOUND      # an empty slot ends the search
        if e.key == key:    return &e.value       # hit
        # a tombstone (deleted marker) does NOT end the search — keep probing
        step += 1
        i = (i + step) & t.mask      # TRIANGULAR: +1, then +2, then +3, ...
```

The probe is **triangular**: the offset grows by one each step, so successive probes visit the home slot, then home+1, home+3, home+6, home+10, and so on, the triangular numbers. On a power-of-two-sized table this sequence is guaranteed to visit every slot exactly once before repeating, so a lookup never gets stuck cycling a subset of the table while live entries sit elsewhere. It is a middle ground between pure linear probing (which clusters badly) and double hashing (which costs a second hash), and it needs no extra per-slot state.

The one subtlety that trips up a casual reading is the distinction between the two ways a slot can be "not a live entry." An **empty** slot (one that has never held anything) terminates the search: if the key were present, the chain of probes that placed it would have passed through here, so an empty slot proves absence. A **tombstone** (a slot whose entry was deleted) does *not* terminate the search, because an element probed past this slot before it was vacated might still live further along the sequence. The tombstone is therefore a distinct marker from empty, and the probe loop treats them differently. One further detail rewards attention across the toolkit: there is no single, global tombstone value, since each open-addressed table picks its own. This registry uses an all-ones key as its tombstone; the object manager's GUID table (the worked example below) uses a different sentinel entirely. The marker is a per-table convention, not a shared constant, so reading one open-addressed table's deletion logic tells you nothing certain about the next one's.

## Worked example: the GUID index

The object manager (the structure that answers "give me the object for this GUID" for every player, creature, item, and game object in the world) is the clearest case study of the open-addressed table in service. It is built from two containers stacked. The first stage is an open-addressed table of the kind just described: 32-byte entries, power-of-two sized, triangular probing, its own tombstone convention. What makes it slightly special is the key. A GUID is 128 bits, too wide for the integer finalizer to take directly, so the table folds the two 64-bit halves of the GUID together and runs the `fmix64` finalizer over the combination before masking. Same hash family, same probe sequence, just a 128-bit key reduced to a 64-bit mix first.

That first stage does not store objects. It maps a GUID to an index into a **generational slot-map**, the second stage, a structure covered in full in the sibling chapter, *Ordered and Intrusive Structures*. The division of labour is the point to keep here: the GUID table hashes stable external keys (128-bit GUIDs) down to compact slot indices, and the slot-map makes those indices safe to hand around. The open-addressed hash is the entry door to the whole world model, and it hashes with the same `fmix64` as every other 64-bit table in the client.

## How it connects

The hashed containers are foundational to the rest of the book. The **event bus** that the taint and UI chapters lean on is the pointer-chained hash map; its listener table is where the UI scripting bridge's event registrations live. The **object model** (the thing the health-prediction and combat chapters ultimately read from) enters through the GUID open-addressed table described above, which then feeds the generational slot-map detailed in *Ordered and Intrusive Structures*. The **attribute store** behind Lua's attribute setter and getter is the case-insensitive string map. When those chapters say "a cache keyed by GUID" or "the listener table," this is the machinery they are naming.

The two data-structure chapters are a matched pair: this one owns the hash-function map and the three hashing styles; its sibling owns the ordered tree, the slot-map that the GUID table feeds, the intrusive thread-safe-container family, and the sequence-and-ownership primitives. And the heap tracker that stamps every allocation with its type tag, the mechanism that made this whole inventory recoverable, is its own topic in the memory-lifecycle chapter.

## What's open

The name of the structure-of-arrays hash map is the one thing this chapter cannot settle (Unverified). Its layout, its hash (`fmix32`), and its full find-or-insert/grow/rehash behaviour are settled (Certain), but the exact in-house type name has not been matched to the container; a candidate exists in the type-tag list and no more than that. The chapter describes it by shape for exactly that reason.

The inventory is settled to differing degrees, and the chapter marks which is which. The pointer-chained map, the structure-of-arrays map, the open-addressed registry, and the case-insensitive string map are each established operation-by-operation (Certain). The GUID table's two-stage design (open-addressed hash feeding the slot-map) is drawn from the world-model synthesis treatment rather than re-derived here (Certain). Nothing in the inventory is a guess; the chapter simply keeps the directly-established containers and the cross-referenced one distinct rather than flattening them into one confident voice.

## Design takeaway

**Standardise the primitive, vary the container.** Rather than let every author pick a hash, the client settled on one well-tested finalizer (`fmix64`), used its narrower sibling (`fmix32`) for the one place that needed a 32-bit key, and reserved a genuinely different function (FNV-1a) only for the one case, case-insensitive strings, where the integer mixer simply does not fit. Three hashing styles (chaining, structure-of-arrays chaining, open addressing) choose different collision strategies for different cache and deletion needs, but they draw from the same two-line mixer. Standardising the hashing primitive is what makes the client's hashed subsystems uniform: one mixer to reason about, and a container family you can name from its hash.

The same discipline runs across both data-structure chapters: a single well-chosen container per access need rather than a bespoke structure per problem. Mapping each container in the zoo to the one access pattern it was picked for shows how little overlap there actually is.

```mermaid
flowchart TB
    subgraph NEED1["Need: keyed lookup (find by key, fast)"]
        C1["Pointer-chained hash map: default integer-keyed map; head-insert chains, load-factor doubling"]
        C2["Case-insensitive string map: same chained shape, string keys folded A-Z to a-z (FNV-1a)"]
        C3["Struct-of-arrays hash map: chain links in a parallel index array; cache-dense, 32-bit keys"]
        C4["Open-addressed hash: inline entries, triangular probing; no per-node allocation"]
    end
    subgraph NEED2["Need: ordered iteration (sorted walk, ranges)"]
        C5["Red-black tree: balanced ordered map and set; in-order traversal, per-node erase"]
    end
    subgraph NEED3["Need: stable handle with reuse (safe references)"]
        C6["Generational slot-map: index plus generation; a stale handle fails closed to NULL"]
    end
    subgraph NEED4["Need: intrusive membership (thread together, no node alloc)"]
        C7["Intrusive thread-safe list family: link field lives inside the element at a compile-time offset"]
    end
    subgraph NEED5["Need: append-heavy sequence (grow and iterate)"]
        C8["Grown dynamic vector: pointer, count, capacity; reallocates on growth"]
    end
    NEED1 --- NEED2 --- NEED3 --- NEED4 --- NEED5
```



# Ordered and Intrusive Structures


*When the client needs order, identity, or ownership rather than a hash, it reaches for the same small set of structures everywhere — a real red-black tree, a generational slot-map, an intrusive template family, and two sequence-and-ownership primitives.*

## Why it exists

Not everything a client stores wants a hash. Some collections need their elements kept in sorted order, or iterated as a range. Some need to be threaded together without paying for a separate allocation per element. Some need safe references that survive the thing they point at being destroyed and its memory recycled. The hashed half of the toolkit, covered in the sibling chapter *Hashed Containers*, answers "find me the thing with this key, fast." This chapter covers the rest of the shelf: the ordered container, the slot-map that makes GUIDs safe to hand around, the intrusive `TS*` family, and the sequence-and-ownership primitives every subsystem is built from. Together the two chapters are the memory mini-part's "data structures" pair.

As with the hashed containers, these structures carry their own identity. Each has an in-house type name — a namespaced red-black-tree node type from the in-house container namespace, and a string-keyed thread-safe hash-table type — and those names double as the tags the heap tracker stamps on each allocation. The shape names the container. One of them, though, is ambiguous in a way worth warning about up front, and we start there.

## The ordered container: a real red-black tree

When a subsystem needs its elements kept *in order*, to iterate them sorted or to find ranges, it reaches for the in-house red-black-tree node, one of the most heavily instantiated types in the whole binary.

The honest framing first, because this container is ambiguous by shape. The red-black-tree node is a small node (parent-pointer-with-colour, left child, right child, and key) and nodes of exactly this shape are *sometimes reused by the client as plain intrusive-list elements*, threaded through the left/right pointers without any of the tree machinery ever running on them (Certain). So a node of this shape does not, by itself, imply a tree; a given node is part of a tree only where the code treats it as one.

With that said: the container *is* a genuine, general-purpose red-black tree (Certain), and the complete operation set is present and runs on real, tree-organised instances. The node layout is the classic SGI/STL `_Rb_tree` one: a node colour stored in the low bit of the parent pointer (the pointer itself is aligned, so its bottom bits are free to borrow), and a header node whose links cache the tree's root, its left-most element (so `begin()` is O(1)), and its right-most. Every piece a red-black tree needs is present:

- **Insert** descends the tree as an ordinary binary search tree, comparing the search key against each node's key to go left or right, returns the existing node on an exact match (so keys are unique), and otherwise links a fresh node, updates the cached min/max, bumps the count, and calls the insert-fixup.
- **Insert-fixup** is CLRS `RB-INSERT-FIXUP` to the letter: it does its colour arithmetic in the borrowed low bit of the parent pointer, handles the red-uncle case by recolouring parent, uncle, and grandparent and continuing upward, handles the zig-zag and zig-zig cases with single and double rotations, and force-paints the root black at the end.

```
insert_fixup(node):
    while color(parent(node)) == RED:
        if parent(node) is left_child(grandparent(node)):
            uncle = right_child(grandparent(node))
            if color(uncle) == RED:                 # case 1: recolour, ascend
                paint(parent(node), BLACK)
                paint(uncle, BLACK)
                paint(grandparent(node), RED)
                node = grandparent(node)
            else:
                if node is right_child(parent(node)): # case 2: zig-zag
                    node = parent(node); rotate_left(node)
                paint(parent(node), BLACK)            # case 3: zig-zig
                paint(grandparent(node), RED)
                rotate_right(grandparent(node))
        else:
            ... mirror image, left <-> right ...
    paint(root, BLACK)
```

- **Erase** is the real successor-based delete, not a tombstone fake: for a node with two children it finds the in-order successor, splices the successor into the removed node's position (relinking the successor's parent and children and swapping the colour bits), maintains the cached min and max by walking to the new extremes, decrements the count, and, crucially, runs the double-black fixup *only when the node that was physically removed was black*, which is exactly the condition under which a red-black tree's black-height invariant can break.
- **Erase-fixup** is CLRS `RB-DELETE-FIXUP`, with both symmetric branches present (the repaired node being a left vs. a right child), the red-sibling case that rotates to reduce to a black-sibling case, and the terminal recolour.
- **Traversal** is genuine in-order succession: `increment` goes to the left-most node of the right subtree if there is a right child, and otherwise climbs until it is no longer a right child; `decrement` is the mirror, including the SGI header-node trick that makes `end()--` land on the maximum.

The presence of a real comparator in the descent is the single most telling detail. An intrusive-list reuse of the node would have no notion of "less than"; it would just thread pointers. A three-way key comparison at every step of a descent is something only a tree does, and it is present and type-correct across the instances: an unsigned-64-bit comparison for one specialisation, signed-integer comparisons for others. Three independent instances are real ordered containers (Certain) — a set keyed by `int`, an ordered map keyed by an enum type whose values are nested hash-sets, and a tree embedded as a member inside a larger struct — each doing an ordered descent, an in-order range walk, and per-node erase. So the general claim is safe: this is a real red-black tree, used as the client's ordered map and set. Just remember the caveat for a *specific* node of this shape: it is part of a tree only where the surrounding code runs the tree operations. In use, it backs a combat/aura filter map, the socket poller's registry of sockets, and the combat log's active-filter set.

## The generational slot-map

The sibling chapter's GUID index ends by handing a GUID-to-index mapping to a second stage. That second stage is the **generational slot-map**: the mechanism by which the client makes a bare index safe to hand around as a reference, and a pattern worth knowing in its own right.

A slot-map is a flat array of fixed-size entries, each holding an object pointer and a small validity word. The validity word packs two things: a bit that says whether the slot is occupied, and a *generation* number derived from the GUID that last claimed the slot. Resolving a handle checks the generation in the slot against the generation implied by the GUID:

```
resolve(slotmap, index, guid):
    entry = slotmap[index]
    if not entry.occupied:                 return NULL
    if entry.generation != gen_of(guid):   return NULL   # slot was recycled
    return entry.object
```

The generation check is the whole point. When an object is destroyed and its slot is later handed to a new object, the slot's generation is bumped. A stale handle to the old object still names the right *index*, but its generation no longer matches, so resolution returns NULL instead of a pointer to whatever now occupies the slot. This is how the client gets cheap, safe object references: a handle is just an index plus a generation, resolution is an array index and one comparison, and a dangling reference fails closed rather than returning a wrong object. The GUID table (in *Hashed Containers*) hashes stable external keys down to compact slot indices; the slot-map makes those indices safe to hand around.

## The intrusive container family: `TS*`

Older than the in-house container namespace is a second container library whose types all begin with `TS`. These are **intrusive** containers: instead of allocating a separate node to hold each element, they thread the elements together through a link field that lives *inside* the element type. No node allocation, no indirection; the element *is* the list entry.

The family covers the usual shapes: `TSList` and `TSExplicitList` (intrusive singly-linked lists), `TSFixedArray` and `TSGrowableArray` (fixed and growable arrays), and a thread-safe hash table keyed by either a dword or a string. The signature that gives the family away is a number buried in the template parameters: the **byte offset, known at compile time, of the link field inside the element struct.** Where a normal list allocates a node that points at your object, a `TSExplicitList` points straight at your object and finds the next-pointer at a fixed offset within it:

```
# iterating a TSExplicitList whose link field sits at LINK_OFFSET inside T
node = list.head
while node != NULL:
    use(node)                         # node IS an element of T, not a wrapper
    node = *(node + LINK_OFFSET)      # the offset is the template parameter
```

The thread-safe hash table composes the family with itself: it is a fixed array of buckets, each bucket an intrusive `TS` list, so collisions chain through the elements' own link fields with no separate allocation anywhere. Each element's type name doubles as its heap-tracker allocation tag, so every `TS` type in use is individually identifiable. In use, the family backs the spell/action-bar flyout widget, the name-validation subsystem's string-keyed table, and several of the client's object freelists.

## The sequence and ownership primitives

Two more shapes round out the toolkit without needing much ceremony. The first is the plain growable array, the in-house vector, the ubiquitous `{pointer, count, capacity}` triple that grows by reallocation. Its one client-specific wrinkle is that the top bit of the capacity word is borrowed as an "owns its heap storage" flag, distinguishing a vector that must free its buffer from one borrowing inline or external storage. The `TSGrowableArray` from the older family is its counterpart.

The second is the ownership primitive: an **intrusive reference-counted pointer**. Rather than a separate control block, the reference count lives inside the pointed-to object, and the same machinery underlies the client's type-erased callable wrapper (its control block carries a strong count and a weak count side by side). It is not a container of elements, but it is the recurring way the client expresses shared ownership, and it belongs in any inventory of the pieces every subsystem is built from.

## The pool: the data allocator

One more building block belongs in the inventory of reused structures, though its full mechanism is the subject of its own chapter. The data allocator is not a lookup container at all but an **object pool**, the client's answer to churn, where UI frames and similar objects are created and destroyed constantly and routing every one through the general heap would be both slow and fragmenting. A pool amortises that away: it owns a list of large slabs carved into fixed-size blocks, plus an intrusive LIFO free-list threaded through the currently-free blocks, so acquiring and releasing an object are both O(1) pointer shuffles.

```
acquire(pool):
    if pool.freelist == NULL:
        slab = alloc_slab()                    # carve into fixed blocks,
        thread each block onto pool.freelist   #   thread them all free
    node = pool.freelist                       # LIFO pop
    pool.freelist = node.next
    pool.live += 1
    return node

release(pool, node):
    node.next = pool.freelist                  # LIFO push
    pool.freelist = node
    pool.live -= 1                             # recycled, NOT returned to heap
```

The important property is that release does *not* return memory to the heap; it pushes the block back onto the free-list for immediate reuse, and memory only returns to the system when whole slabs are torn down. The pool appears here only to complete the inventory of reused structures and to connect it to the intrusive free-lists above (the `TS`-based freelists are the same idea built on the older library). Its slab discipline, its relationship to the tagged backing allocator, and the frame lifecycle it serves are walked in full in the allocators-and-object-lifetime chapter; this chapter does not re-walk them.


## How it connects

These structures are foundational to the rest of the book. The **object model** — the thing the health-prediction and combat chapters ultimately read from — resolves every GUID through the generational slot-map described here, fed by the open-addressed GUID table in *Hashed Containers*. When those chapters say "a cache keyed by GUID" or "a cooldown list," the slot-map and the `TS*` lists are the machinery they are naming. The **packet dispatcher**'s spell-cooldown store is a `TSList`, and its component registry is the in-house vector walked linearly.

The two data-structure chapters are a matched pair: the sibling, *Hashed Containers*, owns the hash-function map and the three hashing styles; this one owns the ordered tree, the slot-map that the GUID table feeds, the intrusive `TS*` family, and the sequence-and-ownership primitives. The memory story then connects downward: the pool (the data allocator) and the slab/free-list discipline are the subject of the allocators-and-object-lifetime chapter, and the heap tracker that stamps every allocation with its type tag, the mechanism that made this whole inventory recoverable, is its own topic in the memory-lifecycle chapter.

## What's open

The toolkit inventory in this chapter is settled to differing depths, and the chapter marks which is which. The red-black tree's full operation set is established in detail (Certain), the most exhaustively of the set, precisely because it is the one with a known false-positive trap (the node that is secretly a list element). The slot-map, the `TS*` family, the pool, and the reference-counted pointer are drawn from the frontier treatments that established them rather than re-derived here (Certain). Nothing in the inventory is a guess; the chapter simply keeps the directly-established rb-tree and the cross-referenced structures distinct rather than flattening them into one voice.

The one caveat worth re-stating at the close is the red-black tree's: a node of the in-house red-black-tree shape does not, on its own, imply a tree, because the same node shape is reused as a plain intrusive-list element. The general claim (that this is a real red-black tree used as the client's ordered map and set) is safe (Certain), on three independent instances. But a *specific* node of this shape is part of a tree only where the surrounding code runs the tree operations.

## Design takeaway

**One shelf, many labels.** A large system does not need, and this one very deliberately does not have, a bespoke data structure per problem. It has a handful of well-chosen general containers, instantiated against whatever element type a subsystem needs, and it leans on the compiler's type information so that each instantiation is still identifiable. The ordered tree, the slot-map, the intrusive family, and the ownership primitives are the non-hashed half of that shelf; the hashed half lives next door. A toolkit this small is one a reader can carry whole, and carrying it whole is what makes everything built on top of it legible.



# Caching and Residency


*The client keeps its static game data — the thousands of tables that describe every spell, item, and creature — in memory the whole session. This chapter is about how those tables get resident and whether anything ever takes them back out.*

## Why it exists

The client ships with an enormous body of *standing data*: the numbers and strings that define the game world rather than any particular moment in it. How much a spell costs, what an item's icon is, which faction a creature belongs to, the display name of a zone — none of this changes as you play, and all of it has to be on hand the instant the game asks. This data lives in a family of column-oriented table files, the standing data tables, and there are on the order of a hundred such tables, some of them very large.

The client could treat these like a database on disk and read rows on demand. It does not, and the reason is latency, not footprint: a spell tooltip, a unit frame, a combat-log line all need their backing rows *now*, synchronously, in the middle of a frame, and a disk seek per lookup would be ruinous. So the client's bias is strongly toward keeping standing data resident: loaded once, held in RAM, read directly. The interesting questions are therefore not "does it cache" (it does, aggressively) but two sharper ones: *how much* does it pull in up front, and once something is resident, does the client ever give the memory back? The answer to the second question is the one most worth getting right, because it is the opposite of what the design's surface suggests.

## The mechanism

There are two layers of caching stacked here, and it helps to keep them separate. The lower layer is the table itself: the resident image of a standing-data file, managed by the standing-data base class. The upper layer is a per-table *row cache*: a small hash map that remembers rows already looked up by id, so a repeat lookup skips the table's indexing math. We'll take the upper layer first because it is simpler, then the table, then the question of eviction.

### The row cache: grow-only, by construction

When the client looks up a row by a numeric key (the canonical example is a spell id) it goes through a generic, table-agnostic row cache. This is an ordinary open-chained hash map: hash the id, mask into a bucket, walk the chain, and on a hit return the cached payload. On a miss it fills the entry from the table proper and inserts a new node.

What matters for residency is what this map does *not* do. Each node is a bare `{ next, key, payload }` triple. There is no LRU link, no last-access timestamp, no reference count, nothing that would let the map reason about which entries are stale. Insertion bumps a count, and when the load factor crosses its threshold the map rehashes into a bucket array twice the size:

```
insert(id, row):
    node = alloc_node()                  # {next, key, payload}
    link node into bucket[hash(id) & mask]
    if ++count / num_buckets >= load_factor:   # load_factor == 1.0
        rehash(num_buckets * 2)          # bigger array, re-bucket every node

rehash(new_size):
    new = alloc_buckets(max(new_size, count / load_factor))
    move every node across             # nodes themselves are never freed
    free(old_bucket_array)             # only the old *array* is released
```

The rehash recomputes its size from the *current occupancy* and never drops below it, and the only thing it ever frees is the old bucket array, never a node. So the row cache is **grow-only**. Once a spell id has been looked up, its entry stays cached for the life of the table. There is no cap and no reclamation at this layer; it is a pure accelerator that only ever gets larger.

That is a deliberate and defensible choice for standing data. The set of distinct spell ids a session actually touches is bounded and not enormous, access is read-heavy, and the cost of a stale-but-harmless entry is a few dozen bytes. Spending complexity on an eviction policy for a cache that is only ever read would buy nothing.

### The table: whole-file eager load, with encrypted sections deferred

Underneath the row cache sits the table itself. Each standing-data table is a standing-data-base-class instance, a per-table singleton, one constructed for each of the roughly hundred tables at startup, and its loader is where the residency model is actually decided.

The load routine parses the file header and then does the thing that defines the whole model: it allocates the **entire record region up front**, one contiguous resident buffer sized for every record the table holds, before reading any row data into it. This is not a lazy, page-in-on-touch arrangement. The table commits its full record footprint as soon as it loads.

```
load_table(file):
    header   = read_header(file)
    sections = read_section_headers(file)
    records  = alloc(record_size * record_count + string_block)   # whole region, up front
    for each section in sections:
        if tact_key_available(section.key):
            read_section_blocks_into(records)      # stream this section's bytes in now
        else:
            register_deferred_callback(section.key, table_id)   # wait for the key
    validate_consumed_bytes()
    finalize_indexes()
```

There is exactly one lazy dimension, and it pays to be precise about what *kind* of laziness it is, because it is easy to mistake for demand paging. Some sections of some tables are TACT-encrypted, gated behind a content key that may not have arrived yet (keys stream down from the CDN on their own schedule). When the loader reaches a section whose key is not yet available, it does not read that section; it registers a deferred callback and moves on, leaving that slice of the record region non-resident until the key shows up and the section can be streamed in.

The distinction that matters: this is **content-availability deferral, not memory-pressure paging.** The table is not holding a section back because memory is tight or because nothing has asked for those rows yet. It is holding it back because it is *not yet allowed to decrypt it*. Every section the client has the key for is read in eagerly at load time. Nothing in the loader says "load only the rows the UI touches"; the only reason a resident buffer has a hole in it is a missing key, and that hole fills itself the moment the key arrives. The resident form and the decompressed form are the same buffer: sections are decoded straight into the record region, and every column read pulls bitfields out of that one resident block. There is no separate decompressed-section cache with its own policy.

### Eviction: armed on every table, against the surface reading

Now the question whose answer inverts the surface reading. Does a resident record ever get evicted?

The answer is **yes, and in fact every record is unconditionally evictable (Certain).** This needs to be stated carefully, because the mechanism's surface invites the opposite conclusion, and seeing why is instructive.

The engine carries a per-record eviction pass: a loop that walks a worklist of record ids and, for each one, decides whether to free that record. The decision hangs on a single virtual call. For each candidate record the loop fetches a function pointer from the table's vtable and calls it: a predicate whose question is *"is this record pinned?"*, meaning *is it protected from eviction*. Then it branches on the answer:

```
evict_pass(table):
    for id in table.worklist:
        record = container.lookup(id)
        if record is null or record is the not-found sentinel:
            continue
        pinned = table.vtable.is_pinned(record)     # the +slot predicate
        if pinned == 0:                             # NOT pinned  ->  free it
            container.set_record_ptr(id, NULL)      # unlink from the id->record index
            table.vtable.post_erase(record)         # engine then decrefs/frees the bytes
        else:                                       # pinned      ->  refuse
            dump_table_if_debug()
            assert_fail("Failed to evict record. CacheSize = %zu, Table: %s")
```

Everything turns on the polarity of that predicate, and it is the one claim in this chapter most easily stated backwards, so here it is stated directly against the branch. The predicate returns **0 to mean "not pinned,"** and the loop's branch is *jump-if-zero to the free path* (Certain). A record that the predicate calls not-pinned (return 0) is unlinked from the id→record index and its bytes are reclaimed by the engine. A record it calls pinned (return nonzero) is *not* freed — instead the loop falls through to a failure assert, the one whose format string reads "Failed to evict record. CacheSize = %zu." In other words, the nonzero answer is the error case: a record that refuses eviction while the cache is trying to reclaim its slot.

Here is the twist. That "is this record pinned?" predicate is a vtable slot, so in principle each table could install its own. None do. Across every one of the **1,120** standing-data table and reader vtables, the slot holds one and the same shared stub, and that stub is literally `return 0` (Certain). It does nothing but answer "not pinned" to every record on every table.

Read that together with the branch polarity and the conclusion is the exact inverse of the tempting one. A no-op `return 0` stub is not eviction switched *off*; it is eviction with the brakes *removed*. Because the predicate always answers "not pinned," the loop always takes the free path and **never** reaches the pinned-record assert. The stub does not disable the evictor; it is what makes every record freely evictable. To read a no-op stub as "the standing data tables never evict" is to invert the branch: it treats `return 0` as "don't evict" when the loop reads it as "nothing is protected, go ahead."

And the free path really frees. Unlinking the record from the id→record index is only half of it; the index entry is upserted to NULL so future lookups miss. The engine's own code, not a per-table virtual, then does the actual reclamation: the record's allocation is dereferenced through the heap allocator and a global live-record count is atomically decremented. This is why the per-table hooks around eviction are all un-overridden stubs. The *mechanism* lives in the engine; the per-table vtable slots (the pinned predicate, the unload-one-record hook, the post-erase hook) are customization points that the tables simply decline to customize. They are there so that a table *could* pin a record or do bespoke cleanup; none does.

### What drives the pass — the honest gap

So eviction exists, is wired on every table, and frees memory when it runs (Certain). The piece that is *not* established is what makes it run (Unverified). The worklist the pass consumes has to be populated by something, and the pass itself has to be invoked by something, and both of those sites are out of this chapter's reach. The failure assert mentions `CacheSize`, which strongly implies the whole machine is bounded by a per-table resident-size cap and that overflowing the cap is what arms the pass (Likely). That is the natural reading. But the cap's value, the field it compares against, and the trigger that fills the worklist are all undetermined, so the chapter states the *shape* (a size-bounded cache with a working evictor) without claiming the firing condition.

One more thing is deliberately not claimed: an access ordering. The worklist is id-sorted, not access-ordered. The only recency signal anywhere near this path is a hit counter bumped on each lookup, which is not wired into eviction. So this is not an LRU. It is a reclaimer that, when something arms it, will free any record that isn't pinned, and nothing is ever pinned.

## Worked example: a spell row, from cold lookup to resident

Follow one lookup through both layers to make the layering concrete. The combat log needs the data for a spell it has never seen this session.

1. **Row-cache miss.** The lookup hashes the spell id into the generic row cache and walks the bucket chain. Nothing there: a cold miss. The cache calls its fill helper.

2. **The table answers.** The fill reads the row out of the resident standing-data image for the relevant table. The record is already in memory: the table was eager-loaded at startup, its full record region allocated up front, and unless this particular row lived in a TACT-encrypted section whose key is still outstanding, its bytes have been resident since load. The column values are read bitfield-wise straight out of that resident buffer.

3. **The row cache remembers it.** The fill inserts a `{ next, id, payload }` node into the row cache and bumps the count; if that tips the load factor, the map rehashes to a larger bucket array. From now on this spell id is a hash-chain walk away, no table indexing needed.

4. **It stays.** Nothing in this path will ever remove that cache node; the row cache is grow-only. The underlying table record *could* be evicted by the per-record pass (it is not pinned; nothing is), which would null its slot in the table's id→record index and free its bytes. If that happened and the row were needed again, the next lookup would be a cache hit at the row-cache layer but would find a hole underneath: an untraced boundary (Unverified), because the trigger that would cause it has not been observed firing.

That final caveat is the whole residency story in miniature: the data is kept resident by overwhelming default, an evictor exists and is capable of taking it back, and the circumstances under which it actually does so are the open question.

## How it connects

This subsystem sits directly beneath the parts of the client that read standing data, which is nearly all of them. The spell and combat subsystems that the **Packet Dispatcher** chapter followed, the ones whose handlers write cooldown nodes and predicted-health values, reach into these same standing data tables for the descriptive data behind an id: a packet tells the client *this spell, this amount*, and the table says what that spell *is*. The row cache is the fast path they hit on every repeat lookup.

Upstream of the resident image is the TACT key provider, the CDN-content layer that decides when an encrypted section may be decrypted. That provider is what the loader's deferred-section callbacks are waiting on; it is the reason a freshly loaded table can have a legitimate hole in its record region. It is a content-gating mechanism, not a memory manager, and conflating the two is exactly the trap this chapter's eviction section was written to avoid.

What this chapter does *not* connect to is the client's object model: the live, per-frame state of units and game objects. That data has its own residency story (it is created and destroyed with the entities it describes) and its own update path. Standing data and live object state are different machines; this chapter is only the former.

## What's open

The eviction trigger is the one piece this chapter cannot establish; three boundaries bound the gap.

**The eviction trigger is undetermined (Unverified).** The per-record evict pass exists, frees, and treats every record as evictable (Certain). What is *not* established is what populates its worklist and what invokes it. The `CacheSize` in the failure assert makes a size-bounded cap the strongly-indicated driver (Likely), but "strongly indicated" is not "settled," and the chapter stops there.

**No eviction is linked to memory pressure specifically (Unverified).** The client has a system-memory reporting module with the usual high-load and low-page-file strings, but it has no traced edge into the standing-data engine. So while a size cap is plausible, a link from *process* memory pressure to standing-data eviction is not established. The honest statement is: there is an evictor, and there is a likely per-table size budget behind it (Likely); there is no established line from the OS-level memory watermark to this code.

**The whole-table unload path's non-shutdown triggers are only partly mapped (Likely).** Separately from the per-record pass, a coarse whole-table unload exists; it frees the entire resident image and clears the loaded flag. Its settled triggers are parse failure at load time and teardown at shutdown (Certain); it is also reached from a handful of call sites that look like hotfix-reload or table-reset paths, but those are not pinned to a clean trigger. Whole-table unload is a reload/shutdown mechanism, not a demand-driven evictor, and the exact set of non-shutdown reasons it fires is left open (Unverified).

## Design takeaway

**Eager residency, with a present-but-idle reclaimer.** For data that is read constantly and almost never changes, the client's instinct is to pay the memory once and never think about it again: allocate the whole table up front, cache rows grow-only on top, and let the only "laziness" be the one thing genuinely outside its control, a decryption key that hasn't arrived. The reclamation machinery is built and fully wired, but every table declines to protect any record from it, so it sits armed and idle, waiting on a trigger that the standing-data workload rarely if ever pulls.

There is a design point worth carrying away from the pinned-record stub. A no-op predicate hardwired to "no" does not mean the feature is off — which way such a stub tilts a system depends entirely on the branch that consumes it. Here, "no" means *nothing is protected*, so the reclaimer is free to take anything, the opposite of what a stub returning zero might suggest at a glance. The standing data tables do not refuse eviction; they refuse to pin, which means they will evict anything the moment something asks.



---

# Part VI — The UI & Scripting Runtime

*The frame tree, the Lua bridge, and the path from a click to a native command.*



# The UI as a Tree


*Every visible thing in the interface is a frame, and every frame is a node in one big tree; this chapter is about how that tree is wired and how the engine reads one frame off another.*

## Why it exists

The interface is not a flat collection of windows. A unit frame contains a health bar, which contains a text label; an action bar contains buttons, each of which contains an icon, a cooldown swipe, and a hotkey string. Close a window and everything inside it disappears with it. Move it and its contents move too. That nesting is not a convenience bolted on top; it is the organizing structure of the whole UI, and the client represents it the obvious way: as a tree of objects, each knowing its parent and its children.

The node type is **the base UI frame**. It is the base widget (the thing a button, a texture-holding frame, a scroll child, or a bare container all are underneath) and the tree is built entirely out of these nodes and their subclasses. A handful of fields on each node encode everything the layout and event machinery needs: who my parent is, who my children are, how I stack against my siblings, whether I am currently shown, and what I am called. Get those five relationships right and you can walk the entire interface, lay it out, route input through it, and show or hide whole branches at once.

This is a chapter about structure, not behavior. It answers a narrow, concrete question — *given a pointer to one frame, how does the engine find everything related to it?* — and the answer turns out to be a small, tidy set of fields.

There is one design subtlety worth stating up front. The Lua-facing getters (like `GetParent` and `GetName`) do not read these fields inline; they are thin shells that dispatch through the frame's vtable or defer to the engine's own layout and teardown routines, which touch the frame fields directly. The fields themselves — all six relationships below — are definite (Certain). Where a field's finer semantics are inferred rather than settled, this chapter says so.

## The mechanism

### The node and how it was identified

The base UI frame begins, like any polymorphic C++ object, with a vtable pointer at its very start, and that vtable is the anchor for the whole class. There is no standard compiler-generated runtime-type record for the class; instead of the usual MSVC type descriptor sitting just before the vtable, the client uses its own string-based type-naming system. The constructor does what every C++ constructor does: it loads the address of the class vtable and stores it into the object's first field, giving the concrete base-UI-frame vtable (Certain). It then initializes the attribute-map field at a known landmark offset, and that landmark fixes the object's identity as the base UI frame, not some sibling class with a similar shape.

That vtable is not just an identity anchor; it is also where two of the tree accessors live, as we will see. The object itself is a little over half a kilobyte (Certain) — one of its own virtual methods reports exactly this size — which bounds the field offsets below to one object.

### Parent and children

The tree is doubly linked: each frame points up to its parent, and each parent holds a list of its children.

The **parent pointer** is a single field holding the address of the containing frame, or null at the root. It is read all over the engine — anywhere code needs to climb toward the root, it dereferences this field and repeats. A layout-invalidation routine, for instance, walks straight up the parent chain marking each ancestor until it runs out of parents, which is exactly the "climb to the root" idiom you would write by hand:

```
invalidate_up(frame):
    node = frame
    while node is not null:
        mark_dirty(node)
        node = node.parent        # the parent pointer
```

The **child list** is the other direction, and it is not a dynamic array but an **intrusive circular doubly-linked list**. The parent holds a list header (a sentinel); each child carries its own list node *embedded inside the child object itself*, at a fixed offset within the child. So the list does not own separate node allocations pointing at children; the children *are* the nodes. To walk a frame's children you start at the parent's header and follow next-pointers until you return to the header, and from each node you recover the child object by subtracting the known offset of the embedded node from the node's address:

```
for_each_child(parent):
    head = parent.child_list_header
    node = head.next
    while node is not head:              # circular: stop when we loop back
        child = node - CHILD_NODE_OFFSET # embedded node -> owning child
        visit(child)
        node = node.next
```

This is a deliberate design choice with real consequences. An intrusive list means adding or removing a child is a pointer splice with no allocation (a frame can be reparented or destroyed without touching a growable array) and it means a child always knows how to detach itself, because it carries its own link. The cost is the small arithmetic dance of converting between "the node" and "the frame that contains it," which the engine does consistently at every walk site. The child-counting path, the child-iterating path, and the recursive routines that propagate strata and visibility down into children all do exactly this, agreeing on the same list header and the same embedded-node offset; this is one of the most solidly established fields of the set (Certain).

### Strata and frame level: the two-key stacking order

When frames overlap, something has to decide which draws on top. The client answers with a **two-level ordering**, and both keys live on the frame.

The coarse key is the **strata**, a small enumerated band (the familiar background / low / medium / high / dialog / tooltip tiers). Strata is stored as a bitfield packed into a larger flags word on the frame; the engine masks out the relevant bits to read it and masks them back in to set it. Everything in a higher strata draws over everything in a lower one, regardless of anything else: a tooltip is always above the world frame beneath it.

The fine key, *within* a strata, is the **frame level**, a numeric z-order. This is where the tree structure and the stacking order meet: a child's frame level is derived from its parent's. A teardown-and-reset routine that re-establishes a frame's place in the world reads the parent's frame level and sets the child's to one greater, so that by construction a child sits just above its parent in the same strata:

```
reparent(child, parent):
    child.strata      = parent.strata          # inherit the band
    child.frame_level = parent.frame_level + 1  # one above the parent
```

So drawing order is resolved in two comparisons: first by strata band, then, for frames sharing a band, by frame level. The strata field's bit layout and the frame-level field are both definite (Certain): the Lua-facing getter and the internal layout worker agree exactly on where the bits sit. One neighbouring bit in the same flags word appears to mark a "top-level" frame, and a nearby field looks like a cached top-level anchor pointer used when the parent chain ends, but those two are each a single-site observation (Likely) rather than settled; this chapter does not lean on them.

### Shown versus visible

A frame carries two related booleans, packed as adjacent bits in a single flags dword, and the distinction between them is a classic source of UI confusion, so it is worth getting exactly right.

**Shown** is the frame's own local state: has `Show` been called on this frame and not a matching `Hide`. It is a property of the frame in isolation. **Visible** is the effective, inherited answer: is this frame *actually on screen*, which is true only if the frame is shown *and* its parent is visible *and* its parent's parent, all the way up. Hide a top-level window and every descendant becomes invisible without any of their own shown-bits changing — they are still "shown," they are simply no longer visible because an ancestor is hidden.

```
is_visible(frame):
    node = frame
    while node is not null:
        if not node.shown:        # local show-bit, low bit of the flags dword
            return false
        node = node.parent
    return true                   # shown all the way up -> on screen
```

Both bits live in the same flags dword (the show-bit as the low bit, the visible-bit as the next one up), definite across three accessors (Certain): the `IsShown` getter reads the first bit, the `IsVisible` getter reads the second, and a teardown routine clears the show-bit directly. The client caches the effective-visible result rather than recomputing the full parent walk every time it is needed; the cached byte appears in the teardown routine, though its exact recomputation rule is a single-site observation (Likely).

### The name, found through the vtable

Every frame can have a name: the string an addon passes to the frame-creation call, the handle by which `_G["MyAddonButton"]` finds it again. The name reaches its field by a different route than the other relationships, and that route is itself a design detail worth seeing.

The Lua-facing `GetName` does not read a name field inline. Instead it makes a **virtual call**: it loads the frame's vtable and calls a fixed slot, pushing whatever that returns as the Lua string. So the name is not fetched by a hard-coded field read in the getter; it is fetched through the frame's own vtable (Certain):

```
GetName(frame):
    return frame.vtable[NAME_SLOT](frame)   # virtual dispatch, not an inline field read
```

So the name offset lives in the *implementation* behind the slot, not in the getter: the getter only knows the slot. The function in that slot is two instructions long, loading a pointer from a fixed offset on the frame and returning it. That offset is the name field: a nullable pointer to the name string, sitting early in the object (Certain).

This implementation is not unique to the base UI frame. The same tiny function sits in that same vtable slot across dozens of the client's frame and widget vtables; it is a base-class accessor inherited unchanged by the whole frame hierarchy, which is why every kind of frame answers `GetName` the same way (Certain). Two callers use it as the name getter: the Lua wrapper that pushes its result, and an error-reporting helper that calls the same slot to label a frame and falls back to the type-name slot when the name pointer is null. A set-name routine stores a string buffer into the very same offset the getter reads, so read side and write side agree on the field (Certain). What is *not* chased is whether the pointed-at storage is a plain C-string or a small interned record; that is past the question "where is the name," and is left open (Unverified).

The parent getter, incidentally, works the same way (it is also a virtual call through the vtable rather than an inline read), and the implementation in its slot is the same two-instruction shape, loading the parent pointer from its offset and returning it. The parent slot's implementation reads exactly the offset the layout routines use for the parent field — a clean cross-check that the vtable and the field offsets line up (Certain).

## Worked example: walking from a button to its window

Put the fields together and a concrete question answers itself. Suppose an addon holds a button deep inside a frame, say an action-bar button, and the engine needs to answer "is this button actually on screen, and where does it stack?"

Start with the pointer to the button. To decide **visibility**, the engine reads the button's show-bit; if set, it follows the parent pointer to the button's bar, checks that frame's show-bit, follows *its* parent up through the action-bar container to the top-level window, checking the show-bit at each hop. If every frame in that chain is shown, the button is visible; the first hidden ancestor anywhere on the way up makes it invisible, which is why hiding the top-level window instantly hides the button without touching the button's own state.

To decide **stacking**, the engine reads the button's strata band first — buttons usually sit in a middle band — and, among everything in that band, orders by frame level. The button's frame level is one above its bar's, which is one above the container's, so the natural "children draw over parents" result falls straight out of the `parent.frame_level + 1` rule without any extra bookkeeping.

To **name** the button for an error message or a lookup, the engine makes the virtual `GetName` call, which reads the name pointer off the button; if the button was created anonymously the pointer is null and the caller falls back to the frame's type name. And to find all of the button's own children — its icon, its cooldown swipe, its hotkey label — the engine walks the button's child list, converting each embedded node back to its owning child frame.

Every one of those reads is a field this chapter has named. The walk is not hypothetical: the parent-climb, the child-list traversal, and the frame-level-plus-one rule are each how the engine's own routines work (Certain).

Drawn out, that same button-in-a-bar example is just a slice of the one big tree, each edge a parent-to-child link and each leaf a node that scripts and events can attach to:

```mermaid
flowchart TD
    root["Root (top) frame"]
    win["Main UI window (top-level, hidden hides the branch)"]
    bar["Action bar (container frame)"]
    btn1["Action button 1"]
    btn2["Action button 2"]
    icon["Icon (texture region)"]
    cd["Cooldown swipe (child frame)"]
    hotkey["Hotkey label (text region)"]
    onclick["OnClick script attached to this node"]
    onevent["OnEvent handler attached to this node"]

    root --> win
    win --> bar
    bar --> btn1
    bar --> btn2
    btn1 --> icon
    btn1 --> cd
    btn1 --> hotkey
    btn1 -.->|"script"| onclick
    btn1 -.->|"event"| onevent
```

## How it connects

The tree is the skeleton the rest of the interface hangs on, so it borders several of its neighbours directly.

**The attribute map** lives on the same base-UI-frame object, at its own field, and is where a frame's named key/value attributes are stored — the mechanism addons use to attach data and, importantly, the path the security system watches. That map and the taint discipline around it belong to the chapters on the guard; here it is enough to note that the attribute map is a field on the same node whose tree links this chapter mapped, and that locating it was one of the two original landmarks (vtable and attribute map) that anchored the whole layout.

**Scripts and events** attach to frames but are not stored inline on them. The handlers a frame responds to live in a separate global table keyed by the frame pointer, not in a field on the frame, which is a natural place to guess wrong. The tree gives event routing its shape (an event can bubble along parent links, and whole branches can be enabled or disabled together), but the handler storage itself is a side table, covered where scripting is covered.

**The Lua binding layer** is the public face of everything here. `GetParent`, `GetChildren`, `GetFrameLevel`, `GetFrameStrata`, `IsShown`, `IsVisible`, `GetName` — the methods addon authors actually call — are thin wrappers that each run a userdata type-check to turn a Lua handle into a validated C++ frame pointer and then read one of the fields this chapter described. The binding layer is how the tree is exposed to scripts; the fields are what it exposes.

## What's open

The structure is solid, but the honest boundaries are worth naming.

**Field semantics past the settled offsets.** The five tree relationships and the name field are definite (Certain): parent, child list, strata, frame level, shown/visible, name. Two adjacent details are *not*: a "top-level" marker bit in the strata flags word and a cached top-level anchor pointer are each a single-site observation (Likely). Likewise the exact rule by which the client recomputes and caches the effective-visible byte is a single-site observation (Likely), not a settled mechanism. This chapter has used those only as asides and leaned on none of them.

**The full object is far from fully mapped.** The base UI frame is a little over half a kilobyte, and this chapter accounts for a handful of fields in it — the tree links, the two flags words, the name pointer, and the attribute map. The large majority of the object (positioning rectangles, anchors, backdrop and texture state, script bookkeeping, the embedded sub-object vtables the constructor installs) is an implementation detail beyond this discussion. What is claimed is the *tree*, not the whole widget.

**The name's backing storage.** The name field is a nullable pointer read by `GetName` and written by a set-name routine (Certain). Whether it points at a plain string or at an interned record with more structure behind it is out of scope for "how is the tree wired" and is left open (Unverified).

None of these gaps touches the chapter's claim. The question posed at the top — given one frame, how does the engine reach everything structurally related to it — is answered field by field.

## Design takeaway

**Structure as a few fields, read uniformly.** The entire interface tree is just five relationships per node — a parent pointer, an intrusive child list, a strata band, a frame level, and a pair of show bits — plus a name reached through a shared base-class accessor. There is no separate scene-graph object, no central registry of the hierarchy; the tree *is* the fields on the nodes, and the engine reconstructs any relationship it needs by reading them and walking. The intrusive list in particular is the quiet workhorse: by making each child carry its own link, the client gets allocation-free reparenting and self-detaching nodes, at the cost of a little pointer arithmetic it pays consistently everywhere it walks. It is a lean, conventional design, and its leanness is exactly what makes the whole tree reducible to a handful of fields and a few walking idioms.



# Attributes and the Metatable Bridge


*A frame's attributes are a small key-value store living on the frame itself; the metatable bridge is what turns an addon's call to the attribute setter — setting the attribute `"type"` to `"spell"` on a frame — into a native store, a fired handler, and, quietly, a taint stamp recording who set it.*

## Why it exists

The interface is built from frames, and frames need a place to hang arbitrary, addon-defined state. An action button has to remember which spell it casts; a unit frame has to remember which unit it watches; a custom bar has to remember whatever its author decided it should remember. None of this is a fixed, named field the client could have compiled in ahead of time, because the client does not know what addons will want to store. What it offers instead is a generic bag of named values bolted onto every frame: **attributes**. An addon calls the attribute setter with a name and a value and reads it back with the matching attribute getter, and the client keeps the pair for as long as the frame lives.

That much is an ordinary feature; every UI toolkit has a way to stash custom properties on a widget. What makes attributes worth a chapter is the two things the client does *around* the store, neither of which an addon author can see from Lua. First, setting an attribute can fire a script handler, the attribute-changed script, so that other code (the frame's own secure logic, or another addon) can react to the change. Second, and more consequentially, the store records *who did the setting*. Every attribute value carries, alongside it, a mark identifying the execution context that wrote it. That mark is the same taint provenance the guard chapters describe, and attributes are one of the three places in the client where it is written down. The attribute system is therefore not just storage; it is a bridge between untrusted Lua and the native, taint-aware machinery underneath, which is exactly why the secure action buttons that cast your spells are driven through attributes and not through ordinary Lua variables.

## The mechanism

### The bridge: a native method table, not a Lua table

When an addon calls the attribute setter on a frame, nothing about that call is implemented in Lua. Frames expose their methods through a native **method-registration table**: a flat array of `{name, handler}` pairs in the client's read-only data, where each name is a method string naming the method and each handler is a native C function. The entry for the attribute setter points at one function; the entry for the handler-suppressing attribute setter points at another, a few bytes further on. The metatable an addon sees on a frame is a thin veneer: method lookup resolves the name through this table and calls straight into native code. There is no Lua-level attribute table that a script could reach in and corrupt; the whole store lives on the native side, behind the method call.

The existence of a handler-suppressing variant sitting right next to the ordinary attribute setter is itself a tell. Two entry points, almost the same name, differing in one word: the ordinary path fires the attribute-changed script, and the handler-suppressing path deliberately skips it. As we will see, the two are the *same body* with a single flag flipped.

### One body, a flag, and a map

The method-registration entry for the attribute setter points at a short wrapper around a single internal routine, and that routine is the entire attribute-setting mechanism (Certain). The wrapper's first act is to call it; everything the setter does, the called routine does. The two entry points — ordinary and handler-suppressing — share this one body.

The body takes two things that matter: the Lua state (through which it reaches the arguments: the frame, the attribute name, the value) and a single flag, the *suppress-handler* selector. The ordinary attribute setter calls it with that flag clear; the handler-suppressing variant calls the identical body with the flag set. Everything the body does is the same up to one branch near the end.

Here is the shape of it, with the Lua-stack bookkeeping stripped away:

```
set_attribute(L, suppress_handler):
    frame = resolve_frame_arg(L)          # arg 1, type-checked via the frame vtable
    enter_conditional_taint_mode(L)        # taint mode 1 for this call frame

    if current_context_is_tainted(L, name_arg):
        raise("attempted use a secret 'name' for an attribute")

    name  = tolstring(L, 2)                 # the attribute key
    slot  = attr_map_find_or_insert(frame.attribute_map, name)   # the frame's attribute map
    owner = current_execution_owner(L)      # who is running right now
    key   = store_value_with_taint(L, value_arg, owner)          # value + provenance

    slot.taint_owner    = owner             # node field: who set this
    slot.registry_key   = key               # node field: the stored value's handle

    if suppress_handler:                    # the handler-suppressing setter stops here
        return
    fire_on_attribute_changed(frame, name, key)
```

Two features of this deserve unpacking: the map the value goes into, and the owner that gets stamped onto it.

### The attribute map: a case-insensitive FNV-1a hash

The attribute store is not a Lua table and not a flat list. It is a **chained hash-map embedded in the frame object**: a field on the frame, at a fixed offset, holding a bucket array and a count (Certain). Attribute lookups and inserts go through a single reusable find-or-insert routine that the client uses for this map (and for others like it; the hasher itself is generic, not attribute-specific).

The hash is **FNV-1a**, and it is **case-insensitive** (Certain). The case-insensitivity is a real, observable behavior: setting the attribute `"Type"` and setting the attribute `"type"` address the *same* slot. The hashing loop folds every ASCII `A`–`Z` down to lowercase before mixing it in, and the per-node key comparison folds the same way, so case never distinguishes two attribute names.

The hash is the standard 64-bit FNV-1a, small enough to show whole, case-folding included:

```
FNV_BASIS = 0xcbf29ce484222325
FNV_PRIME = 0x00000100000001b3

hash(name):
    h = FNV_BASIS
    for byte b in name:
        if 'A' <= b <= 'Z':      # fold to lowercase
            b = b + 0x20
        h = (h XOR b) * FNV_PRIME     # 1a: XOR the byte in, THEN multiply
    return h

bucket = hash(name) & (bucket_count - 1)    # power-of-two mask, not modulo
```

The `& (bucket_count - 1)` mask is the usual power-of-two-table shortcut for `hash % bucket_count`; it implies the bucket array is always a power of two in size. Collisions chain: each bucket is the head of a linked list of nodes, and find-or-insert walks the chain comparing keys case-insensitively, returning the existing node if the name is already present or splicing a fresh one onto the end if it is not. The returned node is where the two taint fields — the owner and the value's registry key — get written.

There is nothing exotic about choosing FNV-1a here. It is cheap, it has no setup cost, and attribute names are short strings. A non-cryptographic hash with good byte-level dispersion is exactly the right tool, and the case-folding spares addon authors from having to remember whether an attribute was `"Type"` or `"type"`.

### The taint stamp: the third pointer site

This is the part that makes attributes a protected-interface mechanism rather than a scratchpad. Before the store, the body switches the current call into **conditional taint mode** (mode 1 of the three enforcement modes the guard chapters lay out) and asks the taint machinery a question first: *is the current execution context tainted with respect to the name argument?* If an addon tries to set an attribute under a *secret* name, the body refuses outright, raising the error `attempted use a secret 'name' for an attribute`. A tainted name is not allowed to address the attribute store at all.

If the name passes, the value is stored, and the store is stamped. Each attribute node carries two extra fields beyond its key: a handle to the stored value, and the **taint owner**, a pointer identifying the execution context that was running at the moment of the set. That pointer is the client's currently-executing-addon context global, the single global the client uses everywhere to answer "whose code is running right now," null when the engine's own trusted code is executing and non-null when an addon is. It is the *same* pointer the enforcement gate reads to decide whether a protected operation should refuse, and the same one the secure-click path reads to decide whether a click reached a protected action through trusted or tainted code. The attribute setter is the third independent place in the client that writes or reads this pointer, after the enforcement gate itself and the secure-action-button click gate (Certain). The three sites corroborate each other: there is one taint-context pointer, and the whole guard rests on it.

Stamping the attribute at write time is what makes the taint model *persistent across the set*. An addon that sets the `"spell"` attribute to `"Fireball"` leaves behind not just the value but a record that an addon set it. Later, when the frame's secure logic reads that attribute to decide what to cast, the stored taint rides along with the value, so the influence of the addon that wrote it is still visible at the point where it would try to become a protected action. Attributes cannot be used to launder a decision: a value an addon stored stays marked as addon-written no matter how much later it is read back.

(The surrounding save/restore of the context pointer and the recursion-depth bookkeeping around the store are the standard taint-context dance: the engine briefly swaps the "who's running" pointer so the store's own internal machinery runs as trusted, then restores it. The details belong to the controlled-contexts chapter; here it is enough to know the stamp written into the node is the *caller's* context, captured before that dance.)

### Firing the attribute-changed script

With the value stored and stamped, the ordinary path fires the frame's attribute-changed handler. This is not a bespoke callback: the attribute-changed script is a registered widget script event, dispatched through the same UI event bus that delivers `OnClick`, `OnUpdate`, and every other frame script. The fire routine collects the frame's list of handlers registered for the attribute-change event, then walks that list and invokes each one, pushing the stored value's registry handle so the handler can see what changed. A frame with no attribute-changed script registered simply has an empty handler list, and the walk does nothing.

```
fire_on_attribute_changed(frame, name, value_key):
    handlers = collect_script_handlers(frame, ATTRIBUTE_CHANGED_EVENT)
    for h in handlers:               # fixed-stride list, skip empty slots
        push_registry_value(L, value_key)   # the new value, for the handler to read
        invoke(h)
```

The handler-suppressing attribute setter exists precisely to skip this. When a piece of code needs to set a batch of attributes without triggering a cascade of handler reactions (or without re-entering handler code that would itself touch attributes) it uses the handler-suppressing variant, which returns immediately after the store and never reaches the fire. The one-flag difference between the two registered methods *is* this early return.

## Worked example: a secure action button learns its spell

Take one real set. An addon configures a secure action button to cast a spell by setting its `"type"` attribute to `"spell"` and its `"spell"` attribute to `"Fireball"`. Follow the first call.

1. **The bridge resolves to native code.** The attribute setter looks up its method name in the frame method table and calls the native handler. The wrapper's first act is to call the shared body, passing the Lua state and a clear suppress-handler flag.

2. **The body enters conditional taint mode and checks the name.** It switches the call frame to taint mode 1 and asks whether the current context is tainted with respect to the name `"type"`. The addon's code is running, so the context pointer is non-null, but the *name* is a plain literal, not a secret value, so the check passes. (Had the addon tried to compute the name from a secret value, this is where it would have been refused with `attempted use a secret 'name' for an attribute`.)

3. **The value goes into the frame's attribute map.** `"type"` is hashed with case-insensitive FNV-1a, masked to a bucket, and the chain is walked. No node for `"type"` exists yet, so a fresh node is spliced in. The value `"spell"` is stored and its registry handle is written into the node.

4. **The node is stamped with the addon's context.** The node's taint-owner field is set to the currently-executing context pointer: non-null, because an addon made this call. From now on, the `"type"` attribute on this button is marked as addon-written.

5. **The attribute-changed script fires.** The suppress flag was clear, so the body calls the fire routine. If the button's secure header has registered an attribute-changed script (which a secure action button does, to react to its own reconfiguration) that handler runs now, sees `"type"` changed to `"spell"`, and updates the button's internal state accordingly.

The second call, setting `"spell"` to `"Fireball"`, repeats the same path and lands a second stamped node in the same map. When the player later clicks the button, the secure-click path reads these attributes to decide what to do, and because each value carries its addon-written stamp, the guard can tell that the button was *configured* by an addon even as it enforces that the *decision to press it* came from the player. That interplay, addon-configured and player-triggered, is the whole point of the secure action button, and attributes with their taint stamps are the mechanism that makes it safe.

## How it connects

**Upstream**, attributes sit on top of the frame object model and the metatable bridge. A frame is a native object with a vtable; the method table that routes the attribute setter to native code is the same kind of name-keyed native dispatch that routes every other frame method. The attribute map is a field *on the frame object itself* (Certain), so an attribute's lifetime is the frame's lifetime.

**Sideways**, the fire path hands off to the **UI event bus**. The attribute-changed script is one more widget script event alongside `OnClick` and the rest, dispatched by the same bus that the scripts-and-handlers chapter covers. Attributes are a *producer* on that bus, not a special case of it.

**Downstream and most importantly**, the taint stamp ties attributes directly into the guard. The context pointer the stamp records is the exact pointer the enforcement gate reads (the **Enforcement** chapter) and the secure-click gate reads (the **secure-execution / life of a click** chapter). Attributes are where that pointer is *written into persistent per-frame state*, which is why the secure action buttons (configured by addons through attributes, triggered by the player) are the canonical consumer of this whole mechanism. The guard chapters describe the pointer and the gate; this chapter shows one of the three places the pointer is stamped down (Certain).

## What's open

The mechanism is settled: store, stamp, fire. Three things it stops short of establishing:

**The wrapper's full extent is an implementation detail beyond this discussion.** The setter's observable behavior — store, stamp, fire — is complete and accounted for (Certain). Whether the wrapper performs any additional, inconsequential bookkeeping after that behavior finishes is a detail of its encoding, not of its architecture, and is left to the reader.

**The exact field meanings in the stored node beyond owner-and-key are not all pinned.** That the node carries a taint-owner pointer and a registry handle to the value is settled (Certain). The full node layout — every field of an attribute entry — is characterized by how the store and fire paths use it rather than by an independent structure definition, so a field the current paths do not touch could exist unnamed (Likely).

**The deeper taint-context bookkeeping is deferred, not fully re-derived here.** The save/restore of the context pointer and the recursion-depth and aspect-capture machinery around the store are part of this mechanism, but their complete semantics belong to the controlled-contexts chapter and are stated here only to the depth this chapter needs — that the *caller's* context is what gets stamped. The precise conditions under which the aspect-capture branch fires are the controlled-contexts chapter's to establish.

## Design takeaway

**Provenance is stored with the data, at the moment of the write.** The client could have tracked which attributes were addon-set in a side table, or recomputed trust at read time. Instead it stamps the owner into the attribute node itself, synchronously, as part of the same store, so the mark is impossible to desynchronize from the value, travels with it for the frame's whole life, and is already present wherever the value is later read. It is the same instinct as the taint tag riding on a value rather than sitting in a table off to the side: the mark belongs *on the thing it marks*. Attributes are the persistent, on-disk-of-the-frame version of that idea, and they are what lets an addon safely configure a button it is not allowed to press.



# The Scripting Runtime


*The scripting runtime is the embedded interpreter every piece of the interface runs on — but it is not stock Lua; it is the client's in-house fork, widened at the most fundamental level so that each value can carry a mark about who produced it.*

## Why it exists

Everything the player interacts with (the built-in frames the client ships and the thousands of addons written by strangers) executes as scripts inside one shared interpreter. That language is Lua, and the client embeds a complete Lua runtime: a value model, a bytecode interpreter, a garbage collector, a standard library. This is the substrate the rest of this part of the book stands on. When a later chapter says "an addon reads a sensitive value" or "a protected operation refuses a marked value," the addon, the value, and the operation all live inside this one runtime.

The temptation is to treat it as a known quantity. Lua 5.1 is small, well-documented, and widely embedded; a reader who has used it elsewhere will reach for a familiar mental model of how its values and stack are laid out. That model is wrong here, and the ways it is wrong are the whole point of this chapter. The client does not embed stock Lua 5.1. It embeds the client's in-house fork, and the fork's own build paths name it: every allocation the runtime makes is charged to a source file under the fork's own in-house source tree. The embedded copyright banner still reads "Lua 5.1.4," so the fork branched from that upstream release. But it diverged, and it diverged in exactly the place that matters for the rest of this part: the shape of a value.

The reason the fork exists at all traces back to the guard problem. The interface has to track whether untrusted code was involved in producing any given value, and it has to do so for *every* value, because values flow — they are copied, combined, stored, and passed around far from where they originated. The cleanest place to record "was an addon involved in making this?" is on the value itself, so the mark travels wherever the value travels. But upstream Lua's value has no room for such a mark. Its value is a tight two-field structure, a payload and a type tag, sized and aligned with no spare space to annotate. To carry the mark on the value, the developers had to make the value bigger. That single decision is what separates the fork from the Lua it forked, and it ripples through everything.

## The mechanism

### The shape of a value

In upstream Lua 5.1 a value — the runtime calls it a `TValue` — is two fields: an eight-byte payload (a number, or a pointer to a heap object like a string or table) and a small type tag that says how to read the payload. Packed and aligned, that lands at sixteen bytes. Every slot on the interpreter's stack is one of these, laid end to end, and the interpreter walks the stack by striding sixteen bytes at a time.

The fork's value is twenty-four bytes. Conceptually:

```
struct TValue {           # upstream: 16 bytes.  the fork: 24.
    payload   : 8 bytes   # the number, or a pointer to a string/table/closure
    type_tag  : 2 bytes   # which kind of value this is (string, table, number, ...)
    taint_tag : part of the tag region   # the mark: was untrusted code involved?
    owner     : 8 bytes   # which interpreter state originated this value
}
```

Two things were added, and they are the fork's defining feature. First, the type region grew from a lone tag into a small cluster, and one byte of that cluster, sitting immediately after the type byte, is the **taint tag**: a single byte on the value that records whether the value is marked. Second, an entire eight-byte field was appended: an **owner** pointer that records *which* interpreter state the value came from. Upstream Lua has nothing of the kind.

The consequence is that the stack stride is no longer sixteen bytes but twenty-four. Every time the runtime pushes a value, it writes the payload, writes the type tag, writes the owner, and then advances the stack top by twenty-four bytes: a stack half again as wide as upstream Lua's. This is not a cosmetic detail. Any tool that reads the interpreter's stack assuming the upstream sixteen-byte layout desynchronizes by half a slot on the very first value and produces garbage from there on. The stride is the first thing you have to get right to read anything at all, and it is the clearest single fingerprint that this is a fork and not the stock runtime.

### The mark lives on the value, not beside it

Why put the taint tag physically inside each value, rather than keeping a separate table of "which values are marked"? Because a side table cannot keep up. A value gets copied from one stack slot to another, assigned into a table field, captured into a closure, concatenated with another value, and at each hop a side table would have to be told about the move, or the mark would be lost. By making the tag part of the value's own bytes, the mark moves for free: copy the value and you copy its tag, because the tag is *in* the bytes you copied. The runtime does not have to remember to propagate the mark through ordinary data movement; ordinary data movement propagates it automatically.

This is the structural reason the fork had to widen the value rather than bolt taint on from outside. The taint discipline needs the mark to be as mobile as the value, and the only thing exactly as mobile as a value is the value itself.

```
# a tainted value flows into a table field; the mark rides along for free
dst_slot.payload   = src_slot.payload
dst_slot.type_tag  = src_slot.type_tag
dst_slot.taint_tag = src_slot.taint_tag   # copied because it is part of the slot
dst_slot.owner     = src_slot.owner
```

The chapters on the guard build the enforcement on top of this. **Dirty Values** covers where a mark first gets set — the sensitive reads that stamp the taint byte on their results — and how the mark spreads; **Enforcement** covers the gate that reads the tag and refuses. Here the load-bearing fact is narrower and more foundational: the runtime itself carries the tag, on every value, as part of the value's own memory. Everything the guard does is possible only because the substrate was reshaped to make room for it. The owner field serves the same discipline from the other side — it records not just *that* a value is marked but *which* interpreter state introduced it, which is how the interface can later name the source of a tainted value rather than merely report that one exists.

### The obscured state pointer

The value is not the only structure the fork reshaped. The interpreter state — the object that holds the stack, the globals, the call frames, the garbage-collector bookkeeping — is also far larger than upstream's, most of the added space going to taint and scope bookkeeping. One detail of it is a small, self-contained illustration of how defensively this runtime is built.

Inside its own state object the runtime keeps a second, deliberately scrambled copy of a pointer to itself. When it stores this pointer it does not store it plainly. It byte-swaps the pointer and then XORs it with a fixed per-build mask:

```
# storing the self-reference into the state's obscured slot
obscured = byteswap(real_state_pointer) XOR 0x8af1ea327f559da2
```

This is not encryption and it is not security in any cryptographic sense: the mask is a constant sitting in the binary, and anyone who knows it can undo the transform with a single XOR. Its purpose is narrower: to defeat memory scanners. A tool scavenging the process for the interpreter state would normally look for an aligned heap pointer inside a large object and find the state that way. The obscured copy does not look like a pointer (byte-swapped and XORed, it is visual noise) so a naive scan skips over it, and a scan that tampers with the plain copy elsewhere leaves this scrambled copy still pointing at the original, a divergence the runtime can notice. It is a tripwire, not a vault. It is called out here because it sets the tone for the whole runtime: this is a Lua that expects to be probed and has been hardened against it in a dozen small ways, of which the widened value is only the largest.

### Walk the primitives; do not trust their names

A warning that matters more for this runtime than almost any other subsystem in the client. Because the fork started from a known, well-documented interpreter, it is tempting to assume that a function which *looks* like a standard Lua primitive *is* that primitive, behaving exactly as the upstream documentation says. That assumption is unsafe here, and treating it as safe has produced wrong conclusions.

A family of core functions can look, from the taint-related code they contain, like dedicated taint machinery, when in fact they are ordinary interpreter primitives (setting the stack top, reading a value's type, converting a value to a string or an integer) that merely happen to touch the taint byte in passing. The taint handling inside them is secondary, layered on top of a standard operation, not the operation itself. One architectural claim built on a mislabeled primitive — a supposed "secure-environment dual registration" in the namespace registrar — dissolves once the function it rested on is recognized as a plain table-type check (Certain).

The lesson generalizes into a rule for this runtime: a familiar-looking name is a hypothesis, not a fact. The surface resembles Lua 5.1 closely enough that pattern-matching feels safe and is not. Where this book states that the runtime does something, the behavior is the behavior of the actual routine, not of the function's reassuring name. The honest shape of the fork is "Lua 5.1.4 in its bones, with taint hooks inlined into the hot paths and a scattering of genuinely new primitives," and telling those three categories apart requires looking past the names, every time.

### Genuinely new primitives

Alongside the reshaped value and the hooked core, the fork adds functions that upstream Lua simply does not have. They are worth naming because they are the seams where the scripting runtime meets the guard and the addon sandbox: the places later chapters pick up.

The clearest example is **`pcallwithenv`**. Upstream Lua has `pcall`, which calls a function in protected mode so that an error is caught and returned rather than propagated. `pcallwithenv` is a fork-only variant that also swaps the called function's environment — its view of global names — for the duration of the call, then restores it. This is precisely the tool the interface needs to run addon code against a restricted set of globals without permanently rebinding anything, and the fork guards it: a function whose environment is marked protected cannot be run through `pcallwithenv` at all, and the attempt produces a specific refusal. A cluster of other additions sit in the same region: primitives for asking whether the current code is running trusted or untrusted, for flipping the current frame into an untrusted state deliberately, for querying and wrapping values the runtime treats as off-limits. They are the runtime-level vocabulary the guard chapters speak in. The point here is only that they exist, that they are the fork's own, and that none of them have an upstream counterpart to lean on when reading them.

## Worked example: pushing a string onto the stack

The cleanest place to watch the widened value in motion is the single most common thing the runtime does, pushing a value onto the stack, so take the string-push path (Certain).

When the runtime needs to put a string value on the interpreter stack, it runs a short, fixed sequence:

```
push_string(L, bytes, length):
    maybe_run_gc(L)                      # a collection step if the heap is due
    s = intern_string(L, bytes, length)  # dedup into the string table, get a pointer
    slot = L.stack_top                   # the next free 24-byte slot
    slot.type_tag = STRING               # the type byte = "this is a string"
    slot.owner    = current_owner_state  # stamp which state produced this value
    slot.payload  = s                    # the interned string pointer
    L.stack_top   = L.stack_top + 24     # advance one full TValue stride
```

Every step of that is real (Certain). The type tag is written as a two-byte store of the string type code into the slot's tag region. The owner field is written one field further in, taking the runtime's current owning-state value. The payload, the interned string pointer, is written at the front of the slot. And then the stack top is advanced by exactly twenty-four bytes, not sixteen. That final advance is the whole fork in one step. A stock Lua 5.1 build advances by sixteen there. This build advances by twenty-four, because the slot it just filled has an owner field and a taint byte that stock Lua's slot does not, and the stride has to clear them.

Notice what the push does *not* do in this particular path: it does not compute a taint mark. A plain string push stamps the owner but leaves the taint byte as it lies, because this path is producing a fresh literal, not copying a marked value. The marking happens on the paths that matter (the ones that copy an existing value, or capture a value into a closure) where the source slot's taint byte is read and carried into the destination. That is the propagation story the **Dirty Values** chapter tells in full. Here the worked example earns one narrower thing: the value really is twenty-four bytes wide, the owner field really is written on an ordinary push, and the stride really is the fork's signature.

## How it connects

This runtime is the floor beneath most of the interface, so nearly every other chapter in this part and the UI part stands on it.

**The guard subsystem is built directly on the widened value.** The taint byte this chapter locates on each value is the exact bit the gate reads; the owner field is how a refusal can name a source. The chapters on **Dirty Values**, **Protected Properties**, and **Enforcement** all assume the value shape established here and do not re-derive it. This chapter proves the substrate carries the tag; those chapters prove what sets it and what refuses it.

**The addon and interface-script layer runs inside this runtime's sandbox machinery.** The fork-only environment primitives — `pcallwithenv` and its relatives — are how addon code is given a curated view of the globals rather than the real one. The state bring-up sequence (how the interpreter is created, how its global table and sandbox registry are built, how the error handler is installed) is a prerequisite for any addon executing at all, and is covered where the addon loading path is walked.

**The networking and object-model paths feed this runtime from the outside.** When an inbound message updates game state, the change is frequently announced to the interface by firing an event into this interpreter, which wakes the subscribed scripts. The dispatcher chapter ends its trace at that event fire; this runtime is what receives it. The handoff between the two is the event-dispatch machinery, which is this runtime's busiest integration point with the rest of the client.

## What's open

What this chapter does not establish falls into three areas, each a real limit on how far the fork has been read.

**The full extent of the fork is not enumerated.** The value grew to twenty-four bytes with a taint byte and an owner field, the interpreter state is substantially larger than upstream's, the self-pointer is obscured, and a set of genuinely new primitives (`pcallwithenv` among them) exists (Certain). What is *not* established is a function-by-function census of the entire interpreter against an upstream reference. Rough counts exist — on the order of a dozen or so genuinely new primitives and a dozen or so upstream primitives with modified bodies — but these are tallies, not a complete diff (Likely). No side-by-side against upstream Lua 5.1.4 underlies the "this body differs from upstream" claims; they rest on knowledge of the upstream API. The shape of the fork is settled; its exact perimeter is not (Unverified).

**Which core primitives are hooked versus untouched is only partly mapped.** The push paths and a handful of core helpers have their taint hooks (or absence of them) settled (Certain). The bytecode interpreter's inner loop — the function that actually executes compiled Lua — is not characterized for per-operation taint handling, so whether and how the tag propagates through arithmetic and table operations at execution time is established in outline (it rides on the value bytes, so ordinary copies carry it) but not confirmed operation by operation (Unverified). The naming warning above is the live risk here: an uncharacterized primitive is a mislabel waiting to happen.

**The exact layout beyond the three settled fields is inferred.** The twenty-four-byte stride, the type tag's position, the taint byte immediately after it, and the owner field are settled (Certain). The finer internal structure of the much larger interpreter state — which added field holds which piece of taint or scope bookkeeping — is characterized from how each slot is used, strong but not the same standard as the value layout (Likely). Where a later chapter leans on one of those state fields, it should stand on its own footing rather than inherit it from here.

## Design takeaway

**Widen the primitive to carry the metadata the system needs everywhere.** The developers needed a provenance mark on every scripting value, and every alternative — a side table, a shadow stack, a wrapper type — would have required the runtime to actively keep the mark in sync as values moved. Instead they paid a one-time structural cost: make the value itself bigger, put the mark inside it, and let ordinary data movement carry the mark for free. The price is a fifty-percent-wider stack and a fork that can never cleanly merge upstream changes again. The reward is that provenance becomes a property of the data rather than a bookkeeping chore laid over it: the same move, at the language-runtime level, that the packet dispatcher's self-describing components make at the subsystem level. Push the information into the thing itself, and the surrounding machinery gets simpler.



# Method Tables and the Public Surface


*The client exposes thousands of native functions to the interface's scripting language; this chapter is about the shape of that catalog: the two different ways a C function becomes something Lua can call, and how a call crosses back into native code.*

## Why it exists

The interface is written in Lua, but the game is not. Everything that actually moves — the object model, the spell book, the map, the networking layer — is native C++ compiled into the client binary. For the scripting layer to be worth anything, it needs to reach that native machinery: a Lua script that could only talk to other Lua would be a toy. So the client has to publish a surface — a catalog of native functions that Lua is allowed to call — and that surface is enormous. It is not a dozen hooks; it is the better part of the game's queryable state and a large fraction of its verbs, offered up to code written by strangers.

Publishing a surface that large raises a design question the client answers twice, differently, for two different kinds of API. The first kind is **frame methods**, the operations you perform *on* an interface object: showing a frame, setting a frame's click script, registering a frame for a unit event. These read, in Lua, as methods on a value. The second kind is the **namespaced API libraries**, free-standing function libraries grouped under a namespace table: a spell-texture query in the spell API namespace, a best-map-for-unit query in the map API namespace, a fire-next-frame call in the client's deferred-timer API. These read as functions hanging off a global table. The two feel similar from the Lua side (you call a function, native code runs) but underneath they are registered by two genuinely different mechanisms, and the difference is the subject of this chapter.

A note on scale before the mechanism, because the number is the first thing to get right. A loose estimate might put the namespaced API count at roughly 1,400 functions. That figure is low. The true count is **2,819 fully-qualified namespace-dot-function names across 231 distinct namespaces** (Certain), nearly double the loose estimate. The frame-method surface adds several hundred more on top of that. The public API is not a modest convenience layer bolted onto a C++ game; it is a catalog large enough that its *organization* is itself a design problem.

## The mechanism

### Mechanism one: frame methods as `luaL_Reg` tables

The frame-method surface is registered the classic Lua way, with no cleverness at all, which is exactly why it is the clean half of the catalog. Lua's C API offers a standard idiom for exposing a batch of C functions to a Lua type: you declare a static array of `{name, function}` pairs (a `luaL_Reg` table) and hand it to the library loader, which installs each entry as a method on a metatable. Every Lua implementation that embeds C functions uses this idiom; the client uses it straight.

Concretely, a frame-method table is a static array in the binary's read-only data, and each entry is a 16-byte record: an 8-byte pointer to the method's name string, followed by an 8-byte pointer to the C function that implements it.

```
struct luaL_Reg {
    const char*   name;    // 8 bytes: -> "set-script", "show", ...
    lua_CFunction fn;      // 8 bytes: -> the native handler
};
// a frame-method table is just luaL_Reg[]
```

The entries are laid down one after another, so the loader reads the table by striding 16 bytes at a time: read a name pointer, read a function pointer, register the pair, advance. The name pointers aim into the string pool in read-only data; the function pointers aim into executable code, at real, individually distinct handler functions, not into one shared mega-routine that switches on the name. Each method has its own compiled body (Certain). This is why the frame-method surface is so clean: every entry pairs a name with the exact function that serves it, with no indirection in between.

One structural detail explains something that looks like a discrepancy. A method name is not unique to one table. The base frame type and its widget subclasses each carry their own registration table, and a method that every frame supports (the set-script method is the canonical example) appears as an entry in several of them. The name string is shared (one set-script name in the pool, referenced from each table that registers it); the function pointer may or may not be. This matters when counting the surface by name: a method registered on four different frame types through four tables is one name but four `luaL_Reg` entries. The true measure of the frame surface is the tables, not the names: each 16-byte entry is one registration.

### Mechanism two: the namespaced API libraries, registered in code

The namespaced API libraries do not work this way, and the difference is not cosmetic. A namespaced API name (a spell-texture query, say) is not paired with its function pointer in any `luaL_Reg`-style table in read-only data. The name string is referenced only from executable code, and it sits immediately in front of its own "Usage:" help string: the two are laid down adjacently, `{name, usage}`, as a pair the handler carries for its own argument-error messages. There is no flat `{name, fn}` array. Registration and dispatch for the namespaced-API surface are folded into code rather than expressed as a static table (Certain).

The practical consequence is that the namespaced-API surface has no single table that enumerates it the way the frame methods do. Its true catalog is the set of adjacent `{bare-name, "Usage:"-string}` pairs, each usage string cross-referenced back into the code that loads it. That is the origin of the 2,819 / 231 figure: the name strings themselves, not a single registry object.

This second mechanism also sits on a piece of shared infrastructure that is easy to misread. The 2,819 API-name strings do **not** correspond to 2,819 distinct handler functions. The usage strings point into only a few hundred unique functions, and a meaningful slice of those are *shared*: one function reached from the usage strings of many unrelated namespaces (Certain). Those shared functions are not secret master-dispatchers that route an entire namespace; they are generic argument-error formatters of the `luaL_argerror` family. A handler that hits a bad argument passes its own usage string to one of these shared formatters to build the error message. Follow only the usage string and the API appears to belong to the formatter; the real per-API handler is elsewhere. The point for understanding the catalog is that the public surface sits on top of a small layer of shared plumbing (error formatting, argument validation), and that plumbing is not the function that does the work.

### How a namespaced-API call crosses into native code

Having a name-to-function mapping is only half the story. The more interesting question is what the function on the other end actually looks like, because a namespaced-API handler is not a plain, single-body C function. It is a **thin wrapper around a clean implementation**, and the wrapper is deliberately hard to read.

The shape is uniform across the namespaces that have been examined. When Lua calls a namespaced-API function, the handler it reaches runs a fixed preamble before it does anything useful:

```
C_handler(lua_state):
    taint_entry()                      # mark: are we running addon code?
    args = check_and_parse(lua_state)  # validate arg types; on failure,
                                        #   raise using THIS api's "Usage:" string
    state = fetch_subsystem_state()     # thread-local pointer to the real subsystem
    result = IMPLEMENTATION(state, args)  # <-- the one call that does the work
    push(lua_state, result)            # hand results back to Lua
    taint_exit()
    <obfuscated junk tail>             # a decoy; not the body
```

Two things about this preamble are load-bearing. First, the taint bookkeeping at entry and exit is the same machinery the interface guard uses everywhere: the wrapper announces, on the way in and on the way out, whether the call is running under trusted or untrusted code, so that a value this API produces carries the right mark. (That machinery is the subject of the chapters on the guard; here it is enough to notice that it is the *first* thing a public API does, before it touches game state.) Second, the wrapper's own body, past the useful preamble, is control-flow-flattened and padded with junk instructions. The apparent function is a carved region on the order of a hundred kilobytes — really many handlers' worth of obfuscated tails collapsed together, not a single readable body (Certain).

The noise is a decoy. The actual work is not in the wrapper; it is one function call away. Between the argument parse and the result push, the wrapper makes a single substantive call into a **clean native implementation**, an ordinary, un-obfuscated function (Certain). The wrapper's job is to stand at the Lua boundary (parse arguments, manage taint, push results); the implementation's job is to do the thing. Every namespaced API follows the same shape: past the wrapper's junk tail, one call sitting between the argument parse and the result push leads to where the mechanism lives.

So the obfuscated wrapper body, which looks like a wall, is not one. The blob is the wrapper's decoy; the implementation behind it is clean (Certain). The caveat, and it is a real one, taken up at the end of this chapter, is that this holds for APIs that *do work*: resolve something, compute something, mutate something. A pure *getter* that only reads a field off an already-validated object is a different and harder case.

## Worked example: a pick-up-a-spell call reaches native code

Take one real API traced end to end. The spell namespace's pick-up-a-spell call, taking a spell ID, is the function an action-bar script calls to put a spell "on the cursor" for the player to drag onto a button: the drag-a-spell-to-your-bar gesture, expressed as an API. Its handler is the carved wrapper for that call; follow it and a Lua call becomes native work.

**1. The call lands in the wrapper.** Lua's dispatch for the spell API namespace reaches the handler. The whole apparent function is one of those enormous carved regions, on the order of a hundred kilobytes. That size is the carve artifact, not a real body; the real entry is small and clean.

**2. The preamble runs.** At the clean entry the wrapper does exactly the fixed sequence above: the taint-entry check, then an argument validator that pulls the spell ID off the Lua stack (and would raise this API's own "Usage:" error on a bad argument), then a fetch of the spell subsystem's thread-local state.

**3. The one call that matters.** Between that argument parse and the result push, the wrapper makes a single call into a clean native implementation. Everything after that call in the wrapper — the flattened control flow, the junk arithmetic, the keystream reads — is decoy; none of it is the mechanism. The implementation is the mechanism.

**4. The implementation does the work, legibly.** That callee is plain, readable native code end to end. It resolves the spell ID into the game's spell entity, checks that the spell is castable, fetches the player's spell-book state, looks the spell's difficulty record up through the client's difficulty-map helper, tests a couple of spell-attribute flags on the record, and, if everything checks out, places the spell on the cursor. No obfuscation, no dynamic wall (Certain).

```
# the clean implementation behind the pick-up-a-spell call
pickup_spell_impl(spell_state, spell_id):
    entity = resolve_spell_entity(spell_id)
    if not castable(entity): return
    book   = get_spell_book_state(spell_state)
    rec    = difficulty_map_lookup(entity)     # same helper several spell APIs share
    if rec.flags & NO_PICKUP: return
    place_on_cursor(book, entity)
```

The whole path, Lua to native and back: *the pick-up-a-spell call with a spell ID → the carved wrapper → taint-entry, arg-parse, fetch state → one call into the clean implementation → resolve spell, check castable, look up difficulty record, place on cursor → results pushed back to Lua, taint-exit.* A script asked the client to pick up a spell, and the request crossed the boundary into real, readable native code at exactly one call.

The pick-up-a-spell call is not the only API that follows this shape. A second API in an unrelated subsystem, a defensive-aura classifier in the unit-auras API namespace, has the identical structure and lands on the *same* difficulty-map helper the pick-up-a-spell implementation uses — confirmation that the wrapper-to-implementation pattern is a real structural regularity and not a one-off (Certain). The pick-up-a-spell call is used as the primary trace here because its implementation is self-contained and does something concrete the reader can picture.

## How it connects

The method surface sits directly on top of the scripting interpreter. The interpreter is what holds the frame metatables that the `luaL_Reg` tables install methods onto, and it is what resolves a namespaced call like the spell namespace's spell-texture query into the handler this chapter describes. Where the interpreter *ends* and native code *begins* is precisely the boundary this chapter walks: the moment a `lua_CFunction` pointer is called is the moment control leaves the scripting world.

It connects just as directly to the interface guard. The first thing every namespaced-API wrapper does is taint bookkeeping, and that is not incidental: the public surface is the front door through which untrusted addon code reaches privileged native operations, so it is exactly the place the guard has to stand. A namespaced API that performs a protected action is one of the enumerated choke points where a tainted call is refused. The method surface is, in other words, the *attack surface* the taint system exists to police — which is why the taint-entry call is the first instruction of real interest in every handler.

And it feeds the subsystems themselves. Each clean implementation behind a wrapper is a thin Lua-facing adapter over a subsystem's own native API — the spell book, the map service, the timer wheel. The public surface is the seam where the scripting layer meets the game's internal C++ libraries; the chapters on those subsystems describe what the implementations do once a call reaches them.

## What's open

The honest boundary of this chapter is specific, and precision matters here, because the surrounding claims are strong enough that the one genuinely open case could get lost.

**The frame-method name→handler map is not fully enumerated.** The *mechanism* is settled — static `luaL_Reg` tables, 16-byte `{name, fn}` entries, individually named handlers (Certain) — and the great majority of the surface is accounted for by name. What is not complete is an exhaustive catalog across every frame subclass. The residual gap is a naming/census gap, not a structural one: the sibling methods that a name-only count misses (the several `SetValue` variants on different frame types, for instance) each have their own entry and their own handler. The count of frame methods is therefore an estimate (Likely), not an exact figure the way the 2,819 / 231 namespaced count is.

**The namespaced-API implementations are reachable, but only a representative slice is established in detail.** The claim this chapter makes is that the common namespaced-API handler is a thin wrapper over a clean implementation, settled on worked examples in more than one namespace (Certain). It is explicitly *not* a claim that all 2,819 implementations have been examined individually; that catalog is partial (Likely).

**One class of API is genuinely dynamic-only, and it is a different limit from the obfuscation.** The wrapper-to-clean-implementation pattern works for APIs that *do something*: resolve, compute, mutate. It does not straightforwardly apply to a pure getter, an API whose entire job is to read one field off a Lua userdata object that the interpreter has already type-checked. There is no substantive implementation call behind it, because the "work" is a single field read gated on a validated live object, and that read only happens with an actual instance of the object present at runtime (Unverified). That boundary is real and narrow: it is not obfuscation (which this chapter shows is a decoy), it is the ordinary limit that a function which only reads a validated runtime value cannot be fully characterized without the runtime value. Those getters are the one part of the public surface that remains dynamic-only.

## Design takeaway

A large public API is not one mechanism but a deliberate split, and the split falls along a cost line. The frame methods — the high-frequency, structurally simple operations on interface objects — use the plainest possible mechanism, a static `{name, fn}` table, because there is nothing to hide and everything to gain from simple, fast, individually-named handlers. The namespaced API libraries — the broad, privileged library surface — are registered in code and wrapped in a uniform shell that does taint bookkeeping and argument validation *before* the real work, and hides that shell behind obfuscation. The shape tells you what the designers cared about at each seam: raw simplicity where addon code merely arranges the interface, and a guarded, uniform choke point where addon code reaches into the game. Reading the catalog is a matter of knowing which of the two mechanisms you are looking at, and, for the guarded half, knowing that the obfuscation is a decoy and the real function is always one clean call away.



# Addon Load, Sandbox, and SavedVariables


*This is the chapter the whole taint arc exists for: addons are untrusted third-party Lua that must drive the real user interface and persist their own state, yet never be allowed to cross into the actions the game reserves for the player. The client does not wall them off; it loads them, runs them, and stores their data all under a context that marks everything they touch.*

## Why it exists

The earlier chapters of this part established a discipline — taint — and a substrate for it: a forked Lua runtime whose every value carries a mark, and a gate that refuses marked values at protected operations. But a discipline needs something to discipline. That something is the addon: a folder of Lua scripts written by a stranger, shipped off disk, loaded into the same interpreter the built-in interface runs on, and handed the same tools. The guard problem described abstractly in *The Problem the Guard Exists to Solve* is, concretely, the addon problem. Everything the taint machinery does is arranged so that this one dangerous, valuable thing can happen safely.

So an addon is not a sandboxed plugin peering at the game through a sanctioned window. It runs against the real interface objects. That is the feature. The whole chapter is about how the client lets that be true while still guaranteeing three things: that an addon declares what it is before it runs, that everything it touches is marked while it runs, and that the state it saves between sessions comes back marked too. Each of those is a separate piece of machinery. The pieces are the table-of-contents parser that reads an addon's declaration; the save/clear/restore context scope that is the actual sandbox; and the SavedVariables serializer that writes an addon's settings back to disk as Lua source and reads them back under a named taint context.

## The mechanism

### Reading the declaration: the TOC parse

Before a single line of an addon's code runs, the client reads its table-of-contents file — the `.toc` — and turns the human-readable declaration at the top into a machine record the loader can act on. The parser carries its own name and lives in the interface utility source tree, and its shape is settled line by line (Certain).

The file is plain text. The parser skips a UTF-8 byte-order mark if present, then walks the file one line at a time. Every line that begins with the directive marker `##` is a `Key: value` metadata directive, and the parser runs each such line through a cascade of prefix comparisons (is this `Interface:`? `Dependencies:`? `SavedVariables:`?) and when one matches, it writes the value into the matching field of an **addon-info record**. Lines that are not directives are treated as file references: the Lua and XML files the addon wants loaded, counted and collected in order.

```
parse_toc(path, is_secure_caller):
    record = lookup_or_create_addon_info(name_hash(dir_name))
    skip_utf8_bom()
    for each line in file:
        if line starts with "##":
            key, value = split_directive(line)
            if   key == "Interface":        record.interface_version = value
            elif key == "Revision":         record.revision = value
            elif key == "LoadOnDemand":     record.load_on_demand = bool(value)
            elif key == "Dependencies"
              or key == "RequiredDeps":     record.required_deps = split_list(value)
            elif key == "OptionalDeps":     record.optional_deps = split_list(value)
            elif key == "SavedVariables":   record.saved_vars_account = split_list(value)
            elif key == "SavedVariablesPerCharacter":
                                            record.saved_vars_char = split_list(value)
            elif key == "AllowAddOnTableAccess": record.allow_table_access = bool(value)
            # directives an addon may only grant itself if it is NOT secure:
            elif is_secure_caller == false:
                if   key == "AllowLoad":            record.allow_load = bool(value)
                elif key == "LoadFirst":            record.load_first = true
                elif key == "UseSecureEnvironment": record.use_secure_env = true
            # Title / Notes / Author / Version / icon / category → key-value side table
        else:
            record.files.append(line)   # a Lua or XML file to load, in order
```

The addon-info record is a substantial structure. Beyond the obvious identity fields (a name hash, the cloned directory name, a revision number, the declared interface version) it holds the dependency lists (required, optional, and the related `LoadWith`/`LoadManagers` groupings), the three categories of SavedVariables declaration (account-wide, per-character, and a machine-scoped variant), a load-on-demand flag, a default-enabled bit, and a count of the referenced files. Dependency names are each cloned and pushed into a growable per-list array; the descriptive metadata (title, notes, author, icon) is stashed in a key/value side table rather than in fixed fields, because it is display material the loader never needs to branch on.

Two directives in that record matter more than their neighbours for this chapter, and both are additions worth naming (Certain): `AllowAddOnTableAccess`, which governs whether the addon receives a per-addon table alongside its name when its chunk runs, and `UseSecureEnvironment`, a directive distinct from the older `LoadFirst` that an addon can use to request running as a secure addon. Both feed the secure-versus-third-party distinction covered below.

### Dependency resolution: known at the edges, open in the middle

The parser collects the dependency lists faithfully, and the interface exposes them to Lua: functions behind the add-ons API namespace return an addon's required and optional dependencies, and the add-on-info query reports a `dependenciesUnmet` status with a reason string when a required addon is missing or disabled (Certain). So the *inputs* to dependency resolution and its *outputs* are both established.

What is **not** established is the algorithm in between. The loader plainly orders addons so that a dependency loads before its dependent, and marks an addon unloadable when a required name is absent, but the exact ordering logic — the topological-sort body itself — is an open question (Unverified). This chapter states the boundary honestly: the dependency *model* (required vs. optional lists, the unmet-dependency report) is settled (Certain); the exact ordering algorithm is named here as open rather than guessed at.

(A note for anyone building a mental map of this subsystem: it is tempting to attribute addon-dependency resolution to a nearby cluster of functions that is in fact graphics-driver initialization code — NVAPI query-interface setup — with nothing to do with addons. That is a mis-attribution to avoid; it is not the dependency resolver.)

### The sandbox is a context scope, not a cage

Here is the headline, and it needs stating precisely because the intuitive picture is wrong. One imagines a sandbox as a cage: a restricted environment the addon is locked inside, unable to see the real globals. That is not how this client contains addons. An addon can see the real global table. The containment is not spatial; it is *contextual*. The client tracks, at every instant, which interpreter state is currently executing, and the taint gate reads exactly that. Contain the context and you contain the addon, without ever taking its tools away.

Recall from *The Scripting Runtime* and *The Problem the Guard Exists to Solve* that there is a single global the gates consult: the **currently-executing Lua state**. Both the per-value taint gate and the secure-access gate read this one global. When it is null, the running code is the engine's own native code, and protected operations are allowed. When it is non-null — holding some addon's Lua state — the running code is untrusted, and protected operations are refused while the values it touches become tainted.

The mechanism that maintains this global is the thing to understand. Every path that runs Lua on behalf of the interface — an interface-script call-in, an event handler firing into an addon, the SavedVariables runner — wraps that execution in the same save/clear/restore scope. The shape is identical across multiple independent instances: one disciplined pattern, not a coincidence (Certain).

```
run_lua_chunk(L, chunk):
    prior = currently_executing_state        # SAVE whatever was running
    recursion_depth += 1
    if recursion_depth != 0 and suppress_flag == 0:
        currently_executing_state = null      # CLEAR → engine / secure phase

    ... execute the chunk ...

    if recursion_depth != 0 and suppress_flag == 0:
        currently_executing_state = prior     # RESTORE the caller's owning state
        if prior != null and aspect_owner == null:
            aspect_owner = prior              # remember who first tainted here
    recursion_depth -= 1
    if recursion_depth < 1:
        recursion_depth = 0
        aspect_owner = null
```

The subtlety, and the thing to get right, is that there is **no step anywhere that says "set the executing state to addon X."** The containment is not a writer that installs an addon's identity. It is the *restore* half of this scope. The state that owns the running closure is what naturally sits in the executing-state global whenever the engine is not inside one of its own native sections. The only active write the scope performs is the *clear to null*, and that clear is the exception, taken specifically to open an engine-native or secure window where protected calls are allowed. Addon code runs with the global non-null not because something set it to the addon, but because nothing cleared it: the addon's owning state is simply left in place.

This inversion is the whole design. The default posture of the running interpreter is "untrusted": whoever owns the current closure is in the global, and the gate treats that as something to be contained. Trust is the carved-out exception, entered deliberately by clearing the global to null for the duration of a known-safe engine section and restoring it immediately after. The client does not have to prove an addon is dangerous; it has to prove a section is safe before it clears the flag. That is a far easier thing to get right, and it errs toward caution: a forgotten clear leaves code tainted, not trusted.

### Marking what the addon touched

Running under a non-null executing state is what makes the gate *refuse* protected actions, but refusal alone does not propagate. The complementary piece is the per-value stamp. When the interface runs an addon chunk, a dedicated routine walks the Lua values involved and, for each one, writes the owning state and sets the value's taint byte, the single byte on each forked Lua value that *The Scripting Runtime* located (Certain). That stamp is what carries the mark forward: once stamped, a value stays tainted wherever it flows, and when it later reaches one of the protected sink operations the gate refuses it. So the context scope and the per-value stamp are two halves of one mechanism: the scope decides *whether* the current code is trusted; the stamp records, on the data itself, *that this value passed through untrusted hands*. The catalog of which operations count as protected sinks is the subject of the enforcement chapters; here the load-bearing fact is only that addon execution is where values first get stamped.

### SavedVariables: settings that survive the session

An addon that could not remember anything between sessions would be crippled: no saved layouts, no configured thresholds, no per-character profiles. The client gives addons persistent storage through **SavedVariables**, and the design choice behind it is elegant and slightly alarming: the client does not invent a serialization format. It writes the addon's saved tables back to disk *as Lua source*, and loads them back by *executing that source*. A SavedVariables file is a Lua script that, when run, rebuilds the variables.

The save path is settled end-to-end (Certain). A dispatcher decides, from the addon-info record's flags, which file a given variable belongs in, and builds one of three path layouts under the client's `WTF` directory: a plain account-less path, an account-wide path keyed by account name, and a per-realm/per-character path. Each declared variable category (account-wide vs. per-character) has its own descriptor on the addon-info record — a count and a name array — and the dispatcher hands the right descriptor and the right path to the serializer.

The serializer itself (the `AddOn_WriteSavedVariablesFile` routine) is the core of this, and it runs inside the same save/clear/restore scope as everything else — the executing state is cleared to null while it writes, then restored. Its logic:

```
write_saved_variables(L, path, descriptor):
    open(path + ".tmp")                       # write to a temp file first
    enter_lua_context_scope()                 # the §sandbox clear/restore
    for name in descriptor.names:
        if not is_legal_lua_identifier(name):
            continue                          # only well-formed global names
        value = fetch_global(L, name)
        emit(name + " = " + serialize(value) + "\r\n")
            # serialize() walks tables recursively, emitting Lua literals
    restore_lua_context_scope()
    close()
    keep_previous_as(path + ".bak")           # old file becomes the backup
    rename(path + ".tmp", path)               # atomic-ish swap into place
```

The serializer validates each variable name as a legal Lua identifier, fetches that global from the registry, and emits `name = <serialized value>` followed by a line break, walking tables recursively to produce a Lua-literal table dump. It writes to a temporary file, and only on success renames the temp file into place while preserving the previous version as a backup. The result on disk is exactly what anyone who has opened a `WTF/.../SavedVariables/*.lua` file has seen: assignments of the form `MyAddonDB = { ... }`, re-emitted Lua source.

The load side closes the taint loop, and this is the piece that makes SavedVariables a taint concern rather than a mere file-I/O concern. When the client reads a SavedVariables file back, it does not parse the file into some inert data structure; it *executes it as Lua*, through the same taint wrapper and the same per-value stamp as any other chunk. And crucially, it runs that chunk under a **named taint context**: just before stamping, the runner sets the current taint-source name to the literal string `"SavedVariables"`. That name is copied into each taint frame whose own source is empty. So any value that originates from a SavedVariables file is tainted, and when such a value is later caught at a protected operation, the violation names its source: the player or addon author sees that execution was tainted by `"SavedVariables"`.

That is the whole reason SavedVariables is in this part of the book at all. Persistence is an obvious laundering channel: if an addon could store a decision last session and load it back clean this session, it would have a trivial route around the guard. The client closes that route by treating loaded saved data as tainted-at-birth, under its own named source, exactly as if the addon had computed it live. (The exact boundaries of the load *dispatcher* — which code orders SavedVariables loading relative to the addon's own files, honoring the `LoadSavedVariablesFirst` directive — are an open question, named below; the load *runner* that executes under the `"SavedVariables"` context is settled (Certain).)

### Secure addons: the client's own code versus the third parties

Not every addon is a stranger's. The built-in interface is itself delivered as addons, and the client needs to distinguish its own trusted addons from third-party ones, because some capabilities are too dangerous to let an arbitrary `.toc` grant itself. That distinction is a flag threaded through the parser (Certain).

The TOC parser takes a caller-supplied flag indicating whether the addon is being loaded as a secure (built-in) addon or a third-party one, and stores it on the addon-info record. Several directives are honored **only when the addon is third-party** — the parse cascade guards `AllowLoad`, `LoadFirst`, and `UseSecureEnvironment` behind a check that the caller flag indicates a non-secure load. The logic reads inverted but is sensible: a third-party `.toc` is where these privileges have to be *requested* and recorded; a secure built-in addon gets its standing from the loader, not from text it could write about itself. The flag marks provenance, and provenance decides which self-granted privileges the parser will even read.

What a secure addon then *does* with that standing at run time is partly open. The `UseSecureEnvironment` directive sets a recorded bit, and the interface reports an addon's security status to Lua through an add-ons-API security query (Certain). The natural reading — that a secure addon runs with the executing state cleared, so its code is not taint-restricted, making it the deliberate escape hatch from the sandbox — is consistent with everything established, but the specific run-time step that would suppress the clear/stamp for a secure addon is not pinned down (Unverified). So this chapter states the flag and the parser's gating as settled (Certain), and marks the run-time effect of `UseSecureEnvironment` as not yet established (Unverified).

## Worked example: an addon loads, configures a button, saves a setting

Follow one third-party addon through the whole machinery, start to finish.

The addon ships a folder with a `.toc` that declares `## Interface: ...`, `## SavedVariables: MyBarDB`, and a list of Lua files. At load time the parser reads this: it creates an addon-info record, records the interface version, pushes `MyBarDB` into the account-wide SavedVariables descriptor, collects the file list, and (because the caller flag marks this as a third-party load) it would honor directives like `AllowLoad` if present. Nothing has executed yet; this is pure declaration.

The loader runs the addon's Lua files. Each chunk runs through the save/clear/restore scope: the executing-state global is *not* cleared (this is addon code, not an engine-native section), so it holds the addon's owning state, non-null. Every value the addon's code produces is stamped as it runs. The addon creates a frame, a button, and that is allowed; frame creation is not a protected operation. It wires the button to cast a spell. That too is allowed: *laying out* a control is fine. What the addon cannot do is reach into the button's protected attributes and programmatically fire the spell on its own schedule, because that attribute write is a protected sink, and the gate, reading the non-null executing state and the button's tainted configuration, refuses it. The button exists, it is the player's to press, and the addon was never in a position to press it for them.

The player opens the addon's options and changes a threshold; the addon stores it in `MyBarDB.threshold`. On logout, the SavedVariables dispatcher consults the record, sees `MyBarDB` is account-wide, builds the account path under `WTF`, and hands it to the serializer, which emits `MyBarDB = { threshold = <value>, ... }` as Lua source into a temp file and renames it into place with the old file kept as a backup.

Next session, before the addon's own code runs, the client executes that saved file, but under the `"SavedVariables"` taint context. `MyBarDB` is rebuilt, and every value in it is tainted at birth, its source recorded as `"SavedVariables"`. The addon reads its threshold back and uses it to color a bar: fine, that is display. But if the addon tried to feed that loaded value into a protected action, the gate would refuse it and the violation would name `"SavedVariables"` as the source. The persistence round-trip changed nothing about the value's standing with the guard.

## How it connects

This chapter is the junction where several arcs meet. It stands directly on *The Scripting Runtime*: the taint byte the per-value stamp writes, and the owning-state field it records, are the forked value's extra bytes that chapter located. It is the concrete instance of *The Problem the Guard Exists to Solve*: the untrusted-code-driving-the-real-UI tension described there is, in practice, the addon. It depends on the context-tracking that *Controlled Contexts* examines; the executing-state global this chapter watches being saved, cleared, and restored is the same bookkeeping that chapter is about, seen from the addon-loading side. And it feeds the enforcement chapters: the values stamped here are exactly what *Dirty Values*, *Protected Properties*, and *Enforcement* describe being tracked and refused at the sinks.

It also resolves the forward reference the framing chapter left open: the promise that saved variables run under the same taint rules as live code is made good here, with the `"SavedVariables"` named context as the proven mechanism.

## What's open

Three things are still dark here, each a genuine open question about the loader's internal logic.

**The dependency ordering algorithm.** The dependency *model* is settled (required and optional lists on the record, the `dependenciesUnmet` report back to Lua — Certain) but the topological-sort body that actually orders addons by their dependencies, and its exact algorithm, is not established (Unverified).

**Per-addon environment construction.** Modern addons receive a per-addon table alongside their name, governed by the `AllowAddOnTableAccess` directive, and the interface exposes a per-addon local table to Lua. The best current reading is that this is a shared-but-per-addon table rather than a full sandboxed environment replacement: addons still see the real global table, and isolation is enforced by taint rather than by environment separation (Likely). Whether any real per-addon environment is built is not established (Unverified).

**The run-time effect of `UseSecureEnvironment`.** The directive, its recorded bit, and the third-party-only gating in the parser are settled (Certain), but whether a secure-flagged addon actually runs with the taint clear/stamp suppressed — the thing that would make it a genuine escape hatch — is not yet established (Unverified).

Finally, the SavedVariables *load dispatcher* (the code that orders saved-variable loading relative to an addon's own files, honoring `LoadSavedVariablesFirst`) is only partly characterized; the load *runner* that executes saved data under the `"SavedVariables"` taint context is settled (Certain), but the dispatcher boundary around it is not fully pinned down (Unverified).

## Design takeaway

**Contain by default, trust by exception.** The naive sandbox trusts code until it proves dangerous and tries to enumerate every forbidden action. This client inverts that: the executing interpreter is treated as untrusted whenever anyone's closure is running, and trust is a narrow window the engine opens deliberately by clearing one global, then closes again. There is no "mark this addon dangerous" step because danger is the default; there is only a "this section is known safe" step. The same inversion governs persistence: saved data is tainted at birth and must prove innocent, never assumed clean because it came off disk. A system built this way fails in the safe direction. A missed clear leaves code contained, not freed; a forgotten taint-source leaves a value marked, not laundered. That is the right direction for a guard to fail in, and it is the quiet reason the addon system has been able to stay open to strangers for twenty years.



# Input Events and the Frame They Hit


*Every click and keypress enters the client through one operating-system event queue; this chapter follows a single event from that queue to the exact piece of code it fires.*

## Why it exists

An input event is, at the hardware level, almost nothing: a button went down, the mouse moved to some pixel, a key was pressed with the shift modifier held. The client has to turn that near-featureless signal into a specific, meaningful action. This cursor is over *that* unit frame, so its hover script should run; this key is bound to *that* ability, so cast it; this click landed on empty world, so the camera should turn. Between the raw event and the meaningful action sits a routing problem, and it is the same shape as the one the inbound packet dispatcher solves: a single undifferentiated stream of events arrives, and each one has to reach exactly the one handler that should consume it, out of thousands of candidates.

What makes input harder than packet routing is that there is no opcode. A received packet arrives pre-tagged with a message type; an input event arrives tagged only with *what physically happened*, not *what it means*. "The left mouse button went down at (812, 440)" does not name a handler. The client has to compute the meaning (which frame is under that pixel, what that key is currently bound to) and only then does it know what to call. That computation, and the two quite different routes it takes for pointer events versus key events, is the subject of this chapter.

Two facts shape everything that follows. First, the raw input source is **SDL2**: the client does not read a hand-rolled Windows message pump, it pumps an `SDL_Event` queue on the main thread in the frame loop, exactly as any SDL application does (Certain). Second, the interface the events drive is the same taint-governed, addon-extensible UI the rest of this part of the book is about, so input routing is not a self-contained concern. The moment a keypress fires a bound Lua handler, it has walked straight into the guard's territory, and the binding layer is built with that in mind.

## The mechanism

A raw event leaving the SDL queue takes one of two routes, decided by what kind of event it is.

- **Pointer events** (mouse motion, button down/up, wheel) go through a *spatial* resolution: the client hit-tests the screen position against the frame tree to find the topmost interested frame, then fires that frame's relevant **script** handler. Anything no frame consumes falls through to the world.
- **Key and gamepad-button events** go through a *symbolic* resolution: the raw key plus its held modifiers is folded into a **key-token string**, that token is looked up in the binding tables, and the resolved command is fired.

Both routes ultimately reach the same Lua handler-invocation machinery (the push-a-registry-ref-and-pcall step this book's packet and taint chapters have already touched) but they arrive by completely different roads. We take them one at a time.

### The per-frame script spine

Before either route can fire anything, the client needs a uniform way to store and invoke the handlers an addon or the built-in UI attaches to a frame. Every frame can carry a set of **script handlers**, each tied to a named script type: `OnClick`, `OnMouseDown`, `OnKeyDown`, `OnEvent`, `OnLoad`, `OnGamePadButtonDown`, and dozens more. The spine that manages these has three parts (Certain).

**Names become ids through a table.** The script-type names are not compared as strings at fire time. At startup the client holds a flat array of script-type name strings (the widget script-type name table) and a name is resolved to a small integer *id* exactly once, by linear scan:

```
script_id(name):
    buf = lowercase(name)                 # normalize, in a 128-byte stack buffer
    for i in 0 .. 70:                      # 71 registered script types
        if strcmp(buf, script_type_name_table[i]) == 0:
            return i                        # the id IS the array index
    return NOT_FOUND                        # sentinel (71)
```

The id is simply the index into the name table. `OnClick` is id 0, and so on. This is the canonical name↔id map for the whole per-frame script system, and from here on the client speaks in ids, not strings.

**Handlers live in a side table keyed by object.** A frame's handlers are *not* stored as fields inside the frame struct. They live in a single global open-addressed hash table, keyed by the frame's object pointer. Looking a frame up in that hash returns a small array of handler nodes; each node carries the script-type id it answers to, a phase flag (normal handler versus a hooked post-handler), and — the payload — an integer reference into the Lua registry naming the handler closure. Storing handlers out-of-line like this keeps the frame struct itself lean and lets the engine attach, hook, and clear handlers through one uniform mechanism regardless of frame type.

**Invoking a handler is push-ref-and-pcall.** To fire a frame's handler of a given script type, the engine looks the frame up in the global hash, scans its node array for the node whose id matches, and then resolves the closure the same way every Lua callback in the client is resolved: it pushes the registry entry named by the node's reference onto the Lua stack from a dedicated interface-script handler table (the pseudo-index `0xffffd8f0`), pushes the arguments, and `pcall`s it.

```
fire_script(frame, script_id, args):
    header = global_handler_hash.lookup(frame)   # {node_array, count} or none
    if not header: return
    for node in header.node_array:
        if node.type_id == script_id and node.phase_ok:
            push_registry_ref(L, 0xffffd8f0, node.lua_ref)   # the handler closure
            push(args)
            pcall(L)
            return
```

That `0xffffd8f0` registry table is worth remembering: it is the *same* table the binding layer uses for Lua-bound keys, which is why both input routes converge even though they start apart.

One honest seam here. The *mechanism* above — the hash lookup, the node scan, the push-ref-and-pcall — is settled (Certain). The single top-of-stack call that the hit-test issues, conceptually `frame->RunScript(id, args)`, reaches the run step through the frame object's vtable rather than as a direct call, and that one virtual hop is an implementation detail beyond this discussion: a one-hop indirection into the settled invoke mechanism, not a mechanism in doubt. Where this chapter says "the frame's script fires," that is the step standing on the settled invoke mechanism across a single virtual dispatch.

### Route one: a pointer event hit-tests the frame tree

When a mouse event leaves the SDL queue, the client must answer a spatial question — which frame is under the cursor? — before it can fire anything. Frames form a tree with stacking order (strata and levels), and only frames that have opted in to mouse input are candidates. The client keeps, per mouse button, a small structure mapping that button to the regions currently relevant to it: the widget base class is the scriptable UI region, and the per-button mapping is a red-black tree whose node type is an in-house red-black-tree node over a mouse-button-to-region pair (Certain). The hit-test walks the frame tree in stacking order and finds the topmost *enabled* region containing the screen point.

```
on_mouse_button(button, x, y):
    region = hit_test(x, y, button)        # topmost mouse-enabled frame at (x,y)
    if region:
        fire_script(region, OnMouseDown_or_OnClick, ...)   # the per-frame spine
        if region consumed the event: return
    route_to_world(button, x, y)           # fell through — camera / movement / world
```

The script that fires is just an entry into the per-frame spine above: the hit-test produces a frame, the frame's `OnMouseDown`/`OnClick`/`OnMouseWheel` handler is invoked through the push-ref-and-pcall path, and a consuming frame stops the event there.

The honest boundary on this route is the hit-test *descent* itself. The structure is a per-button scriptable-UI-region red-black tree, and the mouse-capture manager is a specific component of the interface-script layer (Certain). The exact screen-xy → topmost-region walk — the strata and level descent that picks the one frame under the pixel — is an implementation detail beyond this discussion, left to the reader (Unverified). So this chapter states *what* the hit-test resolves against (the rb-tree, topmost enabled region) and *what* it then does (fire that frame's script, fall through on non-consumption), without narrating the inner descent.

### Route two: a key event resolves through the binding tables

A key event takes an entirely different road, because the meaning of a key is not spatial; it is a lookup. This route is settled end to end, and it is the more interesting of the two (Certain).

**The key becomes a token string.** The client does not route raw SDL scancodes to bindings. It normalizes a key event into a **key-token string** with the held modifiers folded in as a prefix — `"ALT-SHIFT-F1"`, `"CTRL-PADDUP"`, and so on. A dedicated resolver validates and parses such tokens against the key-token name pool (the `ALT`/`SHIFT`/`PAD…` modifier names and the terminal key names). Crucially, **the gamepad is not a separate device path**: a gamepad button folds into this very same key-token scheme (`PADDUP` and its siblings are just more key names in the pool), so one binding mechanism serves keyboard and controller alike. The one narrow step left out here is the first one — the raw SDL scancode plus live modifier state being assembled *into* that token string — an operating-system-facing detail beyond this discussion. Everything from the token string onward is established; only the scancode→token-name hop is left to the reader (Unverified).

**The token is looked up in two tiers of bindings.** The token string is the key into the binding tables. There are two tiers:

- a **base binding table**, a hash table keyed by the token string, holding the player's normal keybindings; and
- an **override stack**, a two-list priority structure layered on top, used for temporary rebindings (a vehicle UI, a special action bar) that must shadow the base binding while they are active and then cleanly revert.

The override structure is settled: each base binding node carries two intrusive list heads, a normal-override list and a higher-priority override list, and overrides are nodes of the type `TSList<OVERRIDEKEYBINDING>`, each tagged with the owner that installed it so they can be torn down by owner (Certain). Conceptually the consult order is priority override, then normal override, then the base binding: the highest-priority live binding for that token wins. (The *set* and *clear* sides of this two-tier stack are settled (Certain); the exact fire-time consult walk across the two lists is an implementation detail beyond this discussion, so the precise priority ordering is stated as the structure implies — Likely.)

**Resolving fires the command.** Once a token resolves to a command, the client runs it. The same C++ dispatcher is reached two ways — from a keypress, and from the Lua `RunBinding("COMMAND")` API, which is just a thin wrapper over it — so a script and a physical key hit exactly the same code. The dispatcher decodes the command by prefix:

```
dispatch_command(cmd, downUp, ctx):       # downUp: 0 = key-down, nonzero = key-up
    if cmd starts with "SPELL "  : cast by name  (honors SELFCAST / FOCUSCAST)
    if cmd starts with "SPELLID ": cast by id
    if cmd starts with "MACRO "  : run macro (by id or name)
    if cmd starts with "CLICK "  : click a named SecureActionButton frame
    else                         : look the action token up in the binding table,
                                   then fire its resolved command node
```

The `CLICK` case is its own small story: it resolves the named frame, checks a secure/forbidden flag on it, and then calls a method on the frame's vtable (a *down* slot or an *up* slot depending on the key phase) which is how a bound key drives a `SecureActionButton` without the key itself being allowed to decide the protected action. For the plain action-token case, the dispatcher finds the binding node and calls the terminal fire with the `"down"`/`"up"` phase string.

### The fire: native C or governed Lua

The terminal fire is the heart of this chapter, and it is where the two input routes and the taint model all meet (Certain). A resolved command node carries a **type tag**, and the fire branches on it:

```
fire_command(node, ctx, phaseString):
    if node.type == 0:                     # NATIVE command
        fn = *(node.target + fnptr_slot)   # a C function pointer
        fn(phaseString)                    # direct C++ call — e.g. MOVEFORWARD, JUMP

    elif node.type == 1:                   # interface-script / Lua binding
        push_registry_ref(L, 0xffffd8f0, node.target.lua_ref)   # same table as scripts
        enter_taint_context(ctx)           # capture aspect, set execution owner,
                                           # bump recursion depth
        pcall(L, phaseString)              # run the bound Lua closure
        leave_taint_context()
```

This is the whole point of the two-type design. **Hardcoded engine commands** — the movement keys, jump, screenshot, the things the engine owns — are **native C function pointers**, called directly with no interpreter involved. **Interface-script bindings** — anything an addon or the stock UI bound to a key — are **Lua closures**, and they are pushed from the exact same `0xffffd8f0` registry table that the per-frame script spine uses, then `pcall`ed. A bound key and a clicked frame end up running their handlers through identical machinery; they only differed in how they got there.

And the Lua branch does not run naked. Before the `pcall`, the fire sets up the taint execution context: it captures the current aspect context, records the execution owner, and tracks the Lua recursion depth, restoring all of it afterward. This is the bookkeeping the guard depends on: the interpreter always knows whose code is running when a bound key fires a closure, which is exactly what lets the taint gate (covered in this part's enforcement chapter) treat an addon-driven binding differently from the engine's own. The native branch needs none of this; a direct C function pointer is engine code by definition and cannot be tainted.

## Worked example: a keypress fires a bound action

Follow one real event end to end: the player presses **Alt+Shift+F1**, which their action bar has bound to a spell.

1. **SDL delivers the key.** The frame loop pumps the `SDL_Event` queue; a `KEYDOWN` arrives carrying the F1 scancode, with alt and shift live in the modifier state.

2. **The key becomes a token.** The modifier state and the key are folded into the token string `"ALT-SHIFT-F1"`. (This assembly step is the one OS-facing detail left to the reader; the token it produces, and everything after, are established.)

3. **The token is looked up.** `"ALT-SHIFT-F1"` is hashed and looked up — override stack first, then the base binding table. Suppose no override is active; the base binding resolves. It names a command.

4. **The dispatcher decodes the command.** The resolved command runs through the prefix dispatcher. For an action-bar spell bound via an interface script, the command is an action token, so the dispatcher looks it up and reaches the binding node, then calls the terminal fire with the `"down"` phase string (the key went down).

5. **The fire branches to Lua.** The command node's type tag is 1 (an interface-script binding, not a hardcoded engine command). So the fire pushes the bound closure from the `0xffffd8f0` registry table, enters the taint context (recording that this closure is running, capturing the aspect context) and `pcall`s it. The bound Lua runs; it is the action-button handler that ultimately requests the cast.

6. **The guard has the last word.** Because the fire entered a proper taint context, the interpreter knows the execution owner for everything that closure does. If that closure is clean interface-script code asking to cast a spell the player chose, the cast proceeds. If tainted addon code had tried to launder a programmatic decision through this binding, the taint gate at the protected cast operation is positioned to refuse it. The input layer's job ended at "run the bound closure under a known context"; whether the resulting action is *allowed* is the guard's decision, not input's.

Contrast the native path: had the player instead pressed the key bound to **MOVEFORWARD**, step 5 would branch the other way (type tag 0, a direct C function-pointer call, no interpreter, no taint context) and the character would start moving with no Lua involved at all. One binding table, one dispatcher, two kinds of fire.

## How it connects

**Upstream** sits the SDL2 event pump: the raw operating-system layer the client builds on, polled on the main thread each frame. Everything in this chapter assumes an `SDL_Event` already dequeued.

**Across** from it is the frame system itself. The hit-test resolves against the same frame tree the UI chapters describe, and the per-frame script spine is the same handler storage that `OnEvent` uses when the client's event bus — the mechanism that delivers things like the cooldown-update event from the **packet dispatcher** chapter — wakes a frame. An input-driven `OnClick` and a packet-driven `OnEvent` are stored and fired by the identical machinery; only their trigger differs. This is why the `0xffffd8f0` registry table keeps reappearing: it is the one place every frame handler closure in the client lives.

**Downstream**, the fire hands off in two directions. Native commands go into the camera, movement, and world-interaction layer, ultimately the world frame, which is itself registered as a frame named `"worldframe"` sitting at the base stratum, so "the world" is just the catch-all region that pointer events fall through to and movement commands target. Lua bindings and frame scripts hand off to the interpreter, and from there straight into the taint-governed world of this book's central arc: the **controlled-contexts** chapter is about the exact execution-owner bookkeeping the fire performs before its `pcall`, and the **enforcement** chapter is about what happens when a value that bookkeeping marked as tainted reaches a protected action. The override stack's taint-gating (insecure code is refused when it tries to rebind keys mid-combat) is a direct tie into that same enforcement model, from the binding side.

## What's open

The spine of this chapter is settled; three edges of it are implementation details beyond this discussion rather than mechanisms in doubt.

**The hit-test descent is left to the reader.** The per-button scriptable-UI-region red-black tree and the capture manager are settled (Certain), but the exact screen-xy → topmost-region strata/level walk is an implementation detail beyond this discussion. This chapter states the structure and the behavior (topmost enabled region, fall-through on non-consumption), not the step-by-step descent (Unverified).

**The scancode → token-name step is an operating-system-facing detail.** Everything in the key route from the token string onward is established (Certain). The single step left out is the first one: the raw SDL scancode plus live modifier state being assembled into the `"ALT-SHIFT-F1"` string, an operating-system-facing detail beyond this discussion. The *target* of that assembly is established from the consumer side (the resolver that validates such tokens, the binding table keyed by them); only the assembly itself is left to the reader (Unverified).

**The top-of-stack script-fire is one virtual hop.** The per-frame invoke *mechanism* — hash lookup, node scan, push-registry-ref, `pcall` — and the binding fire's native-vs-Lua branch are settled (Certain). The single call the hit-test issues to run a frame's script reaches the run step through the frame object's vtable, and that one virtual dispatch is an implementation detail beyond this discussion: it lands on settled machinery, left to the reader (Unverified).

None of these is a case of the client hiding its behavior; all three are ordinary implementation details beyond an otherwise settled spine. The load-bearing claim of the chapter — that a key resolves through a token and two tiers of bindings to a dispatcher whose terminal fire branches to either a native C function pointer or a taint-governed Lua closure — is settled (Certain).

## Design takeaway

**One fire, two kinds of consumer, selected by a type tag** — plus the discipline of entering a known execution context before handing control to the untrusted one. The client could have built two parallel input systems, one for engine commands and one for addon bindings. Instead it built a single binding table and a single dispatcher, and pushed the native-versus-scripted decision down to a one-field branch at the very last step. Engine commands pay nothing for the scripting machinery they do not use (a direct call, no interpreter, no taint bookkeeping); scripted bindings get the full governed path for free, reusing the exact registry and `pcall` plumbing that frame scripts already use. It is the same lean the packet dispatcher took — maximize sharing of the common machine, isolate the special case to a single cheap branch — applied to the seam where a human finger meets untrusted code.

The diagram below traces one raw input event from the OS queue through the route that resolves it to a binding, and shows the two binding types converging on the single terminal fire where the scripted branch meets the taint gate.

```mermaid
flowchart TD
    OS["OS event queue (SDL): key or mouse event dequeued on main thread"]
    OS --> KIND{"What kind of event?"}

    KIND -->|"pointer (mouse)"| HIT["Resolve target frame: hit-test screen x,y against the frame tree (Unverified: internal descent not walked)"]
    KIND -->|"key / gamepad button"| TOK["Fold key plus modifiers into a key-token string, then look up in binding tables (base then override stack)"]

    TOK --> RESOLVE["Resolved binding node carries a type tag"]

    RESOLVE --> FORK{"Type tag"}

    FORK -->|"hardcoded engine command"| NATIVE["Native C function pointer"]
    FORK -->|"scripted / interface-script binding"| SCRIPT["Lua handler closure (shared registry table)"]

    HIT -->|"always a frame script (Lua)"| SCRIPT

    NATIVE --> ENGINE["Direct C++ call: no interpreter, no taint bookkeeping"]
    SCRIPT --> CTX["Enter known execution context (owner, aspect, recursion depth), then pcall the closure"]

    CTX --> GATE["Taint gate decides allowed vs refused (enforcement chapter)"]
```

The two routes converge on the same Lua invoke machinery (push a shared-registry ref and pcall), but only the key route passes through the native-vs-scripted type-tag fork: a pointer hit always fires a frame's Lua script, never a hardcoded native command. The native branch (key route only) is a direct C++ call with no interpreter and no taint bookkeeping; the scripted branch (both routes) enters the governed execution context before the pcall and leads into the taint gate. The pointer route's "resolve target frame" step is drawn as one node and marked Unverified because the chapter treats the internal screen-position-to-topmost-frame descent as located but not walked; the type-tag fork and the scripted/native split are settled.



# Scripts, Hooks, and the Life of a Click


*A widget's behavior is a bag of named Lua handlers the engine can install, wrap, and fire; this chapter follows how those handlers are set, how hooks chain onto them, and how the secure-execution gate decides, at the protected moment, whether the code currently running is even allowed to drive the action a click asks for.*

## Why it exists

The previous chapter left a key pressed and a bound closure running under a known execution context; the packet-dispatcher chapter left an inbound message firing an `OnEvent` into the same per-frame handler machinery. Both roads end at the same place: a frame has a handler, and something wants to run it. This chapter is about that handler's whole life: how it got attached, how a second party can wrap it without destroying the first, and what happens at the one moment that actually matters for safety, when the handler, or the chain of them, tries to make the client *do* something protected.

The tension is specific. The client's entire interface is extensible by untrusted addon code. An addon can attach a script to almost any frame, can wrap the stock UI's own handlers to observe or augment them, and can bind keys to its own Lua. That openness is the whole point of the addon system, and it is also exactly the surface an exploit would use to turn a human's single keypress into an automated decision the human never made. So the client needs two things that pull against each other: a handler system flexible enough that addons can hook anything, and a hard gate that stands between "some Lua ran" and "a protected action fired," keyed on *whose* code is running at that instant. Scripts and hooks are the flexible half; the secure-execution gate is the hard half. The life of a click is where they meet.

## The mechanism

### Installing a handler: SetScript

Every frame carries a set of named script handlers — `OnClick`, `OnMouseDown`, `OnEvent`, `OnLoad`, and dozens more. The per-frame script spine that stores and fires them is the subject of the input chapter; here we pick it up at the installation seam, the native routine behind the Lua `:SetScript` and `:HookScript` methods.

That routine does three things. First it resolves the script-type *name* to a small integer id by the linear-scan lookup the input chapter described: `OnClick` becomes an index into the widget script-type name table, and from there the system speaks in ids, not strings. Second it takes the Lua body the caller supplied and wraps it in a template selected by that script id, then compiles the result into a closure. The template is not one fixed string: there is a family of them, one per script type, each of the form `"return function(<args>) %s end"` with the argument list that script type is defined to receive. A handler installed for a bare event gets `"return function(self) %s end"`; `OnClick` gets `"return function(self,button) %s end"`; `OnEvent` gets `"return function(self,event,...) %s end"`; `OnUpdate` gets `"return function(self,elapsed) %s end"`, and so on. Wrapping the body against the template for its id is what guarantees every handler of a given script type has the same shape: it always receives `self` plus exactly the arguments that script type carries. Third it stores the compiled closure as a reference into the Lua registry, keyed by the script-type id, in the frame's handler record.

```
set_script(frame, name, body, mode):
    id      = lookup_script_id(name)          # "OnClick" -> small integer index
    template = wrap_template_for(id)          # per-script-type: self + that event's args
    source   = format(template, body)         # e.g. "return function(self,button) <body> end"
    closure  = lua_compile(source)
    ref     = lua_registry_store(closure)     # an integer handle into the registry
    insert_or_update(frame, { id, ref, flags }, mode)
```

The record the routine upserts is a small `{ id, registry-ref, flags }` triple, inserted into the frame's per-object script vector (replace in place if that id already has a handler, append otherwise). This is the storage shape (Certain): handlers do not live as fields inside the frame struct, they live in a side table keyed by the frame, and the payload is always a registry reference to a compiled closure.

Two details of this install matter for what follows. The routine takes a mode selector — a parameter that is zero for `SetScript` and non-zero for `HookScript`. And the store path deliberately records *taint provenance* alongside the handler: as it writes the registry slot it reads the addon-execution state and saves the current aspect context, so the stored handler carries a record of whether it was installed by addon (tainted) code or by the engine. That provenance is the hinge the secure gate will later turn on.

### Wrapping a handler: HookScript and the two-upvalue closure

`SetScript` replaces; `HookScript` wraps. The distinction is the whole reason addons can cooperate rather than clobber each other. If two addons both want to react to a frame's `OnClick`, the second must not overwrite the first — it must run *in addition* to it. That is what hooking provides, and the mechanism is a small, proven piece of closure machinery.

When the install routine runs in hook mode, instead of simply storing the new closure it builds a **C closure with two upvalues** and stores *that* as the handler. The two upvalues are the two things the wrapper needs to do its job: the previous handler (whatever was already installed for this script type) and the new handler the caller just supplied. The two-upvalue wrap is settled (Certain); the firing order it implements — original first, then the new handler, the documented hook-chain semantics — is the pre/post chain (Likely). A third hook wraps the whole pair the same way, producing a chain of "call everything before me, then call me."

```
hook_script(frame, name, new_body):
    prior     = current_handler(frame, id(name))   # may itself be a hook wrapper
    new_fn    = compile(new_body)
    wrapper   = make_c_closure(HOOK_TRAMPOLINE, upvalues = [prior, new_fn])
    store(frame, id(name), wrapper)

# the trampoline body, each time the frame's script fires:
HOOK_TRAMPOLINE(self, args...):
    prior(self, args...)      # upvalue 1: run what was already there (its own chain)
    new_fn(self, args...)     # upvalue 2: then run the hook
```

Because the prior handler captured as the first upvalue may itself be a hook wrapper, this composes: each `HookScript` call snapshots the current head of the chain into an upvalue and becomes the new head. Firing the head walks the whole chain original-first. The install routine also guards against degenerate cases — it carries explicit diagnostic strings for a handler that already exists under a given name and for an inheritance pattern that would cause duplicate calls — which tells us the chain is meant to be well-ordered and not silently doubled.

The important property is that the chain is *just closures in the registry*. There is no special hook list structure; a hook is a closure that closes over the thing it wraps. Clearing the frame's scripts drops the registry references and the whole chain is collected. This is a clean, language-native way to get cooperative extension out of a plain handler slot.

### The gate: who is allowed to drive a protected action

Flexibility on the handler side is only safe because of a hard check on the action side. The client marks certain operations and certain frames as protected: casting a spell, targeting a unit, moving an action button, the things that, if an addon could trigger them programmatically, would amount to botting. The question the client must answer at every one of those moments is not "is this frame secure?" in the abstract, but "is the code *currently executing* allowed to do this right now?" That is a question about execution context, not about the object alone.

The client answers it with a single global and a one-line predicate. There is a process-global pointer that names the addon Lua state currently executing — call it the addon-execution state. When the engine itself is running (a native click dispatch, the frame loop, a C callback), that pointer is **null**: no addon is on the stack. When addon Lua is running, the pointer is **non-null** and names which state. The secure-execution gate reads exactly this:

```
is_access_allowed_in_current_context(obj):
    if addon_execution_state == NULL:
        return ALLOWED            # engine / secure context — nothing to taint it
    # else: addon code is executing. fall through to the taint rules:
    #   consult the object's forbidden-aspect state against the active
    #   forbidden-mode bytes; deny if a set aspect is in a denying mode.
    ...
```

The first line is the whole thesis of the click's life. **Null addon-state means engine context, and engine context is allowed.** A click that the engine dispatches natively, not through an addon's Lua, reaches the gate with that pointer null and sails through. Addon code reaching the same gate arrives with the pointer non-null and is subject to the taint rules: the gate then checks the object's forbidden/secret aspect state and can refuse the access, emitting the "attempt to access forbidden object from code tainted by an AddOn" error on a denial.

This is not an isolated check: the *same* global, used with the *same* null-means-allowed polarity, is the pointer the taint enforcement gate keys on elsewhere in the client (Certain). Two independent sites — the forbidden-object access check in the interface-script layer and the core taint binary-operation check — read that one addon-execution state the same way. The deeper mode logic (how forbidden aspects, secret values, and per-argument access modes are evaluated once the context is addon code) belongs to the taint chapters: **Controlled Contexts** for how the execution owner is tracked and **Enforcement** for what the gate does with a tainted value. This chapter only needs the gate's front door: the null check that lets a native action through and stops an addon-driven one at the threshold.

There is a companion surface around this gate worth naming, because it is what makes "protected" a spectrum rather than a single bit. Frames carry a layered set of access controls: an aspect can be marked *secret* (that one named attribute is hidden, the rest of the frame readable), the frame's values can be marked secret in *bulk*, the frame can be marked wholly *forbidden* to addons, and access can be *context-restricted* so the same frame is reachable in some execution contexts and not others. Addons can declare their own attributes secret to opt into protection; a frame can even declare that it *refuses* secret-value propagation. These are the knobs the gate consults once it has decided the context is addon code. The gate's job is to pick the right question; this surface is the set of answers a frame can carry.

## Worked example: a secure action button click

Put the pieces together on the path the input chapter handed us. A player has bound a key to `CLICK SomeActionButton`. The binding dispatcher, reaching the `CLICK` case, resolves the named frame (a `SecureActionButton`) checks its secure flag, and calls a down-or-up slot on the frame's vtable depending on the key phase. That call is the native click. Here is the life of it:

1. **The key fires the binding, natively.** The binding dispatcher's `CLICK` branch is C++: it is the engine invoking the button, not an addon's Lua pushing it. So at this instant the addon-execution state is null: no addon Lua is on the stack driving this.

2. **The secure button's click runs in engine context.** Because the engine made the call natively, whatever the button does to read its secure attributes and dispatch its action happens with the addon-execution state still null.

3. **The protected action hits the gate.** When the dispatch reaches a protected operation, the secure-execution gate runs. It reads the addon-execution state, finds it null, and returns *allowed* on its first line. The action proceeds.

Now contrast the attack the gate exists to stop. Suppose an addon tries to make the same button act by calling into it *from Lua* — programmatically, mid-combat, deciding on the player's behalf. Now the addon's Lua state is on the stack, so the addon-execution state is non-null. The protected action reaches the same gate, the null check fails, the taint rules engage, and the forbidden/secret state of the target refuses the access. The human-driven native click and the addon-driven programmatic one travel toward the same action and are told apart by exactly one pointer: who was executing.

That is the settled spine of the click's life: binding dispatch, native invocation, null-context gate, allow (Certain). What the secure button does *between* steps 2 and 3 — the body that reads the `type`, `spell`, and `macrotext` secure attributes and turns them into a specific protected action — is **not established** (Unverified). The gate it must pass and the context it runs in are settled; the dispatch body between them is an open question this chapter will not narrate by guessing.

## How it connects

**Upstream** is the input chapter. The binding dispatcher's `CLICK` case is the thing that reaches the `SecureActionButton` natively, and the per-frame script spine — name-to-id lookup, the object-keyed handler table, the push-registry-ref-then-pcall invoke — is the storage this chapter's `SetScript` and `HookScript` write into. The packet dispatcher chapter feeds the same spine from the other side: an inbound message firing an `OnEvent` runs a handler stored exactly the way `SetScript` stored it. One handler table, several triggers.

**Downstream and alongside** are the taint chapters. The provenance that `SetScript` records at store time, and the addon-execution state the gate reads at fire time, are both the taint model's machinery seen from the script side. **Controlled Contexts** covers how the execution owner is set and cleared as code enters and leaves Lua; **Enforcement** covers the deeper gate logic, the forbidden-aspect and secret-value evaluation that this chapter deliberately stops short of. This chapter is the seam where those mechanisms touch a concrete user action; it names them and hands off rather than re-walking their internals.

## What's open

The SecureActionButton dispatch body is the gap to name first, since the worked example stops exactly at it. The gate the click passes and the null-context it runs in are settled (Certain). The body that reads the button's secure attributes and dispatches the actual protected action is a genuine open question (Unverified). This chapter names that action by its effect ("drive the protected action") and declines to describe its internals, because they are not established.

**The top-of-stack script fire is a one-hop virtual gap.** The invoke *mechanism* (hash lookup, node scan, push the registry reference, pcall) and the hook trampoline's two-upvalue chain are settled (Certain). The single call the hit-test or event bus issues to run a frame's script reaches the run step through the frame's vtable, and that one virtual dispatch is an implementation detail beyond this discussion: it lands on settled machinery, left to the reader (Unverified). This is inherited from the input chapter and noted again here for honesty.

**The vtable slots are established for this gate, not generalized.** The gate reaches the object's "is-forbidden" and "may-run-protected" predicates through specific vtable slots, settled at this site (Certain). Whether those are the same slots across every frame class, rather than just the one here, is an open question about the frame base-class vtable (Unverified). Nothing here should be read as claiming the slot numbering is universal.

## Design takeaway

**Separate the flexible half from the hard half, and put the hard half at the action, not the actor.** The handler system is maximally permissive: any frame can hold any script, hooks chain by closing over what they wrap, and it is all just references in one registry. None of that flexibility is dangerous, because none of it decides anything; it only arranges *which* code runs. The decision that matters is deferred to a single predicate at the protected action, and that predicate asks one question: is addon code on the stack right now? A human's native click answers no and proceeds; an addon's programmatic push answers yes and is judged by the taint rules. By keying safety on execution context at the moment of action rather than trying to constrain the sprawling handler system up front, the client gets to keep the extensibility and still draw a hard line exactly where it counts.



# The Event System


*The game is forever announcing that something changed — a unit took damage, a bag filled, a spell came off cooldown — and the event system is the switchboard that carries each announcement from wherever it happened to whichever pieces of the interface asked to hear about it.*

## Why it exists

The interface has a standing problem: most of what it needs to react to does not originate in the interface. Your health drops because the server said so. Your bags change because you looted a mob three rooms away. A quest completes, a zone changes, a group member comes online. These are facts about the *game*, surfacing from the network layer, the object model, the world simulation, and dozens of unrelated interface pieces each care about some subset of them. A unit frame cares about the health of its unit. A bag addon cares about inventory changes. A boss-timer wants combat start and end. None of them should have to poll; none of the code that *produces* these facts should have to know, or hard-code, the full list of who wants to be told.

That is a classic publish/subscribe problem, and the client solves it the classic way: a named-event bus. Producers raise a **named game event** — the unit-health-changed event, the bag-contents-changed event, the entering-world event, and hundreds more — without knowing or caring who is listening. Consumers *subscribe* to the events they care about by name. The bus sits in the middle and does the matching: when an event fires, it finds exactly the set of listeners that registered for that event and runs each one. The producer is decoupled from the consumer; adding a new addon that cares about the bag-contents-changed event costs the code that fires it nothing.

Seen from above, the bus is the one hub the whole client talks through: every producer of game facts raises names into it, and every interested piece of the interface subscribes out of it, with neither side ever naming the other.

```mermaid
flowchart LR
    subgraph producers["Producers (raise named events)"]
        P1["combat"]
        P2["movement"]
        P3["inventory / bags"]
        P4["spellcast"]
        P5["chat"]
        P6["group roster"]
        P7["zone / world state"]
    end

    subgraph bus["The event bus (hashed-event-id registry)"]
        B1["event name hashed to an event id"]
        B2["id maps to that event's listener list"]
        B1 --> B2
    end

    subgraph subscribers["Subscribers (registered for events)"]
        S1["unit-frame handler"]
        S2["bag-addon handler"]
        S3["chat-window handler"]
        S4["map / minimap handler"]
        S5["boss-timer addon handler"]
    end

    P1 --> B1
    P2 --> B1
    P3 --> B1
    P4 --> B1
    P5 --> B1
    P6 --> B1
    P7 --> B1

    B2 --> S1
    B2 --> S2
    B2 --> S3
    B2 --> S4
    B2 --> S5
```

Producers do not know subscribers; both sides meet only at the hashed event id in the middle, and that indirection is the entire point of the bus. The detailed mechanism of a single fire — how one event id reaches one listener list and is walked safely — is the next section's diagram; this one is the whole nervous system at a glance.

Be precise about which "events" this chapter is about, because the client has two separate things that both get called events, and conflating them is the easiest mistake to make here. **This chapter is about game events**: the named announcements above, delivered through the bus this book calls *the UI event bus*. It is **not** about the per-frame *script handlers* — `OnClick`, `OnMouseDown`, `OnEnter` — that fire when a specific widget is interacted with. Those belong to a frame, are keyed by the frame's object and a script-type id, and are dispatched through an entirely different table and a different hash; the input chapter covers them. The two systems even meet in one place: a frame's `OnEvent` script handler is what *runs* when a game event the frame subscribed to is delivered. But the subscription-and-delivery machinery — how a frame comes to be on the list for the unit-health-changed event in the first place, and how the bus finds that list when the event fires — is this chapter's subject, and it is a different mechanism entirely.

## The mechanism

### The bus is a map, not a dispatcher

The single most important fact about the event system is structural, and it is tempting to get it wrong, so the correction belongs up front. There is **no central "fire" function** that every event flows through, no one routine that receives an event id, switches on it, and calls the right code. (It is easy to mistake an unrelated function for such a dispatcher — a Lua helper for unit-token arguments, or the realm-connection singleton — but neither is the event bus. There is no central dispatcher to describe, because there isn't one.)

What there *is* is a map. The event system is **the UI event bus**, and its heart is a hash map from event id to a list of listeners. Its internal structure is an event-listener type, an event-listener-list type, and a deferred-registration type, keyed by an event-id enum. The whole thing reduces to a familiar shape:

```
listener_map : hash_map< event-id , list-of-listeners >
```

Each event id maps to its own small list of listeners. Subscribing is "add me to the list for this event." Firing is "walk the list for this event and run each entry." There is no monolithic switch; there is a lookup followed by a walk. That is the design, and everything else is detail hung off it.

Both halves — a frame subscribing and an event firing — meet at the same key, the hashed EventID, which is what makes the bus a map rather than a dispatcher:

```mermaid
flowchart TD
    subgraph reg["Registration (Frame:RegisterEvent)"]
        R0["Frame:RegisterEvent(name)"] --> R1["name hashed: MurmurHash3-x64-128, h1 word = EventID"]
        R1 --> R2["RegisterListener: look up the EventID's listener list"]
        R2 --> R3["dedup scan by token; append frame+handler"]
    end

    F0["an event fires by name"] --> F1["name hashed: MurmurHash3-x64-128, h1 word = EventID"]
    F1 --> KEY{{"the hashed EventID is the map key"}}
    R3 -.adds frame to this id's list.-> KEY
    KEY --> F2["look up the listener list for that EventID"]
    F2 --> F3["for each registered frame/handler in the list"]
    F3 --> F4["invoke via the push-ref + pcall spine"]
    F4 --> F5["the frame's registered OnEvent script runs"]
    F3 -.invoke loop not head-pinned (Unverified).-> F4

    classDef open stroke-dasharray:5 5;
    class F4 open;
```

The dashed edge marks the one open boundary: the per-event list, its hashed key, and the register/dispatch model are settled (Certain), but the exact routine that performs the invoke loop is an open question (see *What's open*). Everything else is detail hung off this map.

### Keying the map: the shared MurmurHash3 finalizer

The map is a **chained hash map**: event ids hash to buckets, each bucket holds a chain of nodes, and a node carries its event id and that event's listener list. The index into the bucket array is the hash masked against the bucket count, which is always a power of two, so the mask is a cheap `& (count − 1)` rather than a modulo.

The hash itself is not a bespoke throwaway. It is the **MurmurHash3 finalizer**: the 64-bit avalanche step from MurmurHash3's 128-bit variant, the same primitive the client reuses elsewhere for its data caches. Conceptually:

```
bucket_of(event_id):
    h = event_id
    h = (h >> 33 XOR h) * C1          # two avalanche rounds with
    h = (h >> 33 XOR h) * C2          # the MurmurHash3-x64-128 constants
    h =  h >> 33 XOR h
    return h & (bucket_count - 1)
```

The two multiplier constants are the genuine MurmurHash3 finalizer constants, the same ones the client's standing-data row cache uses to key its own lookups (Certain). The reuse is the interesting part: the event table and the data-row cache share one hash primitive. It tells you the engine has a single blessed hashing building block and keys most of its internal maps with it, rather than hand-rolling a hash per subsystem.

The map grows itself. Each node is a fixed-size allocation, and the map tracks a node count, a bucket count, and a load-factor threshold. When the ratio of nodes to buckets crosses that threshold, the map rehashes into twice as many buckets. This is ordinary open-coded chained-hash-map maintenance; the point for us is only that the event table is a real, self-sizing hash map, not a fixed array of well-known events.

### Each event's listener list

Inside a bucket node, an event's listeners live in a contiguous vector, the event-listener-list. Each entry is a pair: the listener's identifying **token** and the **handler** it resolves to. The vector carries the usual trio of base pointer, count, and capacity, and it grows by the client's standard policy (roughly one-and-a-half times, reallocating and copying when it fills). Nothing exotic; it is the client's general-purpose vector, specialized to listener entries.

Alongside the per-event lists, the client keeps one **global flat listener vector** of every listener across all events. The unregister path walks both — the global vector and the per-event map — to make sure a listener being torn down is removed everywhere it appears. For the purposes of understanding delivery, the per-event list is the one that matters: that is what gets walked when an event fires.

### Subscribing: register, with a dedup

Subscribing to an event is handled by the `RegisterListener` routine. Stripped to its logic, and ignoring for one moment the re-entrancy guard that is the subject of the next section, it does exactly what you would expect of "add me to the list for this event," plus one refinement:

```
register(event, token, handler):
    list = listener_map[event]            # find or create the event's list
    for entry in list:                    # dedup scan
        if entry.token == token:
            entry.handler = handler        # already subscribed: just update
            return
    list.append( {token, handler} )        # otherwise append, growing if full
```

The dedup scan is the refinement. A listener is identified by its token, and registering a token that is already present does not add a second copy — it updates the existing entry's handler in place. Subscribing to the same event twice with the same token is idempotent, not duplicative. Unsubscribing is the mirror image: the `UnregisterListener` routine finds the listener by token and removes it with a swap-to-last (move the last entry into the freed slot, drop the count), the cheap removal that is correct precisely because listener order within an event's list does not matter.

### The re-entrancy problem, and the deferral guard

Here is the subtlety that makes the event system more than a textbook pub/sub, and (importantly) the part that lets us say something firm about how dispatch actually works.

When an event fires, the bus walks that event's listener list and runs each handler. But a handler is arbitrary code, much of it third-party addon code, and a handler is entirely within its rights to *change its subscriptions while it runs*. A handler for the entering-world event might register for the unit-health-changed event now that the player is in the world; a handler that just did its one-time setup might unregister itself. Either way, the handler is asking to mutate a listener list — possibly the very list the bus is in the middle of walking. Growing that vector (which can reallocate and move it) or swap-removing an entry out from under an active iteration is the classic way to corrupt a walk: you skip an entry, run one twice, or follow a dangling pointer.

The client guards against this, and the guard is a settled piece of the design (Certain). Each listener list carries a **deferral flag**, a lock field that is raised while that list is being dispatched. Registration consults it first:

```
register(event, token, handler):
    list = listener_map[event]
    if list.deferral_flag == 0:           # not dispatching: safe to mutate directly
        ... dedup scan + append, as above ...
    else:                                  # mid-dispatch: do NOT touch the live list
        deferred_queue.add( event, token, handler, op = REGISTER )
```

When the flag is clear, registration mutates the live list directly. When the flag is raised, meaning the bus is currently walking this list, registration does **not** touch the list. Instead it appends a small record to a separate **deferred-registration queue**: `{token, handler, opcode}`, where the opcode distinguishes a deferred *register* (op 0) from a deferred *unregister* (op 1). Unregistration does the same thing: mid-dispatch, it enqueues a deferred-unregister rather than swap-removing from the live list. The mutation is *remembered, not applied*. Once the dispatch unwinds and the flag clears, the queue is drained and the remembered register/unregister operations take effect against the now-quiescent list.

The deferred queue is itself a vector — of fixed-size three-field entries, the token, the handler, and the opcode — and it does one more clever thing: it cancels redundant pairs. If, during a single dispatch, a listener defers a *register* and then a *remove* of the same token (or vice versa), the second request finds the first already queued, sees the opcodes disagree, and annihilates the pair with a swap-to-last — rather than queuing two operations that would cancel anyway. A register followed by its own unregister, both arriving mid-dispatch, leaves the list exactly as it was.

```
deferred_queue.add(event, token, handler, op):
    for e in queue:
        if e.token == token:
            if e.op == op:  return        # duplicate request: ignore
            else:           cancel(e);     # register vs unregister: annihilate the pair
                            return
    queue.append( {token, handler, op} )  # new: enqueue it
```

The whole guard is one branch on the list's deferral flag plus a drain when it clears:

```mermaid
flowchart TD
    A["register or unregister a listener"] --> B{"is this list's deferral flag raised?"}
    B -- "no (not dispatching)" --> C["mutate the live list now (dedup-append, or swap-remove)"]
    B -- "yes (bus is walking this list)" --> D{"same token already in the deferred queue?"}
    D -- "no" --> E["enqueue token, handler, opcode"]
    D -- "opposite opcode" --> F["annihilate the pair (swap-to-last); nothing to apply"]
    D -- "same opcode" --> G["ignore the duplicate request"]
    H["dispatch of this list finishes; flag clears"] --> I["drain the deferred queue: apply each remembered register or unregister"]
    I --> C
```

### What the guard proves about dispatch

This matters for a reason beyond its own correctness. The deferral machinery is **re-entrancy protection for a loop**, and you do not build re-entrancy protection for a loop you never run. Its mere existence is what lets us state the dispatch model with confidence even though the exact routine that walks the listeners is an open question:

- fire an event → look up its listener list in the map,
- raise that list's deferral flag,
- walk the list and invoke each listener,
- clear the flag,
- drain the deferred queue, applying the register/unregisters that accumulated during the walk.

Every step of that is implied by the surrounding machinery. The flag field exists on each list; the register and unregister routines both branch on it; the deferred queue exists, is structured for exactly register/unregister operations, and cancels pairs the way a drained-after-dispatch queue would want to. The *shape* of dispatch is settled by its guardrails (Certain). What is not nailed down is the exact invoke loop itself (more on that in the boundary section) but the model is not speculation; it is the only model the guard is built to serve.

## Worked example: a unit frame and the unit-health-changed event

Follow a single subscription from the call that creates it to the handler it eventually runs. A unit frame (say, your target frame) wants to recolor its health bar whenever the target's health changes. In the interface's terms it registers the frame for the unit-health-changed event and gives the frame an `OnEvent` script that reads the new health and repaints.

What that registration does, underneath, is a register-listener call into the UI event bus. The event name for the unit-health-changed event resolves to its event id; that id is run through the MurmurHash3 finalizer to pick a bucket; the map finds (or creates) the listener list for that event; the dedup scan confirms this frame's token is not already there; and the frame's entry (its token and the handler that will fire its `OnEvent`) is appended to the list. The frame is now a subscriber. Nothing in the code that produces health updates had to learn about this frame.

Later, the server tells the client your target lost health. Somewhere in the object model that change surfaces as a fired unit-health-changed event. The bus looks the event up in its map, finds the listener list, raises that list's deferral flag, and walks the entries, one of which is your target frame. Walking it runs the frame's `OnEvent` handler, which is where the two event worlds meet: the game-event delivery lands in the frame's per-frame *script* handler (the mechanism of the input chapter), and that Lua runs and repaints the bar. If that handler, in the course of running, decided to register or unregister something, the raised flag would route the change into the deferred queue to be applied after the walk, so the frame never corrupts the list it is being dispatched from. The flag clears, the deferred queue drains, and the frame is ready for the next unit-health-changed event.

The honest edges of this trace: the *subscription* half (name to id to hashed bucket to deduped append) is settled (Certain). The *delivery* half is settled in its model (lookup, guarded walk, drain) by the deferral machinery, but the precise routine that performs the walk is the one open item, flagged below (Unverified).

## How it connects

**It is drained by the execution loop.** The event system does not run itself. The per-frame pump described in the execution-loop chapter is what drains the bus each frame — "run every listener for each event that fired" is a step inside that pump. This chapter is the structure of the bus; that chapter is the beat on which it is drained. The two are deliberately kept apart: here we care how a listener gets onto a list and how the list is walked safely, not how often the walk happens.

**It delivers into the per-frame script system.** The subscription is a UI-event-bus listener; the *payload* that runs on delivery is usually a frame's `OnEvent` script handler, which lives in the entirely separate frame-keyed script table the input chapter describes. A game event's final mile is a per-frame script dispatch. The event system's job ends at "run the listener"; what the listener does — pushing a Lua closure and calling it — is the script system's job.

**Its producers are everywhere upstream.** The network layer, the object model, and the world simulation are the ones firing the named events this bus carries. The packet-dispatcher and world-model chapters describe where the unit-health-changed and bag-contents-changed events and the rest originate; from the event system's point of view those are just producers raising names, and the bus neither knows nor cares which subsystem raised one.

## What's open

**The exact invoke loop is an open question.** This is the one genuine gap, and it must not be smoothed over. Everything above — the hashed listener map, the MurmurHash3 key, the listener vector, register and unregister, and the deferral-and-drain guard — is settled (Certain). What is *not* cleanly established is the standalone routine that actually walks a listener list and invokes each handler on fire: it sits inside the body of a larger routine rather than as a distinct, named entry, so the exact invoke loop is not pinned down (Unverified). The honest statement is the one the execution-loop chapter also makes: the client fires events through the UI event bus and dispatches them with a re-entrancy-safe drain. *That* is settled, by the guard that could only exist to serve a dispatch; the exact step-by-step of the invoke loop is an open question. This chapter describes dispatch by its settled behavior and never claims a specific fire function it cannot show.

**The global-versus-per-frame split is not fully mapped.** The interface distinguishes an event registered globally from one registered against a specific frame (the `Frame:RegisterEvent` path), and there is native-side filtering that narrows some registrations: a unit-event registration that restricts delivery to a particular unit token, so a frame watching your target is not woken for every unit's health change. How that global/per-frame distinction is represented in the listener map, and exactly how the unit-token filtering gates delivery, are open questions (Unverified). The *subscribe-and-dispatch* mechanism is established (Certain); this refinement of *which* listeners a given fired event actually reaches is left for later.

## Design takeaway

**Publish/subscribe with the loop's safety built into the subscription path, not the dispatch path.** The naive version of a named-event bus is a map of lists plus a walk, and it breaks the first time a listener edits the list it is being dispatched from. This client's answer is not to forbid that (addon code will do it, and should be allowed to) nor to copy the list before every walk (wasteful, every frame). It is a single per-list flag and a small deferral queue: the walk raises the flag, mutations during the walk are remembered instead of applied, and the queue drains when the walk finishes, even cancelling register/unregister pairs that would have been churn. The cost is one branch on every register and a tiny queue; the payoff is a bus that arbitrary, re-entrant third-party handlers cannot corrupt. It is the same instinct as the rest of the client's design around untrusted code: assume the handler will do the awkward thing, and make the awkward thing safe rather than illegal.



# From Click to Command


*When a player presses a bound key and a spell leaves for the server, something has to turn a Lua function call into an outbound command on the wire. This chapter follows that first hop — from the Lua name a player's action invokes to the native send entry — the exact mirror image of the inbound dispatcher.*

## Why it exists

Everything the player does that the server needs to know about — casting, moving, looting, talking to a quest giver — begins as an action inside the client and ends as a client-to-server message on the realm connection. The inbound dispatcher chapter followed a message the other way: a decoded server-to-client message arriving with its opcode already in hand, routed to the one subsystem that claimed it. The outbound path is that story run backwards, and it has a different hard problem at its mouth.

The inbound stream arrives pre-tagged: each message already carries an opcode naming its type, so routing is "which handler owns opcode *N*." Outbound has no such luxury at the origin. What the client starts with is not a message at all; it is a *player action expressed in Lua*. An action bar button, when clicked or triggered by a bound key, ultimately runs a Lua C-API call such as the cast-spell-by-id call with a spell id. That call is a name and some arguments. It is not an opcode, not a struct, not bytes. Somewhere between "Lua called the cast-spell-by-id call with a number" and "a client-to-server message is queued for the socket," the client has to cross from the scripted, player-facing world into native code that knows how to build and send a real command. That crossing is the subject of this chapter. We call it the *origin hop*: the single step where a Lua name becomes a native command-builder invocation.

Two things make the hop worth a chapter of its own. First, it is the seam where the untrusted, addon-extensible scripting layer meets the engine's authoritative networking, the same seam the taint model (covered in this book's enforcement arc) exists to police, approached now from the sending side rather than the deciding side. Second, it is the subtlest leg of the outbound story. The transport leg — the serializer, the socket write — is the straightforward part; how a specific player action actually reaches that transport is the question this chapter answers, for the direct case, concretely, and it is careful to tell only the part that is settled.

## The mechanism

### Lua names resolve through a pair-table, not a hash

The client exposes hundreds of C-API functions to Lua — the cast-spell-by-id call, the cast-spell-by-name call, and their siblings among them. A Lua script calling one of these needs to reach the native function that implements it. The client registers these bindings as a flat table of `{name, handler}` pairs: a block of fixed-stride entries, each holding a pointer to the function's name string and a pointer to its native handler. Resolving a name to its implementation is a direct read out of that table: the entry whose name pointer matches is the one whose handler pointer you call.

```
# registration (startup): a flat array of fixed-size entries
lua_api_table = [
    { name = "...",               handler = <native fn> },
    { name = "<cast-spell-by-id>", handler = <cast-by-id handler> },  # one real entry
    { name = "...",               handler = <native fn> },
    ...
]

# resolve (call time): name -> native handler is a table read
handler = lua_api_table.find(name).handler
```

This is one of two registration mechanisms the client uses to bind Lua to native code (the other, a code-registered path, lives elsewhere); the C-API functions this chapter cares about use the pair-table form. The important property for our story is that the binding is *concrete and static* (Certain): the cast-spell-by-id call resolves to exactly one native handler, and that linkage is a plain pointer pair sitting in the client's data, not a runtime computation. The first link in the chain is therefore fixed, not a thing the client decides at call time.

### The handler validates, resolves, and builds

The native handler a Lua C-API call lands in follows a recognizable three-beat shape before it ever touches the network: **validate the argument, resolve the entity, build the request.**

That handler is itself a thin wrapper. Its entry is standard and clean — a normal function prologue, a big stack frame — while its body is control-flow-obfuscated, the same carving-and-flattening the client applies throughout. What matters for the mechanism is the entry window, which carries the argument gate, and the handler's real callees, which carry the work.

The first beat is the **argument gate**. Before doing anything, the handler asks the Lua state whether argument one is a number. In this client's Lua fork that check is a single native call that inspects the value's type tag; a spell id has to be a number, and a non-number argument bounces the call out of the main path immediately.

```
cast_spell_by_id_handler(L):        # the native handler the pair-table binds
    if not lua_isnumber(L, 1):      # arg-1 type gate (type tag == number)
        return                      # not a number -> off the main path

    spellID = lua_tonumber(L, 1)
    entity  = resolve_spell_entity(spellID)   # the shared spell-entity resolver
    request = build_cast_request(entity)      # <-- the origin hop's payoff
    send_command(request)                     # native transport entry
```

The second beat is **entity resolution**: the handler hands the validated id to a spell-entity resolver, notably the *same* resolver that the client's non-Lua cast paths use, which is one sign the Lua entry is funnelling into shared machinery rather than reimplementing it. The third beat is the one that matters most for this chapter: the handler calls a native **request builder** to assemble the command structure. That call lives *inside the handler's own body* — the handler itself constructs the native cast-request (Certain). That single fact is the hinge of the origin hop: the Lua cast-spell-by-id handler really does build the native command, directly, as part of its own body.

### The request is stamped with the live difficulty

The builder the handler calls is a clean constructor that initializes a request structure in place (Certain), and the most telling thing it does is stamp the structure with the client's **current difficulty id**, the same difficulty global the client's content-database code uses, reading that global and writing it into the new request. It then zero-initializes the rest of the payload, records a field count, and returns the initialized structure. In other words, the request that will go to the server is not a bare "cast spell N"; it is built carrying the context the server needs to interpret the cast, difficulty among it.

```
build_cast_request(entity):
    req = allocate_request()
    req.difficulty = current_difficulty_id   # stamped from the live global
    zero_init(req.payload)                     # clear the rest of the fields
    req.field_count = N                        # bookkeeping for the serializer
    return req
```

One honesty note belongs right here. The *type name* of this request structure is not settled (Unverified). The builder carries a type tag that reads as a spell "extra currency cost" component, but a sibling routine bears a conflicting "crafting" name, and the two have not been reconciled. So this chapter deliberately describes the structure **by its behavior** — a difficulty-stamped cast-request payload component (Certain) — and does not assert a struct name that remains unresolved. The behavioral chain holds regardless of what the component is ultimately called; the name is an open question, and the book does not pretend otherwise.

### The builder is a funnel: one builder, several origins

A revealing detail falls out of looking at *who else* calls this same request builder. The direct Lua C-API casters are not its only callers. The builder is reached from more than one place in the binary, across distinct code regions: the direct Lua C-API cast handlers (our cast-spell-by-id call and at least one sibling cast API), a secure-action / interaction region (the path a protected action button takes when a bound key drives it), and a spell-system-internal region (an internal re-cast or queued-cast origin). All of them converge on the *one* request builder, which means they all end up producing the same difficulty-stamped payload and riding the same transport out.

That convergence is the honest form of the client's "there are several ways a cast originates" design: however a cast is initiated — a player typing a `/cast` into a macro, a secure action button fired by a keybind, the spell system re-issuing a queued cast — the paths funnel into a single native builder rather than each rolling their own command. The direct C-API origin is established end to end (Certain). The secure-action and spell-internal origins are identified by the region they reach the builder from, but their full paths are open questions (Unverified). This chapter states the first as settled and the other two as located convergent origins.

### The send entry hands off to the transport

With a request built, the handler calls the native send entry, the client's send-command-to-socket routine. From the origin hop's point of view that call is the finish line: the Lua name has become a native command, the command has been built, and it has been handed to the engine's send machinery. What happens past that entry — serializing the request's fields into a build buffer, backfilling the length, enqueueing the bytes onto the connection's paged send buffer under a backpressure guard, and finally draining them to the realm socket with the winsock `send` call — is the *serialization* story, and it belongs to the next chapter. This chapter's claim is precisely the hop: **Lua name → pair-table → native handler → validate/resolve/build a difficulty-stamped request → the send entry.** The transport past the send entry is settled too (Certain), but it is told where it lives.

## Worked example: the cast-spell-by-id call traced from Lua to the send entry

Take one real action and follow it across the hop, every link a settled fact.

**1. A player action invokes the Lua name.** An action bar button, clicked or fired by a bound key through the binding dispatcher of the input chapter, runs the Lua C-API cast-spell-by-id call with a spell id. At this point the client holds only a name and a number.

**2. The pair-table resolves the name to a native handler.** The cast-spell-by-id call is one entry in the flat `{name, handler}` registration table, binding the name directly to a single native handler function; resolving the name is a direct read of that pair (Certain). The name appears at exactly one place in that table, paired with its handler.

**3. The handler gates its argument.** The native handler's entry validates that argument one is a number — a spell id must be numeric. A non-number bounces off the main path. A valid number proceeds.

**4. The handler resolves the spell entity.** The validated id is handed to the shared spell-entity resolver, the same resolver the client's non-Lua cast code uses, so the Lua entry is joining existing machinery, not duplicating it.

**5. The handler builds the request, the decisive hop.** Inside its own body, the handler calls the native request builder. This is the hinge of the hop: the call lives *in the handler's body*, so the Lua cast handler genuinely constructs a native cast-request (Certain). The builder stamps the request with the live difficulty id, zero-initializes the payload, and returns it.

**6. The handler calls the send entry.** The built request is handed to the send-command-to-socket routine, the native transport entry. The origin hop is complete: a Lua function call has become a native command delivered to the engine's send machinery.

The whole sentence, start to finish: *a player action runs the cast-spell-by-id call with a spell id → the pair-table binds that name to a native handler → the handler checks the argument is a number, resolves the spell entity, and (via an in-body call) builds a difficulty-stamped cast-request → it hands that request to the send entry.* Each arrow is a settled fact: the static pair-table binding, the clean handler entry and its number gate, the in-body call to the builder, and the difficulty-stamping constructor.

The diagram below draws that path, with the funnel the chapter emphasizes: several origins, one request builder, one send funnel. Solid arrows are the direct C-API path, established end to end; dashed arrows are the two origins identified only by the code region they reach the builder from.

```mermaid
flowchart TD
    key["Bound key / clicked action bar button"] --> lua["Lua C-API cast-spell-by-id call (spellID)"]
    lua --> pair["Pair-table lookup: {name, handler} binding"]
    pair --> handler["Native cast-spell-by-id handler"]

    secure["Secure-action / interaction path<br/>(convergent origin, not detailed here)"]
    internal["Spell-system internal re-cast / queued cast<br/>(convergent origin, not detailed here)"]

    handler --> gate["Argument gate: is arg 1 a number?"]
    gate -->|"number"| resolve["Shared spell-entity resolver"]
    gate -->|"not a number"| off["Off the main path"]
    resolve --> callbuild["In-body call to request builder"]

    callbuild --> builder["Native request builder<br/>(stamps live difficulty id, zero-inits payload)"]
    secure -.->|"convergent origin"| builder
    internal -.->|"convergent origin"| builder

    builder --> req["Difficulty-stamped cast-request payload component"]
    req --> funnel["Send funnel: native send-command-to-socket entry"]
    funnel ==> socket["Realm socket: winsock send (serialize path, next chapter)"]
```

## How it connects

**Upstream** sits the input layer. A bound key or a clicked action button does not reach the network directly; it runs a Lua handler, and (for a protected action) it does so under the taint execution context the input chapter describes, the engine recording whose code is running before it hands control to a closure. The cast-spell-by-id call this chapter starts from is exactly the kind of Lua C-API call that the input chapter's binding fire ends in. So this chapter picks up where that one leaves off: the input chapter gets a player's finger to a Lua call; this chapter gets that Lua call to a native command.

**Across** from it is the taint model. The origin hop is one of the protected seams the guard watches: the question of *whether* an addon-driven cast is allowed to proceed is the enforcement chapter's, decided at the protected cast operation; this chapter is about the *plumbing* a permitted cast travels once it is allowed. The two are complementary: enforcement decides, this chapter delivers.

**Downstream** is serialization and transport. The send entry this chapter stops at is the serializer chapter's starting point: from there the request's fields are encoded into a build buffer, length-prefixed, queued, and written to the socket. And the whole outbound path is the mirror of the inbound dispatcher, the "writer mirrors the reader" symmetry the networking chapters lean on. Where the dispatcher took bytes off the wire and routed them *up* into a subsystem handler, the origin hop takes a subsystem action and routes it *down* toward the wire. Same machine, run in opposite directions.

## What's open

Three things this chapter stops short of, named rather than smoothed over.

**The full field-by-field client-to-server-message encode is an implementation detail beyond this discussion.** This chapter establishes that the handler builds a cast-request payload component and that the component is stamped with the live difficulty, but the request carries more than difficulty (an opcode, a target, the remaining cast fields), and the complete field-by-field assembly of the outgoing message is left to the serializer chapter. This chapter claims the *origin* of the request, not its complete byte layout (Unverified for the full layout here).

**Only the direct C-API origin is detailed end to end.** The design has at least three origins converging on the one request builder: the direct Lua C-API casters, a secure-action / interaction path, and a spell-system-internal path. The first is established end to end (Certain). The other two are identified by the code region they reach the builder from; their full paths are open questions (Unverified), so this chapter names them as located convergent origins and does not assert their exact identities as fact.

**The request structure's type name is unresolved.** As noted in the mechanism, the builder's type tag reads as a spell "extra currency cost" component while a sibling routine carries a conflicting "crafting" name; the two have not been reconciled (Unverified). The chapter therefore describes the structure by behavior — a difficulty-stamped cast-request payload component — and never asserts the contested name. The chain holds regardless of the name.

None of these undercuts the load-bearing claim. The origin hop — Lua name through a static pair-table to a native handler that validates, resolves, and (by an in-body call) builds a difficulty-stamped request handed to the send entry — is settled for the direct C-API case (Certain).

## Design takeaway

**Many origins, one builder** — the funnel. The client could have let each cast origin (a Lua C-API call, a secure action button, an internal re-cast) build and send its own command. Instead every origin resolves down to a single native request builder that stamps the shared context (the live difficulty) and produces one canonical payload, which then rides the one transport. It is the same lean the inbound dispatcher took, read in mirror: the dispatcher converged a whole opcode space onto a chain of self-describing handlers; the outbound origin converges a whole family of player actions onto a single request builder. Concentrating the "build the real command" step in one place means the network format, the stamped context, and the send machinery have exactly one author, which is precisely the discipline you want at the seam where untrusted scripting hands an authoritative command to the wire.



# Chat and Slash Commands


*Every line a player types into the chat box takes one of two completely different routes depending on a single leading character, and this chapter follows both: a slash command parsed and dispatched to a local effect, or a chat message routed out to the server through a taint-gated send. Then it turns around and follows inbound chat back into the window.*

## Why it exists

The chat edit box is the most open-ended input surface the client has. A frame button fires one bound action; a keybind fires one command. But the chat box accepts *anything*, and what the player types can mean two unrelated things. `Hello guild` is a message for other people. `/cast Fireball` is an instruction to the client itself. `/played`, `/who`, `/dance`, `/reload` never leave the machine as chat; they are commands. The same text field has to serve as both a messaging surface and a command line, and it has to decide which, instantly, on every line.

So the first job of the chat subsystem is a *fork*: look at what was typed and decide whether it is a command to be parsed and run, or a message to be sent. The client makes that decision the cheapest possible way, by looking at the first character. A leading slash means "this is a command"; anything else is chat. That one byte is the pivot of the whole front end, and it is the mirror image of a design decision you have already seen elsewhere in the client: just as the update-packet applier forks every record on a single opcode byte, the chat front end forks every typed line on a single leading character.

The second job is that sending chat is a *protected action*. Outbound chat is a client-to-server message, and the client does not let arbitrary addon code speak on the player's behalf whenever it likes; the same taint discipline that governs casting a spell governs sending a message. So the send path is gated, and understanding the gate is as much a part of this chapter as the parse.

The third job is the return trip: chat that other people (and the server) send to you has to arrive, be decoded, and land in the right chat window. The client delivers that inbound chat through the same named-event bus the event-system chapter describes, as the family of chat-message events, and the tie between those event *names* and the numeric ids that actually fire them is one of the cleaner proven facts in this whole area.

## The mechanism

### The first-character fork

A large native parser in the client's chat-frame module takes the typed line and, after trimming a trailing space, branches on the first byte. The logic is a short chain of character tests (Certain):

```
parse_typed_line(text):
    trim_trailing_space(text)
    c = text[0]
    if c == '/':                      # a slash command
        return slash_path(text)
    if c == '#':                      # channel / macro shortcut
        if text starts with "#show" then "tooltip":
            set showtooltip_directive  # a macro flag, not a message
        else:
            return channel_shortcut(text)
    return chat_message(text)          # everything else is plain chat
```

Three outcomes, decided by one byte. A leading `/` takes the slash-command path. A leading `#` is a shortcut, most notably the `#showtooltip` macro directive, matched by comparing the opening of the line against `#show` and then `tooltip` and, on a hit, setting a macro flag rather than producing a message. Anything else is plain chat text, destined for the send path. This fork is the top of everything that follows.

### Parsing and dispatching a slash command

On the slash path the parser has to turn the command token (the word right after the `/`) into something to run. The client's native commands are the *secure* ones: `/cast`, `/castsequence`, `/castrandom`, `/use`, `/userandom`, the equip and toy commands. These are the hardware-event-gated action commands, and they live in a fixed descriptor table compiled into the binary.

The lookup is deliberately simple. The parser loads the base of that table and **scans it linearly**, copying the typed command token into a stack buffer and comparing it against each entry in turn. Each entry is a small fixed-size record carrying three things: a pointer to the command's name key, the length of that key, and a command id (Certain). Its first entries are the cast and use family:

```
# the native secure-command descriptor table (fixed, compiled in)
secure_commands = [
    { name = "<cast>",         len = 10, id = 2 },
    { name = "<cast-random>",  len = 16, id = 3 },
    { name = "<cast-sequence>", len = 18, id = 4 },
    { name = "<use>",          len =  9, id = 2 },
    # ... use-random, equip*, use-toy, ...
]

dispatch_slash(token):
    for entry in secure_commands:           # linear scan, length-prefixed compare
        if length(token) == entry.len and token == entry.name:
            handler = handler_table[entry.index]   # paired function-pointer array
            return handler(args)                    # a Lua C-function
    # no native match -> falls to the interface-script addon command layer (not in this binary)
```

Two design facts stand out, and both are settled (Certain).

**It is a linear scan, not a hash table.** The native secure-command set is small and fixed, so the client does not bother hashing; it walks the table and does a length-checked string compare against each name key. That is the right call for a handful of compiled-in commands; the cost of a hash map would buy nothing. (This is in contrast to the inbound event bus, which *is* a hash map, because that keyspace is large. The client picks the structure to fit the keyspace.)

**The handlers are Lua C-functions.** Sitting just before the descriptor table is a parallel array of handler function pointers paired with their name strings. The handler the scan selects is, in the proven case examined, a Lua C-closure: it reads its arguments off the Lua stack and does its work there. So even the native secure commands route their effect through the Lua C-API surface; `/cast` is a command token that resolves to a C-function that performs a cast the same way a Lua cast-spell-by-id call would. (The path a `/cast` request then takes to the wire is the origin hop the from-click-to-command chapter follows; this chapter stops at "the command token resolved to its handler.")

One honest boundary belongs right here. The native table is *only* the secure commands. The hundreds of ordinary slash commands a player knows (`/played`, `/who`, `/dance`, `/reload`, and everything addons register) do **not** live on the native side at all. They live in a Lua-side table the client's own code calls the addon slash-command table, a dictionary in the interface's chat-frame Lua. On the native side that table appears only in a reserved-name guard list (more on that below), not as a dispatch table, so the shape of the addon command table (a Lua hashed table, by every external indication) is an open question from the native side alone (Likely). What is settled is the native secure-command half: a fixed, length-prefixed descriptor table, linearly scanned, yielding a command id and a Lua C-function handler (Certain).

That reserved-name guard earns a sentence of its own, because it is the only place on the native side the addon slash-command table's name appears. A separate security routine string-matches a short list of reserved tokens (`loadstring`, `runscript`, the addon slash-command table's name, and a few others, alongside some XML entity names) as part of the client's secure-script name guard. It is not the command dispatcher; it is the machinery that keeps untrusted script from reaching through those names, and it sits adjacent to the taint model the enforcement chapters describe.

### Sending a chat message: the per-chat-type builder

If the line was not a command, it is a message, and the send path begins at the chat-info namespace's send-chat-message call. This is the same pair-table binding mechanism the from-click-to-command chapter describes: the send-chat-message name in the chat-info API namespace resolves to one native handler. That handler validates its arguments (it enum-validates the chat type and pulls the message string off the Lua stack) and then calls a large native **builder**.

The builder's job is to turn "a message of some chat type" into the right outbound message-IDL message, and the way it does that is a jump table keyed on the chat type. There are sixty-nine possible chat-type values, but they do not each get their own serializer. The builder first runs the chat type through a small **remap table** that collapses the sixty-nine types down to fifteen cases (fourteen real message builders plus one default/error case) and then jumps through a case table to the selected builder:

```
build_chat_message(chat_type, text):
    if chat_type > MAX_CHAT_TYPE:            # out of range
        case = DEFAULT_ERROR
    else:
        case = remap_table[chat_type]        # 69 types -> 0..14
    goto case_table[case]                    # 14 real builders + 1 error

    # each real case:
    #   LEA a distinct message type-descriptor (the per-type vtable)
    #   copy the chat text into the message struct (strlen capped at 1279 chars)
    #   set the message's flags
    #   fall through to the shared send tail
```

Fourteen distinct serializer cases, selected by chat type. Each builds its message inline (Certain): it loads a distinct message type-descriptor (a vtable) from a contiguous block of descriptors, copies the chat text into a stack message struct with a length-capped copy (the cap is 1279 characters), sets a flag, and falls through to a common send tail. The default case is the error path; it carries the client's own log string, *"No message for chat type: %d,"* and sends nothing.

One of the fourteen cases is special: the **addon** chat path. Before it builds, it looks up the addon message prefix in a prefix registry (a walk over a registered-prefix array with a string compare) and refuses the build if the prefix is not registered. That registry is the public face of the chat-info namespace's register-addon-message-prefix call: an addon must register its prefix before it can send addon chat under it, and this is where that registration is checked. The matching error path carries a *"no message for addon chat type"* string.

Every case, addon or not, converges on one send tail. The tail loads the realm-connection singleton, points at the built message struct, sets a constant send flag, and calls the client's shared message send sink, the same send primitive used by roughly a hundred other senders across the client (account-data, trade, auction, and so on). That sink packages the message with a command descriptor and calls the length-prefixed message-IDL stream serializer. From there the bytes are on their way to the socket by the general outbound transport the serialization chapters cover.

```
send_tail(message):
    conn = realm_connection                   # the realm-connection singleton
    send_sink(conn, &message, flag = 2)      # shared message send sink (~100 callers)
    # -> packages with a command descriptor
    # -> length-prefixed message-IDL stream serializer
    # -> the general outbound transport
```

One honest boundary in this path is the opcode. You would expect each chat-type builder to write a numeric client-to-server opcode somewhere inline, and it does not. **The opcode for each chat message is carried inside that message's type-descriptor (its vtable), and written by the message object's own serialize method through virtual dispatch** (Certain). No per-case opcode literal is written in the builder. The specific numeric opcode per chat type is an implementation detail carried in each descriptor's own writer, left to the reader (Unverified). So this chapter names the mechanism (fourteen cases, one per message type, each carrying its own opcode in its descriptor) but deliberately does **not** assert a numeric opcode per chat type.

### The taint gate on the send

Sending chat is a protected action, and the gate is the very first thing the send-chat-message call does — before it validates arguments, before it builds anything. The gate reads two globals (Certain):

```
send_chat_message(L):
    if current_addon_lua_state == null:        # no addon code on the stack
        goto build                              # engine/secure caller -> allowed
    if chat_messaging_lockdown != 2:           # not in chat-messaging lockdown
        goto build                              # addon, but not locked down -> allowed
    warn_once()                                 # log a single warning
    return 0                                    # REFUSED: nothing built, nothing sent

build:
    ... validate args, call the builder (above) ...
```

The first global is the pointer to the currently-executing addon Lua state, the same global the taint model reads to know whether addon code is on the stack. When it is null, the caller is engine or secure code, and the send is never gated. The second global is a **chat-messaging-lockdown** byte; the client exposes its state directly through the chat-info namespace's in-chat-messaging-lockdown query, which returns true exactly when that byte holds the value 2.

Put together: the send is refused **only** when both conditions hold, an addon on the stack *and* chat messaging in lockdown. In that case the client logs a single warning and returns without building or sending anything. Engine and secure code are never affected. This is the standard protected-function pattern the client uses at well over a hundred Lua C-API sites, approached here from the chat-send side; the dispatcher that invokes these C-API functions wraps the call in the same taint-context capture the enforcement chapters describe. The public chat-info API namespace even advertises the restriction surface alongside the lockdown query: an outgoing-addon-chat-restricted query and an addon-message-prefix-registered query are the player-facing face of the gate the builder enforces underneath.

### Inbound: a chat message becomes a chat-message event

The return trip runs on the client's named-event bus. When a chat message arrives from the server, it is decoded into a typed inbound chat structure (the client has its own named types for these chat-event structs) and then fired to the interface as a chat-message event. The event-system chapter describes that bus in full: a hash map from a numeric event id to a list of listeners, with no central dispatcher, keyed by ids that are precomputed hashes of event names. Inbound chat is simply a producer on that bus, raising names from the chat-message family.

The tie between the names and the ids is the clean, settled part. Every event id in this client is a MurmurHash3-x64-128 h1 of the event *name* string, folded to a constant at build time: not runtime-hashed, not stored next to the name (Certain). The chat family resolves fully under that rule: **all seventy chat-message event names map to their fire-ids by that one hash** (Certain), each one `murmur3_h1(name)` matching the exact constant the client carries, present at three sites: the master event dispatch table, the chat registration pass, and a fire/dispatch region. So the say-channel, whisper, guild-channel, and system chat-message events, and the rest of the seventy, all fire by the numeric id their name hashes to.

```
# inbound chat, conceptually:
on_chat_received(inbound_message):
    chat = decode_chat(inbound_message)      # -> inbound chat-event struct
    event_id = murmur3_h1("CHAT_MSG_" + chat.category)   # name -> precomputed id
    fire(event_id, chat.sender, chat.text, chat.channel, ...)   # onto the bus
    # the per-event listener list is walked (event-system chapter);
    # a chat frame's OnEvent handler reads the line and prints it
```

The chat-message names are hashed into the event bus at initialization, in a registration pass that walks a list of `{name, callback}` pairs and runs each name through the event-hash primitive — `murmur3_x64_128` of the name, seeded zero, with its first 64-bit output word (`h1`) taken as the event id — the same name-to-id rule the event-system chapter establishes. (That is the full hash; the `fmix64` finalizer the event-system chapter also names is one step inside it, and is separately what the listener map re-applies to pick a bucket — not the name-to-id hash itself.) Once that pass runs, firing the say-channel chat-message event is firing a numeric id, resolved from the hashed name — which is the whole event-bus model, with chat as one of its event families.

Downstream of the fire, the interface reads the chat line back through a set of Lua C-API accessors (a chat-line text query, a sender-name query, a sender-id query, and a chat-type-name query) each taking a chat-line index and returning a stored field. The proven inbound payload reaching Lua, per chat line, is `{senderName, senderGUID, text, chatTypeID}`. The inbound and display side lives in the client's shared chat-frame module, which carries the validation strings a chat line must pass: *"Chat message must be UTF-8 text,"* *"Invalid escape code in chat message,"* *"Chat message limits exceeded."*

## Worked example: a typed line, both forks

Follow two lines through the front end, start to finish.

**A command, `/cast Fireball`.** The player types it and presses Enter.

1. The parser trims the line and reads the first byte: `/`. The line takes the slash path.
2. The parser copies the command token (`cast`) into a stack buffer and scans the secure-command descriptor table, length-checked compare against each entry.
3. It matches the cast entry (the entry with length 10 and command id 2) and selects the paired handler from the function-pointer array.
4. The handler is a Lua C-function; it reads its arguments and performs the cast. From here the request's journey to the wire is the origin hop the from-click-to-command chapter follows. Nothing was sent as chat.

**A message, `Hello guild`, typed into guild chat.** The player types it and presses Enter.

1. The parser trims and reads the first byte: `H`. Not `/`, not `#`, so it is plain chat. The line goes to the send path.
2. Control reaches the send-chat-message call. The taint gate fires first: if no addon is on the stack, or chat messaging is not in lockdown, the send proceeds. (A player typing into the box is not addon code on the stack, so it proceeds.)
3. The builder runs the guild chat type through the remap table to one of the fourteen cases, loads that case's message type-descriptor, copies `Hello guild` into the message struct with the length-capped copy, and sets the message flags.
4. The send tail loads the realm-connection singleton, points at the built message, and calls the shared send sink, which packages and length-prefixes the message for the socket. The message's opcode rode along inside its type-descriptor; it was never written as an inline literal.

And the return: when the server echoes the guild line (or carries someone else's), the inbound handler decodes it into an inbound chat-event structure and fires the guild-channel chat-message event, the numeric id `murmur3_h1("CHAT_MSG_GUILD")`, onto the event bus. The listener list for that id is walked; a chat frame's `OnEvent` handler reads the line's sender, text, and type through the chat-line accessors and prints it into the window.

The whole front end, both forks and the inbound return, fits on one page: a typed line pivots on its first character, a slash command resolves locally while a chat message passes the taint gate on its way to the server, and inbound chat comes back as an event shown in the window.

```mermaid
flowchart TD
    A["Typed line submitted"] --> B{"First character"}
    B -->|"leading slash"| C["Parse command token"]
    C --> D["Look up in secure-command table"]
    D --> E["Dispatch to handler (local effect)"]
    B -->|"anything else"| F["Treat as chat message"]
    F --> G{"Taint gate (send is protected)"}
    G -->|"allowed"| H["Send path: build message"]
    G -->|"refused"| I["Dropped, single warning"]
    H --> J["Out to the server"]

    K["Chat message arrives from server"] --> L["Fire chat-message event"]
    L --> M["Shown in chat window"]
```

## How it connects

**Upstream** sits the input layer and the event bus. The keystroke-to-text machinery that fills the edit box and the Enter that submits it belong to the input system; this chapter picks up the submitted line. And the inbound half of this chapter is a *producer* on the event bus the event-system chapter owns: chat is one event family among hundreds, riding the same hashed event-id map, the same deferral-guarded dispatch. This chapter does not re-derive the bus; it shows chat using it.

**Across** from the send path is the taint model. The question of *whether* an addon-driven chat send is permitted is the enforcement chapters' subject, decided at the lockdown check this chapter reads; this chapter is the *plumbing* a permitted message travels. The gate here is the same protected-function pattern that governs the cast origin (the same two globals, the same single-warning refusal) approached from the messaging side.

**Downstream** is serialization and transport. The shared send sink this chapter stops at is where the from-click-to-command and serialization chapters take over: the message is packaged with its command descriptor, length-prefixed, queued, and written to the realm socket. The outbound chat path is a sibling of the cast origin hop: a different builder, but the same convergence onto one send sink and one transport. Where the cast path funnels many origins into one request builder, the chat path funnels fourteen chat types into one send tail; the lean is the same.

## What's open

Four open boundaries bound this chapter; each is named at its real confidence.

**The numeric client-to-server opcode per chat type is an implementation detail beyond this discussion.** Each chat message carries its opcode inside its type-descriptor and writes it through the message object's virtual serialize method, not as an inline literal in the builder. The mechanism — fourteen cases, each a distinct message type with its own opcode in its descriptor — is settled (Certain); the specific numeric opcode per chat type is carried in each descriptor's own writer, left to the reader (Unverified). This chapter names no chat-send opcode.

**The inbound chat handler and its opcode are open questions.** The inbound *surface* is settled (Certain): the chat-message events, their hashed ids, the inbound chat-event structs, the chat-line accessors, the shared chat-frame module's validation. But the concrete native handler that receives an inbound chat message and populates the chat-line store, and that message's opcode, are **open questions** (Unverified). The chat-type enum-to-name/event-id mapping is reached through a computed table base and index, so the selector cannot be read off the chat strings directly. Whether a second chat-type-to-event-id jump table mirrors the outbound one is plausible but not confirmed (Unverified).

**The addon command table lives on the Lua side, not the native one.** The native secure-command table is settled (Certain); the far larger set of ordinary and addon slash commands lives in a Lua-side addon slash-command table in the interface scripts, outside the native surface this chapter walks. Its shape (a Lua hashed table, by external indication) is an open question from the native side (Likely) — only the reserved-name guard that mentions the table's name is in scope here.

**The Lua C-API send handler's full body is heavily obfuscated.** The send-chat-message call is a large control-flow-obfuscated function; the load-bearing paths (the taint gate at its head and the builder it calls) are established (Certain), while its exhaustive body is an implementation detail beyond this discussion, left to the reader.

None of these undercuts the chapter's spine: a typed line forks on one leading character; a slash command is a linear scan of a fixed secure-command table to a Lua C-function handler; a chat message passes a settled taint gate and runs a per-chat-type message builder onto one shared send sink; and inbound chat fires as a chat-message event whose id is the MurmurHash3 of its name, settled for all seventy names in the family (Certain).

## Design takeaway

**One input surface, two forks, the structure chosen per keyspace.** The chat box is a single text field asked to be both a command line and a messaging surface, and the client resolves the ambiguity with the cheapest possible test: the first byte. On the command side, where the native keyspace is small and fixed, it uses a linear scan over a compiled-in table; on the inbound side, where the event keyspace is large, it uses a hash map keyed by precomputed name-hashes. The same client picks a linear scan in one place and a hash map in another because the keyspaces differ, and that is the lesson: the data structure follows the keyspace, not a house style. And the send sits behind the same taint gate as every other protected action, because from the client's point of view, speaking on the player's behalf is exactly as privileged as casting on it.



---

# Part VII — The Security Model (Taint)

*The guard: why addon-driven actions can't impersonate the player.*



# The Problem the Guard Exists to Solve


*The guard is the client's answer to a single awkward requirement: let untrusted third-party code drive the real user interface, but never let it make the decisions the game reserves for the player.*

## Why it exists: a feature that is also a hole

A popular MMO owes a great deal of its longevity to a design choice most games never make. The client embeds a full scripting language, a Lua interpreter, and hands it to anyone. The interface you play with is not a fixed, compiled thing; it is assembled at runtime from scripts, and many of those scripts are addons written by strangers and loaded off disk. A unit frame that recolors by threat, a boss-timer bar, a bag sorter, an entire replacement action bar: all of it is third-party Lua running inside the same interpreter, against the same interface objects, as the code the studio shipped.

That is the feature. The addon is not a plugin peering at the game through a narrow, sanctioned window; it holds the same tools the built-in interface holds. It can create frames, read interface state, and wire itself to events. The power to genuinely *drive* the interface is the whole point — a sandbox that walled addons off from the real UI would defeat the reason addons exist.

The same power is a problem. If an addon can touch anything the interface can touch, then nothing structural stops it from reaching past presentation and into play. The interface is not only how the game shows you information; it is also how you issue your most consequential instructions: what to target, what to cast, where to move. Those are protected actions, and the game's position on them is firm: an addon may *inform* you and *lay out* your controls, but the decision to take a protected action has to originate with you. An addon may build a button that casts a spell. It may not, on its own, decide the moment to press it, choose the target programmatically, and fire; that would turn the scripting feature into an automation engine, and automation of protected play is cheating.

So the client faces a tension with no clean escape:

- It **cannot sandbox the addon away from the interface.** Driving the interface is the feature; take it away and addons stop being addons.
- It **cannot trust the addon** either. The code is third-party and arbitrary; "it will behave" is not a guarantee the client can lean on.

The guard exists in the narrow space between those two refusals. The idea is neither to isolate addon code nor to trust it, but to *let it run against the real interface while keeping track of what it touched*, and then to refuse that influence, and only that influence, at the exact points where it would cross into a protected action.

## The idea of taint

The mechanism the client uses for this is called **taint**, and its core idea is small enough to state in a sentence: values the interface handles carry a mark that says whether untrusted code was involved in producing them, and protected operations refuse marked values.

Think of a dropped utensil in a kitchen. Nothing about the fork changes when it hits the floor, but it is now *marked*, and where a marked fork may go is governed by different rules than a clean one. Taint works the same way. A value that an addon computed, or that was read from a source the game considers sensitive, is tagged. The tag rides along with the value, and when that value arrives at an operation the game protects, the operation can look at the tag and decline.

Three properties make the idea work, and they are worth separating because the rest of this part of the book takes each one apart in turn.

**A value carries a mark.** Taint is not a property of code sitting in a table somewhere; it is attached to the value itself, so that it travels wherever the value travels. The mark is a single tag riding on each interpreter value — one bit of "is this dirty or not," no more elaborate than that (Certain). (It is tempting to imagine a richer, two-part marking; the design is one tag plus a mode that decides how strictly the tag is enforced. The next chapters work from that single-tag model.)

**The mark spreads as data flows.** Marking the original value would accomplish little if the mark stopped there, because addon code rarely uses a sensitive value raw: it adds to it, concatenates it, compares it, copies it into another variable. So the tag propagates through operations: combine a marked value with a clean one and the result is marked. The dirt is sticky by design. This is what lets the guard track influence rather than just origin: it is not asking "did an addon produce this exact value," it is asking "is this value downstream of anything an addon touched."

**Protected paths refuse the mark.** The enforcement is not everywhere. Most of what an addon does with marked values is harmless, and the client lets it happen — you can read, format, and display sensitive values all day. The refusal happens only when a marked value reaches a *protected* operation, the kind that would commit a gameplay decision. At that point the guard raises an error instead of letting the action through. Conceptually, the gate is as simple as:

```
on a protected operation using VALUE:
    if VALUE.tainted and enforcement is active here:
        refuse            # the player's action must not be driven by addon code
    else:
        proceed
```

The real gate is more nuanced than this sketch. In particular, "enforcement is active here" is not a single switch but a small decision about *which mode* the current call is running under, which is precisely what lets the engine's own trusted code pass secret values through paths that an addon's code may not. That decision is the subject of a later chapter; here it is enough to see the shape. A tainted value meets a protected operation and the operation says no.

When the guard does refuse, the error the player or addon author sees talks about a "secret" value. That wording is worth defusing now, because it suggests a second, separate kind of mark. It is not one. "Secret" is simply the user-facing phrasing for *a tainted value caught at a protected operation*: the same single tag, described from the point of view of the thing it was not allowed to touch. There is one mark; "tainted" and "secret" are two names for the two ends of its story.

## How it connects

Taint is not a self-contained subsystem; it is a discipline laid over the interface's scripting layer, and it only makes sense in relation to the things that feed it.

It depends on the interpreter knowing **whose code is running.** The guard's whole purpose is to treat addon code differently from the game's own code, which means the engine has to track, at every moment, which script is currently executing. That context is what lets the engine temporarily pass a sensitive value through one of its own trusted routines without tripping the gate, while the same value in an addon's hands would be refused. The upcoming chapter on controlled contexts is about exactly this bookkeeping.

It extends to **what addons are allowed to persist and bind.** The same governance reaches the places where addon influence could sneak in sideways — the player's keybindings and the saved settings an addon writes to disk and reads back later. Both run under the same taint rules, so that an addon cannot launder a decision into a protected action by routing it through a binding or through a value it stored last session and loaded this one. The input and addon-storage chapters pick this up from their own side; the point here is only that the guard is not limited to the obvious in-memory case.

And it leans on the game having **drawn a line** around which values are sensitive and which operations are protected in the first place. A guard that refuses everything would make addons useless; a guard that refuses nothing would be no guard at all. The usefulness lives entirely in where the line is drawn: which reads are considered sensitive enough to taint their results, and which operations are considered consequential enough to protect. That catalog is substantial and deliberate, and it is the subject of the chapters on **Dirty Values** (what gets marked, and where the marks come from) and **Protected Properties** (what the interface refuses to let a marked value drive).

## What the rest of this part establishes

This chapter has argued the *why*. It has deliberately stopped short of the *how*, because the how is large enough to need its own chapters and precise enough that sketching it here would do it a disservice.

The arc that follows makes each conceptual claim concrete:

- **Dirty Values** — where marks originate: the sensitive reads that tag their own results, and the rule by which the mark spreads from value to value.
- **Controlled Contexts** — how the engine tracks whose code is running, and uses that to decide whether a given operation is being driven by trusted or untrusted code.
- **Protected Properties** — the specific interface state the guard refuses to let a marked value set, and the enumerated list of what counts as protected.
- **Enforcement** — the gate itself: the exact check a protected operation performs, the modes it can run under, and what happens — the refusal, the error, the player-visible report — when a marked value is caught.

Two things are still only partly pinned down, so name them before we begin. The **core of the model is settled** (Certain): there is a single taint tag on each value, the gate reads that one tag, and the three enforcement modes behave as the later chapters will describe. What is *not* fully pinned down, and will be named as such where it matters, is the exact size of the catalog: how many sensitive reads taint their results, and how many operations are protected. The shape is settled and the counts have a firm lower bound, but the precise totals are still being counted (Likely), and the following chapters will mark those figures as estimates rather than state them as fact. Likewise, the tail of the pipeline — how a refusal becomes the player-facing violation report — is understood in outline but not established to the same standard as the gate (Likely), and the Enforcement chapter will flag it accordingly.

That is the guard's problem, and the shape of its answer. The game wanted untrusted code to drive a real interface without being able to play the game for you. Its solution was not a wall and not a leap of faith, but a mark: one that rides on values, spreads as they flow, and is refused at exactly the places where influence would become control.



# Dirty Values


*Taint is only useful if the mark gets onto the right values in the first place and then refuses to fall off. This chapter is about where the dirt comes from and how it spreads.*

## Why it exists: a mark is worthless if it does not travel

The previous chapter argued the guard's shape: untrusted code may drive the real interface, but a protected action must originate with the player, and the client enforces that line by marking values rather than walling off code. The chapter before it established the substrate that makes the mark possible: a forked Lua runtime whose every value is widened to carry a single taint byte in its own memory, so the mark rides along wherever the value is copied.

That leaves two questions the guard cannot work without, and they are the ones this chapter answers. First, *where do marks come from* — how does a value ever become dirty, given that a freshly created literal is clean? Second, *how does the mark spread*, because if a dirty value could be laundered clean simply by adding one to it or concatenating it with a space, the whole discipline would collapse in a single line of addon code.

Both answers are settled (Certain), and both are smaller and more mechanical than the problem they solve. Dirtiness has exactly two origins, and it spreads by one sticky rule. Hold those two facts and the rest of the enforcement arc (the gate, the modes, the refusal) has something concrete to refuse.

## The mechanism

### Two origins of dirt

A value becomes tainted in one of two ways, and these are the *only* two, because the economy of the model is part of what makes it trustworthy.

**A sensitive read tags its own result.** The interface exposes a large library of functions to Lua — the `Lua_C_*` family, the C functions that let a script ask the game about its own state: what is on this action bar, who is in this guild, what are this unit's auras, is this spell usable right now. Most of those reads are harmless. But some of them hand back information the game considers unsafe to let an addon turn into a decision: the kind of gameplay state that, if an addon could read it and act on it automatically, would let the addon play for you. Those specific reads do something extra before they return: they walk the values they are about to hand back on the interpreter stack and stamp the taint byte on each one. The result comes back to the calling script already dirty.

**Running untrusted code dirties what it produces.** The second origin is contextual rather than per-function. When the interpreter is executing code that belongs to an addon rather than to the engine, the values that code produces inherit the taint of the context they were made in. This is the mechanism that makes "an addon computed this" a thing the guard can see at all. The two origins are complementary: the first marks specific *data* the game protects regardless of who reads it; the second marks whatever *untrusted execution* touches. Together they mean a value is clean only if it was produced by trusted code out of ingredients that were themselves clean.

The source-side marking is driven by a single routine — `TaintTopNStackValues` — that a sensitive C function calls on its way out. Conceptually it is small:

```
# a sensitive Lua C API, on the way to returning its results
function sensitive_read(args...):
    results = do_the_actual_read(args...)      # the ordinary work
    push results onto the interpreter stack
    if taint_enabled_globally:                  # a master on/off switch
        TaintTopNStackValues(n = count(results))
    return

function TaintTopNStackValues(n):
    for each of the top n values on the stack:
        if value is a plain scalar / string / function:
            value.tag = DIRTY                   # the one taint byte, set to 1
        # tables and userdata are skipped here — see below
```

Two details of that routine are worth drawing out (Certain). First, the whole thing is behind a **master enable switch**: a single global the routine checks before it marks anything. If taint is disabled, the stamping never happens; this is the hook behind the client's ability to turn the taint system off entirely. Second, the routine does **not** taint every kind of value indiscriminately. It marks scalars, strings, and functions — the values an addon can actually read out and reason about — and *skips* tables and userdata on this path. A table handed back from a sensitive read is a container; the interesting, decision-relevant content is the scalars inside it, and those get marked as they are read out, not the table object itself. The skip is a deliberate narrowing of the mark to the values that can carry a gameplay decision, not an oversight.

### The tag is one byte, and it rides on the value

What the mark physically *is* bears restating, because the spread rule follows directly from it. The mark is a single byte on each interpreter value, the taint tag the scripting-runtime chapter located inside the widened `TValue`. It is effectively boolean: zero means clean, non-zero means dirty. There is no second kind of mark (Certain). It is tempting to imagine two separate value-tags — a "tainted" mark and a distinct "secret" mark — but there is one tag byte per value, and "secret" is only the word the user-facing error uses for a dirty value caught at a protected operation. One mark, read from exactly one place on the value.

Because the byte lives *in* the value's own memory rather than in a side table keyed by value, it moves whenever the value moves. Copy a dirty value into a table field, into a local, into an upvalue captured by a closure, and the copy is dirty too: not because anything went out of its way to propagate the mark, but because the bytes you copied *included* the mark. This is the free half of propagation: ordinary data movement carries taint automatically, with no bookkeeping. The runtime was widened precisely so this would be true.

### The sticky rule: combine dirty with clean, get dirty

Free propagation through copying is not enough on its own, because addon code rarely moves a sensitive value around untouched. It adds to it, concatenates it, compares it, converts it. If `x` is dirty and the addon computes `x + 1`, the result is a *new* value that the copy rule does not reach. Something has to decide the taint of a computed result, and the rule the client uses is the one that makes the whole discipline sound:

> If any operand of an operation is dirty, the result is dirty.

That is the sticky rule. It treats taint as influence, not origin: the question is not "is this the exact value a sensitive read returned," it is "is this value downstream of anything dirty." Combine a dirty value with a clean one and the dirt wins; there is no operation in the ordinary flow of a script that cleans a value by mixing it with clean data. That one-way-ness is the point. If `dirty + clean` produced a clean result, laundering would be trivial, and an addon could strip the mark off any sensitive value with a throwaway arithmetic op.

The rule is applied at the operations themselves. The client routes arithmetic and comparison through a shared checker (`Taint_CheckBinaryOp_RaiseIfSecret`) that inspects each operand's tag. The same routine that would refuse the operation (when enforcement is active, which is the next chapter's subject) is the routine that propagates the mark when it does *not* refuse. In pseudocode, stripped to the propagation it performs:

```
# a binary op (arithmetic, comparison, concatenation, ...) checks each operand
function binary_op_taint_check(left, right):
    for operand in (left, right):
        if operand.tag != DIRTY:
            continue                        # clean operand contributes nothing

        # operand is dirty. Enforcement MAY refuse here — that is ch "Enforcement".
        if should_refuse_in_this_context():
            raise_secret_value_error()      # non-returning; see Enforcement

        # not refused: record that this call frame touched a dirty value,
        # so the taint carries forward into what the frame produces
        current_frame.taint_touched = DIRTY
```

The critical thing to see is that *propagation and refusal are the same checkpoint*. When a dirty operand reaches a binary op, one of two things happens: either the context is one where the guard refuses (and the operation never completes), or the context is permissive and the op proceeds, but on the way through, the checker records that this frame handled a dirty value. That recorded touch is what carries the influence forward, so the result the frame computes is itself treated as dirty. The mark does not fall off because the operation that could have refused it instead noted it and let it through, still marked.

This is why the two origins and the one rule are enough. A sensitive read seeds dirtiness onto specific values; untrusted execution seeds it onto whatever that code makes; and the sticky rule guarantees that once a value is dirty, everything computed from it stays dirty, all the way down the chain of operations, until it finally arrives at a protected operation that cares.

## Worked example: a sensitive read, then a little arithmetic

Follow one value from clean birth to dirty arrival, using a read that is a known taint source. Suppose an addon asks the game whether a particular spell is usable: a `Lua_C_*` read of live combat state, the kind the game protects.

1. The addon calls the sensitive read. The function does its ordinary work and pushes its result — a boolean, or a number — onto the interpreter stack. On the way out, because taint is enabled and this is one of the protected reads, it calls `TaintTopNStackValues` over the value it is returning. The scalar gets its tag byte set to dirty. The addon receives a value that is already marked.

2. The addon does something unremarkable with it: stores it in a local, compares it, adds it into a counter, formats it into a string for a label. Each of those is a point where the mark could, in a naive design, be lost. It is not. The store copies the value's bytes, tag included. The comparison and the arithmetic run through the binary-op checker, which sees a dirty operand, is not refused (the addon is doing nothing protected yet; it is just reading and formatting), and marks the frame taint-touched so the computed result stays dirty. The formatted string the addon builds to show on a label is dirty, because it was built from a dirty number.

3. Later, the addon tries to use that influence to drive something the game protects: to set a secured attribute, to decide a cast. Now the same marked-ness that rode quietly through all the intermediate steps is sitting on the value at exactly the operation that checks for it. What happens there — the refusal, the modes that decide whether this context enforces at all, the error the player sees — is the subject of the **Enforcement** chapter. This chapter's job ends the moment the dirt arrives still attached: it was seeded at the read, it survived the copy and the arithmetic and the formatting, and it is still on the value when it matters.

The example also shows the harmless common case, which is most of what actually happens. Reading a sensitive value and displaying it is fine; the dirt rides along and is never refused, because displaying a value is not a protected operation. The guard is deliberately quiet until influence tries to cross into control.

## How it connects

Dirty Values sits in the middle of the taint arc and leans on the chapter on either side.

**It stands on the scripting runtime.** The one-byte tag this chapter sets and spreads is the taint byte that the client's in-house Lua fork carved into every `TValue`. The free half of propagation (dirt surviving a copy) is a direct consequence of that layout, as the scripting-runtime chapter established: the mark is in the value's bytes, so copying the value copies the mark. This chapter adds the *active* half: the sticky rule that marks the results of operations, which plain copying cannot reach.

**It feeds Enforcement.** Everything here produces dirty values and keeps them dirty; none of it refuses anything. The refusal — the gate that reads the tag, the per-call modes that decide whether a given context enforces strictly, conditionally, or not at all, and the error that gets raised — is the **Enforcement** chapter's entire subject. The two chapters meet at the binary-op checker: the same routine that propagates the mark here is the one that refuses it there. They are two readings of one checkpoint.

**It depends on the game having drawn the line.** Which reads are sensitive enough to taint their results is a design decision, not a mechanical one, and it is the same line the guard-problem chapter described: the game deciding what gameplay information an addon must not be able to automate against. The catalog of protected reads is, in effect, that decision written down.

## What's open

Two things this chapter leaves unsettled.

**The exact size of the source catalog is a firm lower bound, not a counted total.** At least **175** `Lua_C_*` functions taint their returns — a large, deliberate set spanning action bars, auras, guild and club membership, crafting orders, PvP state, quest state, spell usability, and more (Certain). That is a firm floor. A rounder "about two hundred" is a plausible estimate (Likely), but the precise total has not been pinned, so this chapter states the floor and calls the rest an estimate. The *shape* of the catalog — what kinds of reads are protected and why — is settled; the exact count is not.

**The per-operation count is likewise approximate.** The sticky rule applies across roughly a couple dozen categories of Lua operation through a few dozen check sites, with arithmetic and comparison sharing one checker. The mechanism — the sticky rule, the shared binary-op checker, the frame taint-touched marker — is settled (Certain). The specific tallies of how many operation kinds and how many individual check sites are approximate (Likely) and should be read as such.

What is *not* open: there is one tag, not two; it is a single byte on the value; and propagation is sticky. All three are settled (Certain). The mark's origins and its spread are established. What remains uncertain is only the exact size of the catalog of things that seed it.

## Design takeaway

**Make the taint of a result a function of the taint of its inputs, and make the combining rule one-way.** The client did not try to track provenance with an elaborate dependency graph or a separate shadow computation. It put a single bit on each value, let ordinary copying carry it for free, and added exactly one rule at the operations copying cannot reach: any dirty input makes the output dirty. The one-way-ness (dirt never cancels clean) is what turns a cheap, local, per-operation check into a global guarantee that influence cannot be laundered away between where it is seeded and where it is refused. Cheap local rule, global property: the taint discipline earns its keep by keeping the propagation rule almost trivially simple.



# Controlled Contexts


*The guard's refusal is not blind: before it rejects a marked value, it asks whose code is running, and the answer is what lets the engine's own routines pass the very same value an addon would be refused.*

## Why the guard needs a sense of "who"

The previous chapter established the two halves of the mark. A sensitive read tags its result, the tag spreads as the value flows, and a protected operation refuses a tagged value. If that were the whole story, the system would be simple, and also wrong, because it would refuse too much.

The trouble is that the engine's *own* trusted code has to handle marked values all the time. When you press a bound key and a secure routine arranges to cast a spell, that routine legitimately computes and passes along values that are, strictly speaking, tainted: they came from gameplay-sensitive reads. The whole point of a secure routine is that it is allowed to do this; it is the studio's code, running the studio's logic, committing a decision that the player ultimately initiated. If the gate refused every marked value unconditionally, the engine would trip its own guard on the first secure cast and the game would be unplayable.

So the refusal cannot key off the value alone. The same tagged number must be refused in an addon's hands and accepted in the engine's. The only thing that distinguishes those two cases is *who is running the code at the moment the value reaches the gate*. That is the piece this chapter is about: the bookkeeping that tracks the current executing context, and the per-call setting that tells the gate how strictly to read it.


The design splits the "who" question into two cooperating pieces. One is attached to the call frame and says, in effect, *how strict should this frame be?* The other is a single process-wide pointer that says *whose code is executing right now?* The gate consults the first to decide whether it even needs to look at the second.

## The mechanism: a mode on the frame, a pointer for the context

Every protected Lua operation funnels through the same enforcement check. The check has already been described from the value's side — it reads the one taint tag riding on the operand. What it does *after* seeing a set tag is the controlled-context machinery.

First it asks whether taint enforcement is live at all in the current interpreter state. There is a context-active gate on the Lua state; if it is clear, the operation propagates taint but never raises. Enforcement being "off" here is not a global kill switch — it is the normal resting state for ordinary interface code that has no business triggering a secure refusal.

If enforcement is live, the gate reads a single byte off the current **call frame**: the per-call enforcement mode. This is the knob that makes the same value behave differently depending on how the frame was entered. It has exactly three values (Certain):

- **Strict (mode 0).** A marked value touching this operation is always refused. No further questions. This is the mode a protected path runs under when it must not accept addon influence.
- **Permissive (mode 2).** A marked value is never refused here; the gate simply propagates the taint forward and lets the operation proceed. This is the default a freshly created call frame starts in. Most interface code lives here: it may handle marked values freely, which is exactly why reading, formatting, and displaying sensitive data never trips the guard.
- **Conditional (mode 1).** The interesting one. Here the gate does *not* decide on the mode alone; it defers to the current executing context. It reads the process-wide **executing-context pointer** (the single global that tracks which interpreter/addon context is running right now) and refuses the value *only if that pointer is non-null*.

The part this chapter owns is the mode-and-context decision — what the gate does once it has a tagged value in hand and enforcement is live. That decision reads like this:

```
# precondition: VALUE is tagged and enforcement is active on the state
mode = current_call_frame.mode          # one byte: 0 / 1 / 2
if mode == STRICT:                       # 0
    refuse                               # always
else if mode == PERMISSIVE:              # 2
    mark_frame_touched()
    proceed
else:                                    # 1, CONDITIONAL
    if executing_context_pointer != NULL:
        refuse                           # an addon context is on the stack ⇒ refuse it the secret
    else:
        mark_frame_touched()             # no addon context ⇒ engine-internal ⇒ propagate
        proceed
```

The two reads that come *before* this — the tag on the value and the context-active gate on the Lua state — are the first steps of the full ordered gate, which the enforcement chapter assembles and prints in one place as the arc's capstone. Here we pick up at the mode, because the mode and the pointer are what this chapter is about.

Two details in that sketch are load-bearing (Certain).

The first is that there really are three modes and not two or four: a single byte on the call frame, read and branched on as `{0, 1, 2}`. Strict and permissive are the two ends; conditional is the hinge.

The second is the **polarity of the conditional branch**, and it is the easiest thing in this whole subsystem to get backwards. Conditional mode refuses the value *when the executing-context pointer is non-null*, and allows it *when the pointer is null* (Certain). Null pointer: propagate and proceed. Non-null pointer: refuse. The direction matters because it is counterintuitive, and the next section explains why it is the right way round.

## What the executing-context pointer actually means

Stated as "refuse when non-null," the polarity can feel arbitrary until you read the pointer for what it is. It holds the current *addon* execution context — the interpreter state of whatever third-party callback is running at this instant. So its two states carry a clean meaning:

- **Non-null** — an addon's code is on the stack right now. A marked value showing up under conditional mode is being handled inside an addon callback, and that is exactly the case the guard exists to refuse: an addon must not be allowed to use a gameplay-secret value to drive a protected operation. So the gate raises.
- **Null** — *no* addon context is active. Control is inside the engine's own machinery. Under conditional mode, a marked value here is allowed to propagate, because there is no addon on the stack that could be smuggling the secret out: the engine is entitled to move its own values.

This is what makes the "same value, different outcome" behavior work, and it is the opposite of a naive reading. The engine does not relax the guard for its own code by being non-null; it relaxes it by deliberately *clearing* the pointer to null during the window when its trusted routines need to move secret values around, and restoring it afterward. During that window the pointer is null, so conditional-mode paths propagate, which is precisely why the engine clears the pointer: to let its own routines pass the secret values they are entitled to pass. When control returns to addon code, the pointer is set back to that addon's context, and conditional-mode paths once again refuse the addon any attempt to drive a protected operation with a marked value. The save-clear-restore discipline around this pointer is the signature of the secure-handler mechanism that the input chapter examines from its own side.

A naming caution, because this global goes by more than one name. One name emphasizes that it is *a* Lua state, the other that it is *the currently executing addon's* Lua state. They are the same pointer with the same role; this chapter deliberately refers to it only by that role, the **executing-context pointer**, rather than adopt a contested name as if it were settled.

## The propagate path leaves a footprint

One more piece of the mechanism quietly corroborates the whole model. Every branch that does *not* refuse (permissive, context-inactive, and the null conditional case) ends the same way: it sets a marker on the current call frame recording that this frame touched a tainted value. The refusal branch does not; it raises and never returns.

This "frame taint-touched" marker is how the taint stays sticky across a call rather than evaporating the instant the operation finishes. It is the frame-level residue of the value-level spreading described in the dirty-values chapter: when a frame handles a marked value and is allowed to proceed, the frame itself is noted as having been in contact with taint, so the influence carries forward instead of being quietly dropped. That the marker is written on exactly the branches that *propagate*, and never on the branch that *refuses*, is strong evidence the model is read correctly: propagation and refusal are the two exits of a single gate, and the marker is the fingerprint of the propagating one.

## Worked example: whose code is at the gate?

This chapter owns one question, how the gate reads *who is executing*, so the example traces exactly that resolution for one tagged value in two situations, and stops at the moment the verdict is determined. What the refusal then *does* (the non-returning error, the message an author reads) is the next chapter's story, picked up there without a restage.

An addon reads a gameplay-sensitive value (the sort of read the dirty-values chapter catalogued) and the result comes back tagged. The addon then tries to use it in a protected operation inside its own callback. At the gate the context reads are: the tag is set, enforcement is live, the frame is running under conditional mode. Because the mode is conditional, the gate does not decide on the mode alone; it reads the executing-context pointer, and finds it **non-null**. That non-null pointer *is* the answer to "whose code is running": an addon context is on the stack, which is exactly true, because this is the addon's own callback. That is the case conditional mode is built to catch, so the verdict is *refuse*.

Now the engine's own secure routine handles a value from the same kind of sensitive read, in the course of committing a player-initiated action. Before it does the sensitive work, the secure machinery has cleared the executing-context pointer to null; there is no addon driving this, the engine is. A protected operation under a strict frame would refuse outright, but a protected operation under a conditional frame reads the now-null pointer and the "whose code" answer comes back *the engine's*: no addon context is on the stack. So the verdict is *propagate*: the value is allowed through, the frame is marked taint-touched, and the engine moves its own value as it is entitled to. This is exactly why the engine nulls the pointer before its secret-moving work: it is the engine granting its own trusted routines passage through the conditional gate that an addon would be refused. When the window closes, the pointer is restored, and conditional-mode paths once again answer "an addon" for any addon that tries to ride the same path with a marked value.

Same tagged value, same operation shape, and the verdict turns entirely on the two pieces of context the gate consults: the frame's mode and the executing-context pointer. That is where this chapter stops. The enforcement chapter picks the refused case back up and follows it out the other side.

## How it connects

This chapter sits in the middle of the taint arc and only makes sense flanked by its neighbours.

Upstream is **the mark itself**: the single taint tag a sensitive read writes onto a value, and the rule by which that tag spreads. Controlled contexts assume the mark already exists; everything here is about *what to do* when a marked value arrives, not how it got marked. That upstream story is the dirty-values chapter.

Downstream is **the gate as the player experiences it**: the actual refusal, the non-returning error raise, and the violation report an addon author eventually sees. This chapter explains the decision the gate makes; the enforcement chapter follows the refusal out the other side into the error and the report. The three modes described here are the same three modes that chapter opens with; the hand-off is deliberate.

And alongside both is the **secure-handler mechanism** that owns the save-clear-restore discipline on the executing-context pointer. The pointer is manipulated from the input and binding machinery, where a player's keypress is turned into a committed action through engine-trusted code; that code is what nulls the pointer while it works. The input chapter tells that half; here the pointer is just the fact the gate reads.

## What's open / the boundary

The core of this chapter is settled (Certain): the three-way mode byte on the call frame, the context-active gate on the Lua state, and, the claim most worth pinning, the conditional-mode polarity that refuses when the executing-context pointer is non-null and proceeds when it is null. That polarity is the single easiest thing here to invert, and its direction is settled: refuse-when-non-null — refuse the addon, pass the engine.

Several things around the edges are known less completely, and are named here rather than smoothed over:

- **Where the modes get set.** The mode is read off the frame at the gate, and the default for a fresh frame is permissive (Certain). The full set of call paths that push a frame into strict or conditional mode — the exact entry points that tighten enforcement — is only partly mapped (Unverified). The *reading* of the mode is settled; the complete census of its *writers* is an open question.
- **The type behind the executing-context pointer.** It is a pointer whose null/non-null state drives the conditional branch, with the save-clear-restore pattern around it (Certain). The precise structure it points at, and therefore the final word on its contested name, is an open question (Unverified).
- **A secondary per-frame flag.** Besides the mode byte and the taint-touched marker, the frame carries at least one further flag that the enforcement machinery writes in places; its exact role is an open question (Unverified), and this chapter does not lean on it.

None of these gaps touches the load-bearing claim. The decision the gate makes — mode on the frame, pointer for the context, refuse-when-non-null under conditional mode — is solid (Certain). What remains to be filled in is the full accounting of who sets the mode and what the context pointer formally points at.

## Design takeaway

The guard separates *policy* from *identity*. The call-frame mode is policy — how strict to be — and it rides with the call, so a single routine can be entered strictly from one path and permissively from another. The executing-context pointer is identity — whose code is live — and it is a single shared piece of state that the trusted machinery edits around its own sensitive work. Neither alone is enough: a mode with no notion of who is running could only ever be uniformly strict or uniformly lax, and an identity with no per-call policy could not let the same routine be protected on one path and open on another. It is the *product* of the two, a per-call strictness dial read against a process-wide "who is running" flag, that lets one gate refuse addon influence while waving the engine's own equivalent value straight through.



# Protected Properties


*If the taint tag is the mark a value carries, the protected properties are the specific pieces of interface state the guard refuses to let a marked value reach: a short, named, and provably complete catalog of "what an addon may not drive."*

## Why it exists: naming the thing being protected

The guard chapter framed the problem; the Dirty Values chapter traced where a value picks up its mark, and established the mark's one rule: combine something marked with something clean and the result is marked. All of that is about the *value*. But a guard that only knows a value is dirty still has to answer the other half of the question: dirty for *what*? Refusing every marked value everywhere would make addons useless, because almost everything an addon handles is downstream of something sensitive. The usefulness of the whole scheme lives in a line drawn deliberately narrow: a specific, enumerated set of interface properties that the game considers consequential enough to protect, and nothing else.

This chapter is about that catalog. Where Dirty Values answers "which reads are sensitive enough to taint their result," Protected Properties answers the complementary question: "which pieces of interface state is a marked value forbidden to set?" The two lists are different in kind. A sensitive read is a *source*, a place marks come from. A protected property is a *sink*, a place marks are refused. The guard sits between them.

What makes this catalog unusual is that its size is known with certainty. Many of the inventories in this book are approximate: there are N of something and likely a few more. The protected-property list is not like that. It is registered by the client itself as a bounded enumeration, and the enumeration carries its own declared count. There is no need to guess how many there are, or hope the list is complete. The enum states it: there are thirty named members, declared in its own metadata (Certain).

## The mechanism: an enum of aspects

The client calls each protected property an **aspect**. The full list is a Lua-visible enumeration — the secret-aspect enumeration — that an addon author can name directly, for example the cooldown aspect or the bar-value aspect. Each aspect names one property of an interface object that can be made *secret*: when an aspect is marked secret on a frame, reads of that property return a tainted value, and the operations that would let an addon recover the property are refused.

The enumeration is not a loose set of named constants scattered through the code. It is built at startup by a single registrar routine whose only job is to register the secret-aspect enum, member by member. Each call hands the enum-member registrar three things: the member's name string, its numeric value, and the name of the enum type it belongs to. The type-name is the quiet but decisive detail: it is how the enum's boundary is marked. Every real member is registered under the enum's own type name; the moment the registrar finishes the real members, it switches to a companion metadata type name and registers three trailing entries that are not aspects at all but *metadata about the enum itself*: a count, a minimum, and a maximum.

Those three meta-entries are what make this catalog provably complete rather than merely well-surveyed. The count the registrar declares, the enum's own self-declared count, is thirty. And the members registered under the enum's own type name before the switch number exactly thirty. The enum's self-declared size and its actual contents agree (Certain). This is not thirty-that-happened-to-turn-up; it is thirty-and-the-enum-declares-thirty. The catalog is self-bounded.

### The shape of the values: a bitmask, not an index

The thirty members are not numbered 0, 1, 2, 3. Their values are single bits: `0x1`, `0x2`, `0x4`, `0x8`, and so on, doubling up to `0x800000`. That choice is the whole design in miniature. Because each aspect is a distinct bit, the set of aspects made secret on a given frame is a single integer — a bitmask — and "is property P secret on this frame?" is one bitwise test. An addon marks several aspects at once by OR-ing their bits together:

```
frame:addAspect( aspect(Shown) | aspect(Alpha) )
```

The API takes an integer bitmask, not a name or a string. Its validator masks the argument against the 24-bit range the aspects occupy, rejecting anything that sets a bit no aspect owns, then walks the set bits one at a time and records each on the frame.

The thirty members divide cleanly into two groups. Twenty-three of them are *distinct bits*, each guarding one specific property. The remaining seven are all registered with the same value (bit 0, `0x1`) so they are **aliases**: seven names that collapse onto a single enforcement bit. Those seven are the object-metadata aspects (`ObjectDebug`, `ObjectName`, `ObjectType`, `ObjectSecrets`, `ObjectSecurity`, `Attributes`, `Hierarchy`). The design treats "what kind of object is this, what is it named, what is its attribute table, how does it sit in the hierarchy" as one indivisible fact: either all of that object's identity-and-structure metadata is readable, or none of it is. Seven names, one bit, because they are not separately maskable in practice: you cannot hide a frame's type while exposing its name.

So the accounting is: thirty named members = seven aliases on bit 0 + twenty-three distinct bits. Thirty is the catalog; twenty-four is the number of independently-controllable protections (bit 0 plus the twenty-three single-bit members).

### What the distinct bits actually guard

The twenty-three single-bit aspects are the interesting half, because they are the properties the game decided were worth individually protecting. Named in bit order, they are: `ID`, `Toplevel`, `Text`, `SecureText`, `Shown`, `Scale`, `Alpha`, `FrameLevel`, `ScrollRange`, `Cursor`, `VertexColor`, `Desaturation`, `TexCoords`, `BarValue`, `Cooldown`, `Rotation`, `MinimumWidth`, `Padding`, `CooldownStyle`, `TooltipTexture`, `ButtonState`, `ScrollOffset`, and `RadialProgress`.

Read that list with the anti-automation purpose in mind and the choices stop looking arbitrary. These are, with striking precision, the frame properties an addon would read to make a gameplay decision for the player:

- **`BarValue`** is the numeric value behind a status bar: a health bar, a mana bar, a cast bar. Make it secret and an addon can no longer read "is the boss at 20%?" or "is the enemy casting right now?" off the frame.
- **`Cooldown`** and **`CooldownStyle`** are the remaining time and animation state of a cooldown. Secret, and an addon cannot read "is this ability off cooldown yet?" to time a cast.
- **`Shown`** and **`Alpha`** are a frame's visibility and opacity, exactly the signals a buff- or proc-tracking addon would read off an icon to infer "the player has debuff X" or "the proc is up."
- **`SecureText`** is the text of a secure button, which includes the macro body a secure action button is about to run: "which spell will this button cast?"
- **`TexCoords`** and **`VertexColor`** are the texture coordinates and tint of a displayed image. Icons on a shared sprite sheet are distinguished by their UV rectangle, and status is often encoded in color, so hiding these hides *which* icon is shown and *what state* a colored indicator represents.

Each bit is a surgical control: "do not let an addon read this one property of this one frame." The catalog grows one bit at a time as new anti-automation requirements arise, which is why the bits run in a clear chronological order and why the four highest ones (`TooltipTexture`, `ButtonState`, `ScrollOffset`, `RadialProgress`) are the most recent additions to the same bounded list.

### How an aspect is associated with the value it guards

An aspect by itself is just a bit. The association that gives it teeth has two halves, and it is honest to say up front that one half is fully established and the other is only partly mapped.

The established half is the opt-in. An addon (or the client's own interface code) declares that a property should be protected on a specific frame by adding its aspect bit to that frame. The handler for this — the routine behind the add-aspect method — does three things in order. First it checks a per-frame opt-out flag: a frame can be configured to refuse secret aspects entirely, and if it is, the attempt is rejected with an error to the effect that the object does not allow secret values. Second, if this is the first aspect ever added to the frame, it sets a "this frame has secret aspects" flag and notifies through the frame's own vtable. Third, it walks the bits of the requested mask and records each one. In pseudocode:

```
method addAspect(frame, mask):
    if frame.flags has preventSecretValues:
        raise "object does not allow secret values"
    mask = mask & 0xFFFFFF            # only the 24 aspect bits are legal
    if frame.flags lacks hasAspects:
        frame.flags |= hasAspects
        notify(frame)                 # through the frame's vtable
    for each set bit b in mask:
        set_secret_aspect_bit(frame, b)
```

The partly-mapped half is the storage and the enforcement coupling. Where exactly on the frame object the per-aspect bitmask is stored is an implementation detail beyond this discussion: the per-bit setter is a larger routine than a trivial flag store, and its target field is left to the reader (Unverified). The per-frame opt-out and "has aspects" flags live on the frame's flags word (Likely). So the honest statement is: *an aspect is associated with a frame by adding its bit, through a handler whose logic is established; the precise on-frame storage of that bit, and the exact field the enforcement check reads back, are implementation detail left open.*

What the enforcement does with the association, conceptually, is the other half of the guard. Once a property is marked secret on a frame, the operation that reads that property produces a tainted value rather than a plain one, and any operation guarded by that aspect refuses a marked value. The shape of that check — the thing that connects "this aspect is secret here" to "this read comes back tainted" — is:

```
on reading property P of frame F:
    value = F.read(P)
    if F.secret_aspects has bit(P):
        value = mark_secret(value)    # taint stamped on the value
    return value

on an operation guarded by aspect A, using VALUE:
    if VALUE is secret and this context enforces:
        refuse                        # see the Enforcement chapter for the exact gate
    else:
        proceed
```

The second block is deliberately the same shape as the gate sketched in the guard chapter, and for the same reason: the actual refusal, and the conditions under which "this context enforces" is true, are the Enforcement chapter's subject, not this one. This chapter's claim is narrower and fully proven: that there is a fixed, named set of thirty aspects, each a bit, each naming one property that *can be* protected this way.

## Worked example: hiding a cooldown from an addon

Follow a single aspect from opt-in to refusal. Suppose the interface wants to stop addons from reading an ability's cooldown, the classic "cast when ready" automation that the game forbids. The cooldown's remaining time lives as a property of a cooldown frame, and the aspect that guards it is the cooldown aspect, bit `0x8000`.

The interface code that owns that frame calls `frame:addAspect(aspect(Cooldown))`. The handler checks that the frame does not carry the "prevent secret values" opt-out, marks the frame as now having secret aspects (notifying through its vtable the first time), and records bit `0x8000` on the frame. From that point, when any script reads the cooldown's remaining time off that frame, the value comes back carrying the taint mark instead of as a plain number. An addon can still *display* that value, since formatting and showing a secret is allowed, as the guard chapter established. What it cannot do is feed that value into a protected action: the moment the marked value reaches an operation the game protects, the gate refuses it, and the addon's "if this cooldown is up, cast" logic dies at the point where it would have committed the cast. The cooldown is visible to the player and opaque to automation, which is exactly the line the guard exists to draw.

(The one step inside that trace that stays open is the physical one — precisely where on the cooldown frame bit `0x8000` is stored, and the exact field the read-path consults to decide "mark this." The *logic* is settled from the handler and the enum (Certain); the exact storage field is an implementation detail left to the reader (Unverified).)

## How it connects

Protected Properties is the sink end of the taint arc, and it only means something in the company of its siblings.

It is the complement of **Dirty Values**. That chapter catalogs the sources, the sensitive reads that stamp their results with the mark. This chapter catalogs the sinks, the properties a marked value is refused from driving. A source puts the mark on; a protected property is where the mark finally bites. Neither list is the other; together they bound the guard's reach.

It feeds **Enforcement**. The aspects name *what* is protected; the enforcement gate decides *whether* a given marked value is refused right now, which depends on the mode the current call is running under — the subject of the Controlled Contexts chapter. This chapter stops at the edge of that gate on purpose. We have shown the catalog and the opt-in; the refusal itself belongs to Enforcement.

And it sits on top of the interface's object model. An aspect is a property *of a frame*, so the whole scheme presupposes the frame objects, their flags word, and their vtable notifications that the UI-tree and object-model chapters describe. The aspect bitmask is one more field on an object that already carries many.

## What's open: the boundary

The completeness claim is the strong part of this chapter and deserves to be stated precisely: the set of protected aspects is *provably complete at thirty members*, because the enumeration declares its own count (a self-declared count of 30) and that count matches the thirty members registered under the enum's own type name (Certain). This is a rare luxury: a catalog bounded by the client's own metadata rather than by how many instances happen to turn up. Within that, twenty-three are distinct enforcement bits and seven are aliases collapsed onto bit 0. All thirty names and values come directly from the registrar; none is inferred.

Two things are genuinely open, and the chapter has named them in place rather than papering over them:

- **The on-frame storage of the aspect bitmask is an implementation detail beyond this discussion.** The handler that adds an aspect is established, but the exact field on the frame object where the per-aspect bits live (and therefore the exact field the enforcement read-path consults) is left to the reader (Unverified). The opt-out and "has aspects" flags on the frame's flags word are (Likely).
- **The aspect-to-script-handler map is only partly characterized.** The client maintains a mapping between aspects and frame script-handler types, and it is the source of a specific refusal — an aspect cannot be made secret when an existing script handler would be undermined by it. The existence of that map is established (Certain); its full contents and the complete rule it enforces are an open question (Unverified). So "which aspects can be made secret in the presence of which handlers" is a known but unfinished edge of this subsystem.

What is *not* open is the thing this chapter set out to deliver: the catalog of protected properties, and the fact that it is closed at thirty by the enum's own declaration (Certain).

## Design takeaway

The protected-property list is a small, deliberate counterweight to a very large freedom. The scripting layer lets addons touch essentially all of the interface; this enum names the handful of frame properties (twenty-four independently-controllable ones) where that touch is allowed to inform but not to drive. Encoding them as bits turns "which of my properties are protected?" into a single integer per frame and a single bitwise test per read, and registering them as a self-counting enum turns the question "is the list complete?" into something the enum answers directly. Many security catalogs are open-ended lists you hope are complete. This one is complete by construction, and a design that hands you that guarantee for free is worth pausing on.



# Enforcement, Error Flow, and the Diagnostic Loop


*This is where the mark and the mode meet: a single gate that reads the tag on a value, reads how strict the current call frame is, and either waves the operation through or refuses it with an error that never returns.*

## Why it exists: the arc has to end somewhere concrete

The three chapters before this one each contributed one half-formed piece of the guard. **The Problem the Guard Exists to Solve** set the goal: let untrusted addon code drive the real interface, but never let it commit a decision the game reserves for the player. **Dirty Values** supplied the mark: a single taint tag that a sensitive read writes onto a value and that spreads as the value flows. **Controlled Contexts** supplied the mode: a per-call strictness dial, and the process-wide pointer that tells the gate whose code is running right now.

None of those pieces does anything on its own. A mark that is never checked is inert; a mode that governs no decision is a byte no one reads. The whole arc has been building toward a single point in the interpreter where the mark and the mode are read together and a verdict is produced. That point is the enforcement gate, and this chapter is about what happens there and what happens afterward: the exact check a protected operation runs, what a refusal actually *does* to the running program, and how, in outline, a refusal becomes the diagnostic an addon author eventually reads.

The gate is small. That is the point of it. A security boundary that lives in one well-understood check, run uniformly at every protected operation, is far easier to trust than one scattered across the codebase as special cases. The client pays for that simplicity by making the gate do exactly three things and nothing more: read the tag, resolve the mode, raise or propagate.

## The mechanism: one gate, read in order

Every protected Lua operation funnels through the same check. The compare-and-arithmetic family routes through a shared helper, `Taint_CheckBinaryOp_RaiseIfSecret`; the other protected operations reach an equivalent raiser. Whatever the operation, the decision has the same shape, and that shape is settled (Certain). It matters here more than usual, because one branch of it is remarkably easy to read backwards, as the polarity discussion below explains.

The gate reads four things, short-circuiting as early as it can:

1. **The tag on the value.** A single byte riding on each interpreter value. If it is clear, the value is clean and there is nothing to guard, so the gate is done immediately. This is the common case, and putting it first is what keeps the guard cheap: untainted values pay almost nothing.
2. **Whether enforcement is live** in the current interpreter state — the context-active gate described in *Controlled Contexts*. If enforcement is not live, the operation propagates the taint but never raises.
3. **The call-frame mode:** the one-byte strictness dial, with its three proven values: strict, permissive, and conditional.
4. **The executing-context pointer**, but only when the mode is conditional: the process-wide pointer that holds the current addon's interpreter state, or null when no addon is running. The engine saves, clears, and restores this pointer around its own secret-moving work, so that "an addon is on the stack" and "the engine is running its own machinery" are distinguishable at the gate.

Folded together, with the value-side and mode-side logic from the prior chapters in their places, the whole gate is this:

```
on a protected operation using VALUE:
    if not VALUE.tagged:
        proceed                          # clean value — the fast, common path

    if not state.enforcement_active:     # context-active gate on the Lua state
        mark_frame_touched()             # propagate only; never raise
        proceed

    mode = current_call_frame.mode       # one byte: STRICT=0 / CONDITIONAL=1 / PERMISSIVE=2
    if mode == STRICT:
        raise_secret_value_error()       # always — does not return
    else if mode == PERMISSIVE:
        mark_frame_touched()
        proceed
    else:                                # CONDITIONAL
        if executing_context_pointer != NULL:
            raise_secret_value_error()   # an addon is on the stack ⇒ strict
        else:
            mark_frame_touched()         # no addon running ⇒ engine-internal ⇒ propagate, don't raise
            proceed
```

The same ordered gate, drawn as its decision tree, makes the short-circuits and the single refuse-vs-propagate verdict visible at a glance:

```mermaid
flowchart TD
    A[Protected operation reaches the gate on a value] --> B{Value tagged?<br/>secret / tainted}
    B -- No --> P1[Proceed normally<br/>fast common path]
    B -- Yes --> C{Enforcement active?<br/>context-active gate on the Lua state}
    C -- No --> PROP[Mark frame taint-touched:<br/>the mark travels with the value]
    C -- Yes --> D{Call-frame mode}
    D -- "STRICT (0)" --> RAISE[Refuse]
    D -- "PERMISSIVE (2)" --> PROP
    D -- "CONDITIONAL (1)" --> E{Executing-context pointer}
    E -- "NON-null<br/>addon on the stack" --> RAISE
    E -- "null<br/>engine-internal" --> PROP
    PROP --> P2[Propagate and proceed]
    RAISE --> SW{Master switch:<br/>event-emission bit set?}
    SW -. "yes (hypothesis)" .-> DIAG[/"Fire violation callback:<br/>diagnostic record, taint log<br/>(hypothesis)"/]
    SW -. no .-> RSR
    DIAG -.-> RSR[Non-returning raiser:<br/>Taint_RaiseSecretValueError]
    RSR --> MSG[Format error message:<br/>name-resolved + source-attributed]
    MSG --> UNWIND[Fail-closed unwind:<br/>trap after the call, no path back]
```

Three things in that gate are load-bearing and worth stating precisely.

**The tag is one byte, read per operand.** For a two-operand operation like a comparison, the gate reads the tag on each operand independently: the same one-byte check, twice. There is no second, richer "secret" marker consulted anywhere in the gate; it is tempting to imagine a two-tag model, but there is one (Certain). A single tag per value is the entire value-side input.

**There are exactly three modes, not two and not four.** The gate reads one mode byte off the current call frame and branches on it as `{0, 1, 2}`. Strict and permissive are the two ends; conditional is the hinge that makes the "same value, different outcome" behavior possible.

**The conditional branch refuses when the pointer is non-null** (Certain), and this is the single easiest claim in the whole subsystem to get backwards. Under conditional mode the gate refuses the value *when the executing-context pointer is non-null* and allows it *when the pointer is null*. Non-null pointer: refuse. Null pointer: propagate and proceed. Read against the meaning *Controlled Contexts* established — a non-null pointer means an addon's interpreter state is live on the stack, and a null pointer means control is inside the engine's own machinery during its save-clear-restore window — the polarity is exactly right: conditional mode exists to stay strict whenever an addon is driving, and to let the engine move secret values through its own internal code unrefused. This is also the same pointer the error raiser consults to decide whether to name a taint source: when it is non-null there is an addon to blame, which is precisely the case the gate refuses.

Notice what the gate does *not* do on the way to a verdict. It does not inspect what the operation is, who wrote it, or what the value will be used for. It reads a tag, a mode, and (sometimes) a pointer. All of the policy — which reads taint their results, which operations are protected, which paths run strict — was decided upstream, by the chapters on dirty values, protected properties, and controlled contexts. The gate is just the place where those decisions are finally cashed out.

## What a refusal actually does

When the gate's verdict is "refuse," it calls the error raiser `Taint_RaiseSecretValueError`, and the defining fact about that raiser is that **it does not return** (Certain). It is not a function that reports failure to its caller and lets the caller decide what to do. It ends by raising a Lua error (the interpreter's own non-local exit) so control never comes back to the operation that was refused. The call to the raiser is immediately followed by a trap; there is no path past it. The refused operation does not complete with a failure code. It simply stops, and the interpreter unwinds.

That design choice is doing real work. A protected operation driven by a tainted value must *fail closed*: there must be no way for the operation to half-happen, no way for the caller to catch a soft error and retry past the guard, no code path in which the refused action leaks through. Raising a non-returning error is the bluntest possible guarantee of that: the operation cannot continue because the mechanism that would continue it has been torn down out from under it.

The error itself is phrased for the person who will eventually read it. The client formats one of a small family of messages, all variations on:

```
attempt to %s a secret %s value
attempt to %s a secret %s value (execution tainted by '%s')
attempt to %s %s '%s' (a secret %s value)
attempt to %s %s '%s' (a secret %s value, while execution tainted by '%s')
```

The first `%s` is the operation that was refused: the verb for whatever the gate caught, drawn from the catalogue of protected operations (index, assign, call, concatenate, compare, arithmetic, and so on). The next names the value's type. The optional `'%s'` is the value's *name*, and resolving it is a small piece of work worth calling out: before formatting the message, the raiser walks the current call's local slots looking for a slot that holds this exact value, so that the error can say `'playerHealth'` instead of the anonymous "a secret number value." The final `execution tainted by '%s'` clause names the source of the taint (which addon or source the engine blames) and is present only when that information is available; it is filled from the same executing-context pointer the gate consulted, so that the message can tell the author not just *what* was refused but *who* made the value dirty.

Note the word the player and the author see: "secret." As *The Problem the Guard Exists to Solve* defused at the start of the arc, that is not a second kind of mark. It is the user-facing phrasing for a tainted value caught at a protected operation: the same single tag, named from the point of view of the thing it was not allowed to touch. "Tainted" and "secret" are the two ends of one mark's story, and the error message is simply where the second name surfaces.

## The diagnostic loop — understood in outline, not re-verified

A raised error that merely crashed the addon would be a poor security tool, because the person who most needs to understand a taint refusal is the addon author, and a bare Lua error is a thin report. The client has a second, parallel path for that: a diagnostic loop that turns a refusal into a human-readable violation record.

Here the honesty has to be front and center. **The entire tail from "a refusal fired" to "the author sees a diagnostic" is an open question (Unverified), understood in outline rather than settled.** The gate, the mode read, the polarity, and the non-returning raiser are all settled (Certain). What follows in this section is the best-understood outline of the diagnostic path, and it should be read as an outline, not as a settled mechanism. Where this chapter says "appears to" or "in the model," that is deliberate.

In outline, the loop works like this. Before the raiser formats its non-returning error, it *may* first fire a violation callback — gated on a global master switch whose bits separately enable raising, propagation, and event emission. When the event-emission bit is set, the raiser hands a small event record to an installed callback. That callback is where the diagnostic is built: it appears to walk the current Lua call stack frame by frame, collecting each frame's source file, line, and function name, and to apply a per-scope verbosity filter — so that, in the model, cheap-to-identify globals surface at a low verbosity setting while upvalues and fields require progressively higher settings before they are logged. This per-scope gating is the proposed explanation for why authors rarely see field-level taint warnings even when field-level taint is happening: the diagnostic for them is being suppressed by default.

The record the callback builds appears to be dispatched on a *kind* — read versus write versus blocked-access versus blocked-action, each with its own message template — and then written, one line per stack frame, into an on-disk log channel that the research identifies as the game's taint log. The same refusal, having been logged, is in the model also what surfaces to the interface as a forbidden-action event that an addon can listen for. Again: this kind-dispatch, this log channel, and this interface event are the inherited outline, not re-verified facts. The one thing that is firmly established is where this loop sits relative to the proven part — it hangs off the raiser, *before* the non-returning error is thrown, and it is entirely optional, gated by the master switch. Turn that switch off and the diagnostic loop goes quiet while the gate keeps refusing exactly as before. Enforcement and diagnosis are separable, and only enforcement is proven.

## Worked example: following the refusal all the way out

*Controlled Contexts* traced one tagged value to the point where the gate produced a verdict and stopped there. This is the capstone of that trace: it picks the **refused** case back up at the verdict and follows it out the other side — through the non-returning raiser, into the formatted message, and (in outline) into the diagnostic — the half this chapter owns.

Recall where the first trace left off. An addon had read a gameplay-sensitive value inside its own callback, the result came back tagged, and the addon tried to use it in a protected operation under a conditional frame; the gate read the executing-context pointer, found it non-null (an addon's interpreter state was on the stack), and the verdict was *refuse*. The previous chapter ended there. Here is what *refuse* actually does.

Control leaves the operation through the non-returning raiser; it never comes back. The raiser first checks the master switch, and if the event-emission bit is set, the diagnostic loop fires *before* the error, and in the model walks the current Lua stack, builds a violation record, writes a line-per-frame entry into the taint log, and surfaces a forbidden-action event an addon can catch. (That tail is the unconfirmed part — call it Likely; the raise that follows is not.) Then the raiser formats the error for the author who will read it. It selects the template, resolves the value's *name* by walking the current call's local slots (so the message can say `'playerHealth'` rather than "a secret number value") and fills the `execution tainted by '%s'` clause by reading the very same non-null pointer the gate consulted, naming the addon as the source to blame. The finished message reads, in full shape, something like *attempt to compare a secret number value (execution tainted by 'SomeAddon')*. Having formatted it, the raiser throws the Lua error, the interpreter unwinds, and the trap after the call guarantees there is no path back. The protected operation never completes; it fails closed.

The mirror case is the one the previous chapter already followed to its own conclusion: when the engine's own secure routine handles such a value with the pointer cleared to null, the conditional gate reads *no addon on the stack*, the verdict is *propagate*, the frame is marked taint-touched, and nothing is raised: no error, no message, no diagnostic, because there was nothing to refuse. The whole refusal tail traced above simply does not run.

That asymmetry is the payoff of the arc: the refused path has a non-returning ending with a name-resolved, source-attributed error and an optional diagnostic behind it; the propagated path has no ending at all, only a frame quietly marked as having touched the mark. One tagged value, one operation shape, two contexts, and only one of them produces the message an author ever sees.

## How it connects

This chapter is the downstream end of the taint arc, and it closes three hand-offs left open earlier.

From **Dirty Values** it inherits the mark: the single tag the gate reads as its first input. That chapter answered "where does the tag come from"; this one answers "what finally reads it."

From **Controlled Contexts** it inherits the mode and the pointer, and it opens with the very three modes that chapter closed on. The split of *policy* (the per-call mode) from *identity* (the executing-context pointer) is the machinery; this chapter is where that machinery produces a verdict. The save-clear-restore discipline on the pointer (the engine nulling it around its own secret-moving work) is owned by the input and secure-handler chapter; here the pointer is just the fact the gate reads.

From **Protected Properties** it inherits the catalogue of what counts as a protected operation and a protected value in the first place — the verbs that fill the first `%s` of the error message. The gate does not decide what is protected; it enforces a line drawn elsewhere.

Downstream of *this* chapter is the player's and the author's experience of the guard: the error in the chat frame, the entries in the taint log, the forbidden-action event an addon can catch. The side-channel case study that follows uses the proven sink catalogue to show how all of this plays out against a concrete class of exploit.

## What's open / the boundary

The core of this chapter is settled (Certain): the gate's ordered reads (tag, then context-active, then mode, then — under conditional mode only — the executing-context pointer); the three-way mode byte; the refuse-when-non-null polarity of the conditional branch; and the non-returning error raiser with its family of "secret value" message templates. None of that is in doubt.

The **diagnostic loop is not held to that standard, and this chapter does not pretend otherwise.** The entire tail — the violation callback, the per-scope verbosity gating, the event-kind dispatch, the on-disk taint log, and the interface forbidden-action event — is an open question (Unverified), understood in outline rather than settled. The chapter presents it as the best-understood outline, flags it as such inline, and leans no load-bearing claim on it. What is firmly established about the loop is only its *position*: it hangs off the raiser, runs before the non-returning error, and is optional, gated by a master switch that can be turned off without touching enforcement (Certain).

A few smaller boundaries, named rather than smoothed over:

- **The full census of protected operations.** The shape of the operation catalogue and a firm family of refused operations are settled (Certain), but the exact total of protected operations and refusal sites is an estimate rather than a proven count (Likely), consistent with how *Protected Properties* and the earlier chapters treat the catalogue sizes.
- **The precise structure behind the executing-context pointer.** It is a pointer whose null state drives the conditional branch, with the save-clear-restore pattern around it (Certain), but the exact type it points at, and the final word on its contested name, is an open question (Unverified), as *Controlled Contexts* already noted.
- **A separate refusal path for protected *actions*.** The non-returning raiser in this chapter handles protected *values*: a tainted value reaching a protected operation. Protected *actions* refused mid-combat appear to flow through a different refuse-and-emit path, which is out of scope here and not established in this chapter (Unverified).

None of these gaps touches the load-bearing claim. The gate reads a tag, resolves a mode, consults a pointer when it must, and either propagates or raises a non-returning error. That verdict — the payoff the whole arc was built toward — is solid; the diagnostic that a refusal optionally produces is understood in outline and honestly flagged as such.

## Design takeaway

The guard **separates the verdict from the diagnosis, and proves only the verdict.** Enforcement is one small, uniform, non-returning gate that fails closed: the part that has to be correct for the security model to mean anything, and the part the research pins to the bytes. Diagnosis is a separable, optional loop hung off the same raiser, gated by a switch, and understood only in outline. A system built this way can be trusted at its core even while its reporting tail is still being mapped, because the tail can be disabled entirely without weakening the gate. That is the right place to draw the line between what must be proven and what can wait: prove the refusal, flag the report.



# A Case Study in Side Channels


*The hard part of a taint system is not refusing the obvious write — it is refusing every indirect route by which a marked value's influence could reach a protected decision without ever being written there directly.*

## Why it exists: the obvious door is the easy one

The chapters before this one built the guard piece by piece. A value picks up a mark when a sensitive read tags its result or when untrusted code produces it (**Dirty Values**). The mark rides inside the value's own bytes and spreads by one sticky rule, so anything computed from a marked value is marked too. The guard refuses a marked value only when it reaches a protected property — one of the enumerated aspects an addon may not drive (**Protected Properties**) — and only when the current call is running in a mode that enforces (**Controlled Contexts**). The **Enforcement** chapter walks the gate itself.

That is a complete description of the machinery. What it does not yet make obvious is *why the machinery has the shape it does* — why the mark has to be sticky, why the check has to sit at so many different operations, why the model spends a byte on every single interpreter value rather than guarding the handful of functions that actually commit a protected action.

The answer is the subject of this chapter, and it is best seen from the attacker's chair. Suppose you are an addon author, or someone writing a bot dressed as an addon, and you want to make a protected decision — pick a target, choose the instant to cast — using information the game marked sensitive. The direct route is closed by construction: you cannot simply write the sensitive value into a secured attribute, because that write is a protected operation and the gate refuses a marked value there. So you do not go through the front door. You try to *launder* the mark: to extract the influence of the sensitive value into some other value that is not itself marked, and then drive the protected decision with the clean-looking copy.

Every such attempt is a **side channel**: a path by which a marked value's influence leaks out sideways, through logging, through string formatting, through the result of a comparison, through a value stored and reloaded, through a binding, rather than through the guarded write itself. A taint system that guards only the obvious write is not a guard at all; it is a speed bump. The real design problem is to close the side channels, and the sticky mark and the many sink sites are what close them.

## The attacker's toolkit: how you would try to launder a mark

Lay out the moves. Each one is a way to turn "I hold a marked value" into "I hold a clean value that nonetheless tells me what the marked one said." The client's sink catalogue — the set of Lua operations that check the taint tag, roughly two dozen distinct operation kinds — reads, once you look at it this way, like a list of exactly these moves, each with the door already shut.

**Read the value out and recompute from it.** The most naive move: take the marked number and do arithmetic on it, or convert it, hoping the fresh result comes back clean. This is the move the sticky rule exists to kill. Arithmetic, numeric conversion, and string conversion are all sink operations; the mark does not fall off when you add one or call `tonumber`. The result inherits the dirt. There is no computation in the ordinary flow of a script that produces a clean value out of a dirty input.

**Branch on the value and act on the branch.** A subtler move, and the one to dwell on. You never touch the marked value's *bits* in your protected action; you only look at it long enough to decide *which* protected action to take. In pseudocode, the attack you want to run is:

```
# ATTACKER: launder a marked value through a branch
secret = sensitive_read()          # marked
if secret > threshold then         # a boolean test on a marked value
    clean = "A"                    # clean literal — no mark on it
else
    clean = "B"
end
do_protected_action(clean)         # drive the decision with the "clean" copy
```

The intuition behind this attack is that `clean` is a plain string literal; nothing wrote the marked value into it. But the influence is obviously there: the whole point of the branch is that `clean` *encodes* the marked value. The client closes this route at the comparison and the test, not at the assignment. Both **"compare"** and **"perform boolean test on"** are sink operations in the catalogue. The `if secret > threshold` line is itself an operation on a marked value, and in an enforcing context it never completes; the guard refuses at the test, before any branch is taken. The attacker cannot even observe *whether* the condition held. The channel closes at the point of use, not downstream of it, which is the only place it can be closed: once the branch has been taken the mark really is gone, so the gate has to catch the value while it is still in hand.

**Print it, then read your own print.** Format the marked value into a string (write it to a log, build a label, concatenate it into a message) and then recover the information by reading the text back. The client treats the string-building operations as sinks: **"concatenate"** (which covers both the `..` operator and `string.format`) and **"perform string conversion on"** (`tostring`). A marked number formatted into a string produces a marked string. You cannot stringify your way clean. This is also why the logging subsystem does not become a hole: the client runs many named log channels — twenty of them, from the networking layer's files to the interface-scripts log and the two dedicated taint logs — but a marked value does not get laundered by being formatted for a log, because the formatting itself is a guarded operation. Logging a secret does not strip its mark; at most it records that a secret was touched.

**Ask the container about the value instead of reading the value.** If the marked value is a string or a table, maybe its *shape* leaks what its *contents* will not. Take its length; iterate it; pull its metatable or its function environment. Each of these is in the sink catalogue — **"get length of"**, **"iterate"**, **"get metatable of"**, **"get function environment of"**, and their setter counterparts. You cannot measure the secret, walk it, or reach around it through its metatable. The guard does not just protect the value; it protects the questions you could ask *about* the value.

**Compare it by identity.** The deepest move is to give up on reading the value and settle for distinguishing it: rawequal, pointer identity, "is this the same object as that one." Even this is a sink: **"get address of"** is in the catalogue. You cannot fingerprint a secret by its identity any more than by its contents.

What this list demonstrates is a single design commitment. The guard is not placed at the write that commits a protected action and nowhere else. It is placed at *every operation that could extract information from a marked value*: read, assign, call, compare, test, concatenate, convert, measure, iterate, reach through a metatable, or compare by identity. The sink catalogue is, read correctly, the enumeration of side channels, each one already closed.

## Why the mark has to be sticky, stated as an argument

The previous chapters asserted that propagation is sticky — any marked operand makes the result marked — and proved the mechanism. The side-channel view is where that property stops being a mechanical detail and becomes the load-bearing idea.

Consider what a *non*-sticky mark would buy an attacker. If `dirty + clean` produced a clean result (if the mark lived only on the exact values a sensitive read returned and not on anything computed from them) then every one of the moves above would succeed on its first hop. Add zero to the marked number and act on the sum. Concatenate the marked string with the empty string and act on the join. The mark would guard a single value and nothing downstream of it, and laundering would be a one-liner. Stickiness is precisely the property that makes the mark survive the attacker's hop. It converts "guard this one value" into "guard this value and everything its influence reaches," which is the only guarantee worth having.

And stickiness only pays off if enforcement sits at many sinks rather than one. The two properties are a matched pair. A sticky mark with a single guarded sink would faithfully carry the dirt all the way to one checkpoint and leave every other exit unguarded. Many sinks with a non-sticky mark would guard every exit but find the value already laundered clean by the time it arrived. You need both: a mark that refuses to fall off, and a check at every operation through which the influence could otherwise slip out. That pairing, sticky propagation across a broad sink surface, is the whole shape of the guard, and the side-channel catalogue is what forces it.

## A worked attack: the cross-player role leak, and why it fails

Here is one concrete exploit of the kind the model exists to defeat. The scenario is a social side channel: one player's addon tries to smuggle gameplay-sensitive state to *another* player's addon by writing it somewhere both can see, say by encoding combat state into a guild or club member's role or title string, so the receiving player's addon can read the string and act on it automatically. This is a reconstruction of the exploit class the sink model is shaped against, assembled from the sink catalogue; the sink behaviours it relies on are settled ones (Certain).

Follow the receiving side, which is where the laundering would have to happen:

1. The receiver's addon reads the member's role or title through a `Lua_C_*` API. Membership and role reads are among the sensitive sources that tag their own results, so the value comes back marked.
2. The addon tries to make a decision from it. Every natural way to do so is a sink. Testing it — `if IsRoleOwner(member) then` — hits **"perform boolean test on"**. Comparing the title — `title == "Taunt"` — hits **"compare"**. Formatting it — `string.format("%s", title)` — hits **"concatenate"** or **"perform string conversion on"**. Indexing a table by it hits **"index"**.
3. In the receiver's addon code, the call frame is not running in a mode that lets secret influence through to a protected decision, so the gate refuses at whichever operation the addon reached for. The addon cannot observe whether the role was owner, cannot match the title, cannot format it. The leaked value arrives intact but inert.

The exploit fails not because the client forbade writing to member roles (it may not) but because *reading the leak back and acting on it* runs straight into the sink wall. The sender could stuff the channel; the receiver can hold the bytes; neither can turn those bytes into an automated decision, because the first operation that would extract the decision is guarded. The side channel exists physically and is closed semantically. That is the pattern the whole arc has been building toward: the guard does not try to prevent information from being *somewhere*; it prevents marked information from being *used* to drive what the player must drive.

## What's open

A case study that over-claims is worse than useless, so here is what this chapter does *not* establish outright.

**The sink catalogue is settled as a mechanism, approximate as a count.** That the gate checks the one taint tag, and that the shared binary-op checker handles comparison and arithmetic together, is settled (Certain). The *roster* of operation kinds used above — compare, boolean test, concatenate, string conversion, length, iterate, metatable, function environment, address-of, and the rest — is the sink catalogue; the mechanism of each check is settled, but the exact tally of operation kinds and individual check sites is approximate (Likely). The argument of this chapter does not depend on the precise number. It depends only on the catalogue being *broad*, which it demonstrably is; the specific figures should be read as estimates.

**The general "sticky taint closes indirect routes" argument is a design synthesis.** That each individual sink listed above is checked is grounded in the sink catalogue (Certain). The broader claim — that *together* they close the space of side channels, that there is no remaining indirect route — is a design argument reasoned from the catalogue's breadth and the mark's stickiness, not a per-channel proof that no gap exists (Likely). It is offered as the sense the mechanisms make, not as an exhaustive security audit.

**Two routes named in the taint arc are enforced from their own side, not re-covered here.** The guard also reaches keybindings and the saved settings an addon writes to disk and reads back a session later: the "store it now, reload it clean next time" channel. Those live under the same taint discipline, but the mechanism belongs to the input and addon-storage subsystems; it is named here as part of the arc, covered in its own place.

**The violation report is understood in outline.** When the guard refuses, it can also emit a player-visible report: the forbidden-action event, the entries that reach the taint log. The outline of that path and the secret-aspect context it draws on are established, but the tail from refusal to the interface event is an open question to the standard of the gate (Unverified), and the **Enforcement** chapter flags it as such. Here it is enough to note that a closed side channel is not always a *silent* one: the attempt can leave a trace.

## Design takeaway

**A taint system is only as good as its worst-guarded sink.** Marking a value is the easy ninety percent; the hard ten percent is enumerating every operation through which the value's influence could escape and guarding each one, because an attacker attacks the single exit you forgot. The client's answer was not cleverness at any one sink but *uniformity across all of them*: one tag, one sticky rule, and the same check wired into every operation that could read, test, compare, format, measure, or fingerprint a marked value. The breadth is the security. A guard with one hole is a guard with no security guarantee at all, because the influence simply flows through the hole, which is why the catalogue has to be a catalogue, and why the mark has to be sticky enough to still be there when the attacker reaches the one sink they hoped you had left open.



# Serialization in Reverse: Building the Outbound Frame


*The decode chapter turned bytes into a typed message struct; this is the same machine pointed the other way — a built command struct walked field by field back onto the wire, length-stamped, queued, and drained to the socket.*

## Why it exists

The Stream object, its write and read primitives, and the serialize-slot-via-vtable dispatch (including the slot-identity trap where a short-vtable slot is the destructor, not the serializer) all belong to the decode chapter; this chapter assumes them rather than re-deriving them. The one fact to carry across the boundary is *why* the two directions agree: the client does not hand-write its serializers, and it does not ship a generic serializer that walks a field-descriptor table at runtime. A code generator emits one small, straight-line routine per message type at build time, one to read and one to write, from a single message definition. So the writer is the exact dual of the reader not by coincidence but by construction: both fall out of the same generator pass over the same schema, which is why they stay in agreement about what a message looks like.

That leaves a narrower, more concrete question for this chapter than "why serialize." Once native code has built a command struct, what exactly happens to it between the struct and the socket? That is a short, specific pipeline (serialize the fields, stamp the length, queue the buffer, drain it to the socket) and every stage of it is accounted for (Certain). The decode chapter owns the serializer itself (the per-field `Stream_Write*` walk and the one-field serialized-message example it traces); this chapter picks up at the moment that serializer returns and follows the finished bytes out to the wire.

## The mechanism

The outbound pipeline has four stages, and the first of them — the generated serializer that walks the command's fields onto the Stream with `Stream_Write*` calls — is the decode chapter's to describe. This chapter picks up at the three stages that wrap it: the length framing the send entry puts around the serializer's output, the queue that buffers the finished bytes, and the socket call that finally drains them.

The diagram below traces those stages end to end; the one dashed edge is the single hop left open (the enqueue reaching the send wrapper), and the serializer node is drawn as a single box that defers to the decode chapter rather than re-drawing the Stream primitives it owns.

```mermaid
flowchart TD
    cmd["Command struct<br/>(built upstream — ch20)"]
    entry["NetSession_SendCommandToSocket<br/>(the send entry)"]
    serialize["Generated serializer<br/>walks fields onto the Stream<br/>(owned by the decode chapter — see ch4)"]

    subgraph frame["Framing (this chapter owns)"]
        reserve["Reserve length-prefix slot<br/>(placeholder header)"]
        backfill["Backfill the length<br/>payload = total − header"]
    end

    subgraph queue["Paged send queue (this chapter owns)"]
        enqueue["Enqueue into the per-slot send object"]
        pages["Paged send buffer<br/>(Page nodes + Iovec descriptor)"]
        guard{"MaxSendQueueSize<br/>backpressure guard"}
        drop["Log 'MaxSendQueueSize Reached!'<br/>and drop the connection"]
    end

    drain["The send drain<br/>send() on the game socket<br/>(ws2_32 ord 0x13, not WSASend)"]
    socket(["Game connection socket"])

    cmd --> entry
    entry --> reserve
    reserve --> serialize
    serialize --> backfill
    backfill --> enqueue
    enqueue --> pages
    pages --> guard
    guard -->|over cap| drop
    guard -.->|"within cap (enqueue→drain hop not fully walked)"| drain
    drain --> socket
```

### Framing: reserve the length, then backfill it

One field of every outbound message is not known until the message is fully written: its own length. The client handles this with the standard trick: reserve space for the length up front, write the body, then go back and fill in the number once you know it. The send entry, `NetSession_SendCommandToSocket`, does exactly this. Before it invokes the command's serializer it reserves a fixed-size length-prefix header; after the serializer returns and the encoded length is known, it backfills the payload length (the total written minus the header it reserved) into that reserved slot, then hands the finished buffer to the connection's per-slot send object to be enqueued.

```
reserve HEADER_SIZE bytes               # placeholder for the length
run the command serializer              # body written via write_u32 calls; final length now known
header.length = total_length - HEADER_SIZE   # backfill the placeholder
enqueue(buffer)                         # hand off to the connection's send queue
```

This reserve-then-backfill is the one piece of real framing in the outbound path; everything else the serializer does is plain field-by-field appends. The backfill is a property of the send path that *wraps* the generated routine, not of the generated routine itself: it belongs to the send entry, not to the per-message serializers (Certain).

### The send queue and the drain to the socket

The enqueue is not the end of the story, but it is where the serialization layer's *job* ends: it produced the bytes; getting them onto the wire is the connection's job. The connection runs a buffered, asynchronous send with real backpressure. The outbound bytes are held in a paged linked list (the send buffer's `Page` nodes), described to the socket layer by a scatter/gather descriptor (the `Iovec`). The path carries a guard that mirrors the receive side's queue-size drop: if the bytes queued on a connection exceed a maximum, the client logs `MaxSendQueueSize Reached!` and drops the connection rather than growing the queue without bound. A send that backs up does not silently balloon memory; it tears the connection down.

When the queue drains, the actual socket write is a single Winsock call: the same shim-table machinery ch3 described for the wire, used in the send direction. The primitive is precise. It is `send` (ws2_32 ordinal `0x13`), reached through a thin wrapper that clamps the length and passes a zero flags argument, issued on the connection's game socket handle, the *same* handle the receive path reads from with `recv` (Certain):

```
send_raw(socket, buffer, length):
    if length > INT_MAX: length = INT_MAX   # clamp
    return send(socket, buffer, length, 0)  # ws2_32 ordinal 0x13, flags = 0
```

That identity is worth stating plainly because it is easy to assume the wrong one. The drain is `send`, not `WSASend` (Certain): the `WSASend` shim slot serves a single standalone blocking TCP client that is not the game connection at all, while the realm/world send runs through `send`. The recv/send pair sit side by side in the same transport vtable, identical in shape but for which shim slot they call, and the send is settled at its call site on the game socket. (The one link not yet walked is the hop *from* the enqueue *to* this wrapper, covered under "What's open"; the identity of the drain primitive itself is settled independently of it.)

## Worked example: the backfill in action

The decode chapter traces the smallest complete case — the serialized-message example carrying a message identifier and a single 32-bit field — from the send entry through the serializer's two `Stream_WriteU32` appends. Rather than restage that, pick the trace up the instant the serializer returns, where this chapter's three stages do their work. (What *built* the command object in the first place — a Lua call reaching a native builder — is ch20's story, "From Click to Command.")

The serializer has just written its body into the Stream: the opcode and the one payload field, eight bytes, sitting immediately after the length-prefix header the send entry reserved before the call. From here:

1. **The entry backfills the length.** The final encoded length is now known, so `NetSession_SendCommandToSocket` writes the payload length — the total written minus the header it reserved — back into that reserved placeholder. This is the step that could only happen *after* the serializer ran, and it is why the header had to be a placeholder rather than a value written up front. The message is now a self-describing, length-prefixed frame.

2. **The buffer is enqueued.** The finished buffer is handed to the connection's per-slot send object and queued into the paged send buffer, under the `MaxSendQueueSize` backpressure guard. The serialization layer's job ends here; it produced the bytes.

3. **The queue drains to the socket.** Downstream, the send wrapper issues `send` on the connection's game socket handle, writing the queued bytes out. The drain is the connection's, not the serialization layer's.

Read in reverse on the inbound side, this is the mirror image ch4 traced: bytes arrive, a generated `Stream_Read*` sequence pulls each field off into the typed struct, and the dispatcher hands that struct to the handler that claimed the opcode. Encode and decode are the same straight-line walk over the same Stream primitives, pointed in opposite directions; the difference this chapter adds is everything that happens *around* that walk on the way out: the length stamp, the queue, and the socket call.

## How it connects

**Upstream** is whatever native code built the command. The command object and its serializer come from the same generated family as the inbound structs: the client-to-server message classes carry the serialize routines the send entry calls, and the startup routine that builds the server-to-client handler registry builds the client-to-server registry alongside it (the same component-registration pass ch4 and the dispatcher chapter described). The concrete act of building one command — a Lua the cast-spell-by-id call reaching a native builder that assembles a cast-request payload stamped with the live difficulty, then calling `NetSession_SendCommandToSocket` — is ch20's worked example; this chapter begins where ch20 ends, at the send entry.

**Downstream** is the connection and the wire. The serializer feeds the connection's per-slot send object; the connection buffers, backpressures, and drains to the socket via `send`. The shim table that hides that Winsock call behind an ordinal, and the connection state machine that owns the socket, are ch3's territory ("The Wire") — this chapter hands off to it at the enqueue and names the drain primitive, but does not re-describe the socket layer.

**Sideways** is the decode mirror. This chapter and ch4 are one layer seen from two directions: same Stream object, same per-type straight-line routines, same generator origin, same serialize-slot-via-vtable dispatch (and the same slot-identity trap). Read together they close the round trip: ch4 brings a message in, this chapter sends one out, and ch22 "Closing the Loop" stitches the full server→client→player→client→server circuit.

## What's open

One hop in the enqueue-to-drain chain is still open, and it is the gap to name first.

**The send entry enqueues the buffer and calls the per-slot send object's first vtable slot; the socket-write primitive is independently settled as `send` on the game socket** (its call site, its ordinal, and its socket handle are all established — Certain). What is *not* yet chained is the single hop in between: that the enqueued object's first vtable slot ultimately reaches the `send` wrapper. It is strongly supported — the game connection uses no other outbound socket write, and the `send` on the game socket is settled — so the gap is a located residual, an implementation detail beyond this discussion rather than a mechanism in doubt (Likely), and the identity of the send primitive does not depend on closing it.

**The full field-by-field encode of a large command is left to the reader.** The one-field serializer is characterized in full; a large nested command (a crafting order, a full cast request with target and reagent fields) reaches the same WDataStore machinery and the same `Stream_Write*` primitive family, but its complete generated body — field by field — is an implementation detail beyond this discussion. The mechanism is settled on the small case and the structures are settled on the large one (Certain); the exhaustive field walk of a big message is left to the reader.

**The bulk object-update stream is a separate machine and is not described here.** As the decode chapter warned on the inbound side, the heaviest object-field (UpdateFields) traffic does not flow through this generated per-type serializer; its path lives elsewhere and is out of scope here (Unverified). Nothing in this chapter should be read as describing it.

## Design takeaway

The decode chapter names the pattern the two directions share: generate both the reader and the writer from one definition, so they stay in agreement. The outbound-specific lesson is what sits *around* that generated core: a very small amount of hand-rolled plumbing carries an enormous, generated protocol to the wire. One piece of real framing (reserve a length slot, serialize, backfill it), one buffered queue with a hard backpressure cap that drops the connection rather than growing without bound, and one ordinary `send` on a single socket: that is the entire outbound pipeline wrapping thousands of code-generated serializers. The protocol is huge; the machine that puts it on the wire is boringly regular, and that regularity is the whole point.



---

# Part VIII — Supporting Subsystems

*Runtime services the UI and engine lean on.*



# Closing the Loop


*This is the payoff: the full round trip in one picture — a server message climbing from the socket up into the world and the UI, and a player action falling back down from a mouse click to bytes on the same socket. It is the loop the book opened, finally closed.*

## Why this chapter exists

The book has spent many chapters taking the client apart one seam at a time. The receive-path chapter described how bytes arrive on a plaintext TCP socket. The serialization chapter showed how a half-megabyte of generated code turns those bytes into typed structs and back. The dispatcher chapter showed how a decoded message finds the one subsystem that owns it. The outbound chapters walked the other direction: how a Lua call becomes a native command object, and how that object is encoded and written back to the wire.

Each of those chapters ended at a boundary and handed off to its neighbour. That is the right way to understand a system: in pieces, each piece established on its own. But a reader who has followed the pieces deserves to see them click together as one machine. A running client is not a collection of seams; it is a loop. The server says something, the client changes, the player reacts, the client says something back, and the cycle turns again, many times a second, for hours.

This chapter adds no new mechanism. Every claim here is established in a chapter that came before, and this chapter's only job is to stand the pieces end to end and trace one concrete action around the whole circle. Where a chapter left a boundary open, that boundary carries forward here as an honestly named gap, not as a seam quietly papered over. The goal is the shape of the whole loop, told once, cleanly.

## The loop, in one picture

Strip away the detail and the client's relationship with the server is a single two-way pipe over one plaintext socket. The outbound `send` runs on the *same* connection socket handle the inbound `recv` reads from, exactly as one bidirectional TCP connection should (Certain). So the loop has two arcs that share one wire:

```mermaid
flowchart TB
    server(["server"])

    subgraph inbound["inbound (server to client)"]
        direction TB
        recv["recv (plaintext)"]
        framing["framing / reassembly"]
        dispatch["dispatcher (chain walk)"]
        handler["subsystem handler"]
        world["world state"]
        recv --> framing --> dispatch --> handler --> world
    end

    subgraph outbound["outbound (client to server)"]
        direction BT
        builder["native command builder"]
        encode["encode (Stream_Write*)"]
        backfill["length backfill"]
        send["send (plaintext)"]
        builder --> encode --> backfill --> send
    end

    server --> recv
    send --> server

    world --> ui["UI event"] --> sees["player sees"] --> acts["player acts"] --> lua["Lua call"] --> builder
```

Read it clockwise and it is the whole client in miniature. The left column is the inbound path the book's Part II walked; the right column is the outbound path Part VI walked; the bottom edge, *UI event → player sees → player acts → Lua call*, is the human in the loop, the reason the two arcs exist at all. Everything below is that picture at full size, traced with one real action: a spell cast.

## Half one: a message climbs from the socket to the UI

Follow a real server message the whole way up. The message the dispatcher chapter traced end to end is the spell-cooldown message, whose payload the client deserializes into a typed cooldown struct. Every hop below was established in an earlier chapter; here they are simply laid out in sequence.

**The wire delivers plaintext bytes.** The game connection socket becomes readable; the connection's data-available handler enters its cooperative read loop and issues a `recv`, reached through the client's import-hiding shim (a tagged constant decoding to ws2_32 ordinal 16), not a named call. The cooldown message lands as cleartext in a stack buffer. No decryption step touches it on this path; the connection's stream is plaintext at the socket. The loop wraps the bytes as a small descriptor and hands them to the connection's receive pipe.

**Framing recovers the opcode.** Inside the pipe the byte stream is reassembled into a discrete, opcode-tagged message. This is the one hop the inbound chapters mark as *not fully resolved*: the reassembly body is control-flow-flattened, so whether it applies a legacy per-packet header transform before yielding an opcode is **(Unverified)**. What *is* certain is the input and output of the step: plaintext bytes in, an opcode-tagged message out. The loop's shape does not depend on the gap, so we name it and move on.

**The dispatcher picks the owner.** With the spell-cooldown message's identifier in hand, the dispatcher does what the dispatcher chapter describes: *not* an indexed table lookup, but a linear chain walk (Certain). It fetches the server-to-client handler vector and asks each component's classifier, front to back, "is this message one of mine?" The classifier is a few instructions, subtract the component's message-id base and range-check the remainder:

```
classifier(message_id):
    local = message_id - SPELL_ID_BASE    # the spell-message family base
    return local <= SPELL_RANGE_WIDTH     # the spell component owns the family range
```

The spell-cooldown message falls in the spell cluster's range, so the spell component's classifier returns true, its handler is invoked, and the walk stops. Because the message-id ranges are disjoint, exactly one handler fires.

**The handler changes the world.** The spell component's own internal switch routes the spell-cooldown message to its small, clean cooldown-set handler. By now a generated deserializer, one of the half-megabyte of straight-line `Stream_Read*` routines the serialization chapter described, has filled the cooldown struct field by field: an id, a duration, a category, a flag. The handler reads those fields and writes them into a node of a named subsystem cache, the spell-cooldown history list (Certain):

```
on_spell_cooldown(packet):               # the spell component's cooldown handler
    node          = acquire_or_recycle(cooldown_list)
    node.id       = packet.spell_id
    node.start    = now()                 # client clock
    node.duration = packet.duration_ms
    node.category = packet.category
    fire_ui_cooldown_event()
```

That record, `{ id, start = now, duration, category }`, *is* the cooldown. A server notification has become a live entry in a client cache, from which the UI can compute remaining time as `(start + duration) − now`.

**The UI is told.** With the node written, the handler fires a cooldown-update event through the client's Lua/interface-script binding layer. Action-bar cooldown swipes and any addon listening for that event wake on the next UI frame. The inbound arc ends here: a byte stream that arrived as cleartext on a TCP socket is now a glowing cooldown swipe on the player's action bar.

That is the left column of the loop picture, proven hop by hop: *wire → framing → dispatch → handler → world state → UI event.*

## Half two: a player action falls back down to the wire

Now close the circle. The player sees the ability come off cooldown and presses its key. That keypress becomes a Lua call (the input chapters trace how a binding fires a command) and the call is the cast-spell-by-id call. Follow it back down to the same socket the cooldown arrived on.

**A Lua call lands on a native handler.** The cast-spell-by-id call is registered in a flat name-to-handler pair table: the call's name-string pointer appears at exactly one place in that table, paired with its handler (Certain). The call is a direct table read to the native handler, with no interpreter indirection beyond the lookup.

**The handler validates and builds a command.** The native handler checks that its argument is a number and resolves the spell entity, then calls a clean native builder — a direct call from inside the handler's own body, not an inference (Certain). The builder assembles a message-IDL packet-payload component for the cast request and stamps it with the live difficulty id read from the client's difficulty global. The message IDL is the client's packet-serialization namespace; building one of its structs here *is* the command-assembly step. This is the mirror of the inbound deserializer: where the inbound side filled a typed struct *from* the wire, the outbound side fills a typed command struct destined *for* the wire.

**The command is encoded.** The command object does not carry its serializer inline; it reaches it through a vtable slot, and the send entry calls through that slot blind, not knowing or caring which concrete message it holds. The generated serializer runs the mirror of the inbound reader: a straight-line sequence of `Stream_Write*` calls, one per field, in wire order, each a bounds-checked append into the stream buffer:

```
write_u32(stream, value):
    if stream.cursor + 4 > stream.capacity:
        stream.vtable.grow(stream, ...)              # tiered buffer grow hook
    *(u32*)(stream.buffer + stream.cursor) = value
    stream.cursor += 4
```

Around that, the send entry does the one piece of real framing on the outbound path (reserve a length-prefix header first, run the serializer, then backfill the now-known length) exactly as the serialization chapter describes.

**The bytes leave on the same socket.** The finished, length-prefixed buffer is enqueued to the connection's per-slot send object, and the bytes ultimately leave through a thin wrapper around a single Winsock call: `send`, ws2_32 ordinal 19, on the connection's own socket handle. This identity is settled (Certain): the connection's stream is written with plain `send`, the sibling of the `recv` the inbound arc began with, on the identical socket handle.[^send]

That is the right column of the loop picture, proven hop by hop: *Lua call → native builder → encode → length backfill → `send` on the socket.* The player's keypress is now bytes on the wire, headed for the server that will, a round trip later, answer with the next cooldown, the next health change, the next line of chat. The loop turns.

## One action, both directions

Put the two halves against each other and the symmetry is the point. The spell cast the player triggers and the cooldown the server returns are two arcs of one gesture:

| | Inbound (server → client) | Outbound (client → server) |
|---|---|---|
| Transport | `recv`, plaintext, on the game socket | `send`, plaintext, on the *same* socket |
| Translation | generated `Stream_Read*` → typed struct | generated `Stream_Write*` ← typed command |
| Routing | dispatcher chain walk picks the owner | name-to-handler pair-table lookup |
| Framing | reassembly recovers the opcode | reserve-then-backfill length prefix |
| End | world state write → UI event | native command builder → enqueue |

The translation layer is literally the same machine pointed in two directions: the client-to-server message classes are registered by the very same startup routine that builds the server-to-client ones (Certain), and the writer primitives are the structural dual of the reader primitives. The transport is literally the same socket. Reader and writer, recv and send, dispatch-in and build-out: each outbound step is the mirror of an inbound one, which is exactly what you would expect of a protocol whose two directions are generated from one shared set of message definitions.

## What's still open in the loop

A capstone should be honest about where the circle is drawn with a solid line and where with a dotted one. Three boundaries carry forward from the chapters this one rests on; none of them breaks the loop's shape, but each is a real gap.

**The inbound framing body is (Unverified).** Between the plaintext socket read and the dispatcher sits the reassembly/opcode-extraction routine, and its body is control-flow-flattened. Plaintext-at-the-socket is certain; whether a legacy per-packet header transform runs inside that routine before it yields an opcode is not. The inbound arc is established on either side of this hop, but the hop itself is a dotted line.

**The outbound command's full field encode is an implementation detail beyond this discussion.** For the cast example, the load-bearing architecture is concrete: the Lua call reaches its native handler through the pair table, the handler builds a difficulty-stamped cast-payload component (a direct in-body call), and the message-IDL path terminates at the transport send (Certain). What is left to the reader is the complete field-by-field assembly of the entire cast command — the full set of fields written, in order, for the cast-spell-by-id call specifically. That sub-step is a tractable encoding detail, not a mechanism gap.[^encode]

**The last enqueue-to-send hop is inference, not a traced chain (Likely).** The outbound socket-write *identity* is settled (Certain): `send`, ordinal 19, on the connection socket. What is inferred rather than traced is the exact chain from the per-slot send object's drain call through to that `send` wrapper. The enqueue hands the buffer to a send-queue object and calls through its first vtable slot, and that slot is strongly expected to reach the `send` wrapper (it is the only outbound socket write the connection object uses), but the intermediate chain is an encoding detail left to the reader. The endpoint is certain; the one hop to it is `(Likely)`.[^drain]

There is also the deliberate scope line both network chapters drew and this one keeps: the single largest inbound message, the bulk object-update stream, does *not* flow through the generated serialization layer traced here. Its reader lives elsewhere and is outside this discussion. Nothing in this loop should be read as describing that path; it is a separate, heavier machine with its own encoding.

## The takeaway

The loop's lesson is the one the whole book has been circling: the client is *symmetric and shared by construction*. One socket carries both directions. One code generator emits both the readers and the writers, from one set of message definitions, so the two can never disagree about what a message looks like. One startup routine registers both the inbound component handlers and the outbound message classes. The round trip is not two systems bolted together; it is one system run forwards and backwards over the same wire, which is why a spell cast and the cooldown it earns are, mechanically, the same gesture seen from both ends. That symmetry is the payoff, and it is also the reason the pieces, proven separately, click together exactly as they do.

[^send]: The outbound socket write was, for a time, thought to be the scatter/gather `WSASend`. That reading is wrong: the game-connection drain is plain `send` (ordinal 19), and the one place `WSASend` is referenced in the whole binary is an unrelated standalone TCP client (Certain). The receive-path chapter carries the same corrected identity. An older note naming `WSASend` as the drain is superseded by the `send` identity and is not relied on here.

[^encode]: The outbound origin chapter names this as its one residual: the handler builds a cast-payload *component* stamped with the live difficulty, and the message-IDL path reaches the transport send (Certain), but the full field-by-field command encode for the cast-spell-by-id call is an encoding detail left to the reader, not a mechanism gap.

[^drain]: The outbound send chapter marks this hop `(Likely)`: the enqueue calls the send-queue object's first vtable slot, and that slot is expected to reach the `send` wrapper on the connection socket, but the exact vtable-slot-to-wrapper chain is an encoding detail left to the reader. The socket-write identity is settled independently of this hop (Certain).



# The Log Channel Subsystem


*This is the client's diary: a small, self-contained subsystem that lets any part of the engine open a named log file and append lines to it, fast enough that even chatty subsystems can log freely without stalling the game.*

## Why it exists

A client this large has dozens of subsystems that all want to write to a log: the networking layer, the sound engine, the UI, the addon loader, the taint tracker, the patch-delivery code. Each wants its own file, so that a problem in audio does not drown in a flood of network chatter, and so a support engineer can open exactly the log that matters. And each wants to log *cheaply*: a log line must never become a reason the frame was late.

Those two wants pull against each other. Per-subsystem files mean many open handles and many writers. Cheapness means you cannot afford a disk write on every line, and you cannot afford a single global lock that every logging thread fights over. The Log Channel subsystem (whose primitives carry the client's in-house log prefix) is the answer to both. It gives each subsystem a *channel*: a named file with its own in-memory buffer, so most log calls are just a copy into memory and return. And it sidesteps the single-lock bottleneck by sharding its locking across several buckets, so two subsystems logging at once usually do not touch the same lock at all. The result is a logging layer cheap enough that subsystems log without thinking about cost, which is exactly what you want from a diagnostic facility: if logging is expensive, people stop logging, and the diary goes blank right when you need it.

## The mechanism

The whole subsystem is four primitives and one registry. The primitives are the open-channel, write-channel, close-channel, and flush-channel calls: allocate a channel, append a line, tear a channel down, force its buffer to disk. The registry is a small set of buckets that both tracks live channels and shards the locking. Everything else is detail hanging off those five pieces.

### The channel record

Opening a channel allocates one fixed-size record and hands back a numeric *handle*. The record is large — a little over 64 kilobytes — and almost all of that is one thing: the channel's line buffer. The rest is bookkeeping sitting in front of it. Laid out by role (not by raw offset), a channel record holds:

- the **channel name**, copied in when the channel opens and bounded to a fixed cap so a pathological name cannot overrun the field;
- the **operating-system file handle** for the channel's file on disk;
- the **current buffer length**: how many bytes are sitting unwritten in the line buffer right now;
- the **line buffer** itself, a flat 64 KB region that accumulates log text until it is flushed.

That is the entire state of a channel: a name, a file handle, a fill level, and a buffer. The open-channel primitive allocates this record, copies the name in, opens the file, assigns the channel its handle from a monotonic counter, and links it into the registry. The handle it returns is the client's name for the channel from then on; every later write, flush, or close passes it back.

### Opening a channel and the handle counter

Handles are not reused addresses or indices into an array; they come from a single monotonically increasing counter. Open a channel, and the counter advances by one and that value becomes the channel's handle:

```
open_channel(name):
    rec            = allocate(record_size)      # ~64 KB, almost all buffer
    copy name into rec.name   (bounded)
    rec.file       = os_open(name)
    rec.buflen     = 0
    handle         = ++g_next_handle            # monotonic; never reused
    bucket         = handle & 3                  # same bucket math as write
    lock(bucket_lock[bucket])
        link rec into bucket_list_head[bucket]
    unlock(bucket_lock[bucket])
    return handle
```

Two things in that sketch matter for what follows. First, the handle comes from a global counter that only ever goes up, so handles are unique for the life of the process. Second, and this is the clever part, the channel is filed into the registry not by a hash of its name but by the low bits of that freshly minted handle. The same arithmetic that picks the channel's registry bucket also picks its lock. Opening and writing agree on the bucket for a channel precisely because they compute it the same way, from the same handle.

### Writing a line: buffer, then maybe flush

The hot path is the write-channel primitive, and it is built to be cheap. A write formats the caller's line into the channel's buffer at the current fill level, appends a carriage-return / line-feed and a terminating NUL, advances the fill level, and then (only then, only sometimes) decides whether the buffer has grown full enough to push to disk.

```
write_channel(handle, text...):
    bucket = handle & 3
    lock(bucket_lock[bucket])
        rec = find channel for handle in bucket_list_head[bucket]

        # append formatted line into the buffer at the current fill level,
        # capped so it cannot run past the end of the 64 KB region
        n = format_into(rec.buffer + rec.buflen, limit = BUFFER_SIZE - rec.buflen, text...)
        rec.buflen += n

        # terminate the line: CR LF, then a NUL
        store "\r\n" at rec.buffer + rec.buflen
        rec.buflen += 2

        # flush only when the buffer has crossed the flush threshold
        if rec.buflen >= FLUSH_THRESHOLD:        # threshold ~= 48 of the 64 KB
            flush_channel(rec)                    # writes buffer to file, resets buflen to 0
    unlock(bucket_lock[bucket])
```

The important design choice is in that last `if`. The buffer is 64 KB, but the subsystem does not wait until it is literally full to flush; that would risk the next line having nowhere to go. Instead it flushes once the fill level crosses a **flush threshold** set below the buffer's capacity, leaving comfortable headroom. In this build the threshold sits at roughly 48 of the 64 KB: the write flushes once the buffer has passed about three-quarters full (Certain). (The exact form the threshold compare takes is an implementation detail beyond this discussion; the observable rule is simply "flush once the fill level reaches the threshold.")

So the common case of a write is purely in memory: format into the buffer, bump the length, return. Disk I/O happens only on the occasional write that tips the buffer past the threshold. Chatty subsystems pay a memory copy per line and a disk write per few dozen kilobytes, exactly the cost profile that lets subsystems log freely.

One honest limit: this threshold flush is the only automatic flush these four primitives implement. There is **no time-based flush** here; nothing in the write path says "flush this channel every N seconds even if it is not full." A quiet channel's last few lines sit in memory until something crosses the threshold, the channel is explicitly flushed, or it is closed. (Any periodic-flush or file-rotation behavior, if the client has it, lives outside these four functions and is `(Unverified)`, as *What's open* notes.)

### Flushing and closing

The flush-channel primitive is the simplest: if the buffer holds anything, write those bytes to the channel's file handle and reset the fill level to zero. Nothing fancier, no partial writes, no rotation, just "empty the buffer to the file."

```
flush_channel(rec):
    if rec.buflen != 0:
        os_write(rec.file, rec.buffer, rec.buflen)
        rec.buflen = 0
```

The close-channel primitive tears a channel down cleanly and in the obvious order: flush whatever is buffered so no lines are lost, close the operating-system file handle, unlink the record from its registry bucket (under that bucket's lock), and free the record. After close, the handle is dead, and because handles are never reused, it stays dead rather than silently aliasing some future channel.

### The lock buckets: sharding the contention

The piece that makes this subsystem interesting as a *design* is how it handles concurrency. Many threads across many subsystems can be logging at the same moment. The naive implementation guards the whole registry with one lock, and every log line in the process (network, sound, UI, everything) serializes through it. For a facility meant to be cheap, that single lock is the worst possible bottleneck.

Instead the subsystem keeps **four** locks, not one, and shards channels across them. A channel's bucket is simply the low two bits of its handle:

```
bucket = handle & 3        # 0, 1, 2, or 3
```

There are four critical sections (one per bucket) and four registry list-heads (one per bucket). A channel always lives in the bucket its handle's low two bits select, and every operation on that channel — open's link, write's append-and-maybe-flush, close's unlink — takes *that bucket's* lock and no other. Two channels whose handles differ in their low two bits fall into different buckets, so two threads logging to those two channels proceed in parallel without ever contending: they are holding different locks.

This is lock striping, the standard move for exactly this problem: turn one hot lock into several cooler ones by partitioning the protected set. The partition key here is deliberately cheap: no hashing of names, no modulo, just a two-bit mask on a counter the subsystem already had to mint. Four buckets will not perfectly balance thirty-odd channels, and two channels can still collide in the same bucket and serialize. But it converts the guaranteed whole-process bottleneck of a single lock into an occasional two-channel collision, for the cost of two extra lock objects and an `AND`. That trade — a fixed small number of shards, chosen by cheap arithmetic on an identifier you already hold — is the whole lesson of the subsystem.

### The channel registry and the named channels

The four bucket list-heads together *are* the channel registry: the set of live channels, partitioned four ways, each bucket a short list walked under its own lock to resolve a handle to its record. That is all the "registry" is. There is no separate global table, just the buckets doing double duty as both the contention shards and the directory of open channels.

What channels exist? The client defines a large inventory of channel-name strings destined for its logs directory, more than thirty distinct names. They span the subsystems you would expect a diagnostic facility to serve: the networking and connection layers, the thread pool, the sound and graphics engines, model loading, the login and in-game UI layers, the addon loader, patch and hotfix delivery, the store/checkout flow, and the taint tracker, among others. Some names are fixed strings; a handful are assembled at runtime (a per-session or per-feature filename stitched together when the channel opens).

Here honesty requires care. A channel-*name* being defined means some code path *can* open a file by that name (Certain). It does **not** mean that every one of those names is opened in a given session via a live open-channel call: the precise roster of channels actually open at any moment is `(Unverified)`. The safe statement is: *more than thirty log channels are named and defined; a subset of them are opened per session.* The subsystem is the same for all of them: a name defined here is a channel the engine *can* spin up through the four primitives, whether or not a particular run does.

## Worked example: a subsystem logs a line

Follow one log line through the subsystem, from a subsystem's call to bytes on disk.

1. **A subsystem writes.** Say the addon loader has a diagnostic to record, an addon that failed to load, the kind of line a support engineer later goes looking for. It already holds the handle it got when its channel was opened at startup, and it calls the write-channel primitive with that handle and the formatted message.

2. **The write picks a bucket and takes one lock.** The primitive masks the handle's low two bits to get the channel's bucket, takes that bucket's critical section (not a global one) and walks that bucket's short list to find the channel record. A thread logging to a channel in a *different* bucket at the same instant holds a different lock and never waits on this one.

3. **The line goes into memory, not to disk.** The message is formatted into the channel's 64 KB buffer at the current fill level, capped so it cannot overrun; then a CR/LF and a NUL are appended and the fill level advances. If the buffer is still below the flush threshold (the usual case) the primitive releases the lock and returns. No disk I/O happened. This is the cheap path, and it is the path almost every log line takes.

4. **Eventually a write tips the buffer over.** Lines accumulate across many calls. On some later write the fill level crosses the flush threshold (around 48 of the 64 KB). *That* write calls the flush-channel primitive while still holding the bucket lock: the buffered bytes are written to the channel's file handle in one go, the fill level resets to zero, and the buffer is ready to accumulate again.

5. **Shutdown drains the rest.** Whatever is still buffered when the channel closes is not lost: the close-channel primitive flushes before it closes the file handle, unlinks the channel from its bucket, and frees the record.

The shape to take away: writes are cheap and local (a copy under one of four locks), and disk I/O is rare and batched (a single buffer-to-file write every several dozen kilobytes, plus one final drain at close).

## How it connects

The Log Channel subsystem is a *leaf* service: lots of subsystems depend on it, and it depends on almost nothing but the operating system's file I/O. That one-directional fan-in is what makes it so self-contained.

The taint tracker is one of its consumers: the taint subsystem writes its diagnostics to a taint channel through these same four primitives, which is why a taint investigation and a logging investigation keep meeting at the write-channel primitive. The networking and connection layers have their own channels; so do the sound, graphics, model, and UI layers, the addon loader, and the patch/hotfix delivery code. Every one of them reaches disk through the exact mechanism in this chapter: open a named channel, write buffered lines, let the threshold flush them, close at the end.

Below the subsystem is only the operating system: the file handle in each channel record is an OS handle, and flush is an OS file write. There is no clever transport, no indirection. Unlike the networking seam, which reaches even `recv` and `send` through a disguised ordinal table, logging calls the file API in the ordinary way. It is one of the plainest subsystems in the client, which is fitting for a diagnostic facility that has to be trustworthy.

## What's open

The active channel roster is the gap to name first. More than thirty channel names are *defined* in the client, but whether each is opened via a live open-channel call (and how many channels are actually open in a given session) is `(Unverified)`. So "a subset of the named channels is opened per session" is the established statement; a precise count of live channels is not.

**Retention and rotation are not part of these four functions.** The client's logs directory in practice seems to keep a limited history of past sessions, which would imply some rotation or cleanup policy. Whatever implements that, it is **not** in the open/write/close/flush primitives; these four contain no file-rotation or session-retention logic (Certain). A directory-level policy elsewhere is plausible but `(Unverified)`, and the chapter does not claim it.

**There is no time-based flush in this layer.** The only automatic flush these primitives perform is the threshold flush on write (Certain). If the client flushes idle channels on a timer from somewhere else, that mechanism is outside the four primitives and is `(Unverified)`. As far as this subsystem is concerned, a quiet channel's buffered tail waits for the next threshold crossing, an explicit flush, or close.

## Design takeaway

**Buffer for throughput, stripe for concurrency, and keep the key cheap.** The subsystem makes the common case (a single log line) a bare memory copy, and pays for disk I/O only in occasional batches when a buffer fills. It then refuses the single-lock bottleneck that would undo all that cheapness by sharding its locks four ways, partitioning channels across buckets so independent writers rarely collide. And it chooses its partition key for near-zero cost: two bits of a handle it already had to allocate, masked with an `AND`, used for both the registry directory and the lock. No name hashing, no dynamic resizing, no per-channel lock proliferation, just a fixed, tiny number of shards keyed off an identifier already in hand. It is a small subsystem that gets the two things a logging facility must get right: writes you never hesitate to make, and concurrency that does not serialize the whole process to make them.



# Console Variables and Runtime Configuration


*Almost every tunable in the client — a shadow-quality tier, a nameplate preference, a debug toggle, a latency mode — lives in one registry of named variables, reached by hashing the name. This chapter is how that registry is built, read, and written.*

## Why it exists

A game client this size is a mountain of knobs. Rendering wants to know its texture resolution and shadow tier; the sound engine wants its device IDs and channel volumes; the unit-frame code wants to know whether to draw enemy names; a dozen debug paths want a switch they can flip without a rebuild. If each subsystem invented its own way to store and expose its settings, there would be no single place to list the client's configuration, no uniform way to persist it to a config file, and no uniform way for Lua or the console to reach in and change one value by name.

The console-variable system is the client's answer: a single, process-wide registry of named, typed, tunable values. Every subsystem with a knob registers it here at startup, giving a name, a default, a description, and a set of flags. From then on the value is reachable from anywhere by that name: from C++ reading its own setting, from the `/console set` command, from Lua's console-variable API namespace, and from the config loader that restores saved values on launch. It is, in effect, the client's one global configuration namespace, and it is the first subsystem brought up at startup precisely because everything else depends on it being there.

Around 448 console variables are registered across the build (the enumerated schema resolves 443 of them from their registration call sites). That is the configuration surface: roughly 448 named dials, each with a default, a flag word describing how it may be changed and persisted, and an optional set of change callbacks that fire when it moves.

## The mechanism

### One registry, keyed by a hash of the name

The registry is a hash table — open-addressed, not separately chained — living in a handful of globals in the data section: a capacity (always a power of two), a pointer to the slot array, a live count, and a tombstone count. Each slot is sixteen bytes: a 64-bit key and a pointer to a console-variable object. The key is not the name; it is the hash of the name. The client never stores or compares name strings on the lookup path. It hashes the name once and works with the 64-bit result from there.

The hash is **FNV-1a at 64 bits**, case-insensitive. It is the same string-hashing algorithm the client uses for its case-insensitive string maps elsewhere (including the attribute map described in *The Hashed Containers*) with the same basis constant and the same per-byte fold that maps uppercase `A`–`Z` to lowercase before mixing. That shared algorithm is why `graphicsShadowQuality`, `GraphicsShadowQuality`, and `GRAPHICSSHADOWQUALITY` all name the same console variable: case is folded away before the first byte is mixed.

One implementation detail shapes how the hashing is done (Certain). The client folds the *first* byte of the name into the FNV basis at the call site and hashes only the tail of the string through the shared string-hash routine:

```
seed = (fold_lower(name[0]) ^ FNV_BASIS) * FNV_PRIME
hash = fnv1a_ci(name[1..], seed)        // same routine used by the attribute map
```

The two steps compose to exactly FNV-1a over the whole name; the split is a micro-optimization, and its visible consequence is that a call site carries a pre-folded seed constant and the tail string rather than the whole name. The registrar computes the hash three times identically, and independent consumers carry the same pre-folded seed for a given name (Certain).

### The lookup: a triangular probe

Lookup is a single function — call it the hash lookup — that takes the 64-bit hash and returns a console-variable pointer or null. It takes the table's lock, masks the hash down to a starting slot, and walks the probe sequence until it either finds the matching key or hits an empty slot:

```
lookup(hash):
    lock(table)
    i   = 0
    idx = hash & (capacity - 1)
    loop:
        slot = slots[idx]
        if slot.key == 0:              // empty: the key is not here
            return null
        if slot.key == hash:           // match
            return slot.cvar
        // slot.key == 1 is a tombstone; skip it and keep probing
        i   += 1
        idx  = (idx + i) & (capacity - 1)   // triangular step: +1, +2, +3, ...
```

Two sentinel key values carry the table's bookkeeping: `0` means the slot was never used, and finding one ends the probe — if the entry existed, the probe would have reached it before an empty slot. `1` means a tombstone, a slot whose entry was deleted; the probe skips it rather than stopping, so a deletion does not break the chain of a later-inserted key. Tombstones are only consulted when the table's tombstone count is non-zero, a small fast path for the common no-deletions case.

The probe sequence is **triangular**: on the *i*-th miss the index advances by *i*, so the visited slots are offset from the start by 1, 3, 6, 10, and so on, the triangular numbers, all taken modulo the capacity. This is standard open addressing of the kind that guarantees the probe visits every slot of a power-of-two table, and it is the same probing scheme the client's other open-addressed tables use. The whole operation runs under the registry's single lock, which is the only lock in the console-variable module.

### The read: there is no "get," only lookup-then-read

Here the console-variable system does something unexpected, because it is the one place where a plausible-sounding mental model is wrong. There is **no standalone "get typed value" function.** Reading a console variable is not a call into the registry that hands back a value; it is the lookup above, followed by a direct field read on the returned object, inlined at every call site. A consumer that wants a boolean console variable emits, in effect:

```
read_bool(name):
    cv = lookup(hash(name))
    return (cv != null) ? cv.cached_scalar != 0   // the parsed numeric field
                        : default
```

The console-variable object stores its value in two forms, and this split is the heart of reading it correctly. The **current value as a string** lives in one field: an interned reference-counted string, the canonical value the set path writes and diffs against. The **parsed scalar** (the integer or boolean form of that value) is cached in a separate field. A string-valued read takes the string field; a boolean or integer read takes the cached-scalar field. Both are populated by the set path, so the scalar field is always consistent with the string. This is why every boolean console variable in the client reads as "look up, then test the cached scalar against zero" — the same pattern at every read site (Certain).

A short but load-bearing clarification lives here. What might look like a standalone typed getter for console variables is nothing of the sort: it is a packed-record column accessor for the standing data tables (the subject of *The Standing Data Contract*), which fits its many thousands of call sites far better than it fits a registry of roughly 448 variables (Certain). The real "get" is the lookup plus the field read, nothing more. String- and list-valued console variables that need a wrapped handle go through a neighbouring family of accessors; the precise identity of the typed string-get accessor is `(Unverified)` and is left out of this account.

### The write: validate, store, notify, hook

Setting a console variable is the one path with real machinery, because a change can be rejected, can wake callbacks, and can ripple out to a global observer. The internal set path takes a console variable and a new string value and runs, in order:

```
set(cvar, new_str):
    new = intern(new_str)                         // owned reference-counted copy
    if cvar.callbacks.size != 0 and not callbacks_globally_suppressed:
        if not (cvar.flags bit 9 set):            // bit 9 = skip validation
            if not validate_change(cvar, cvar.current_value, new):
                return REJECTED                    // a validator vetoed the change
    cvar.set_counter += 1                          // bump the write seqlock
    invoke_change_callbacks(cvar, new, src_tag)   // per-variable callbacks
    if global_change_hook != null and new != cvar.current_value:
        global_change_hook(cvar, cvar.current_value, new)
```

Three things in this path are worth naming (Certain). First, **validation is gated by a flag bit** (bit 9 of the console variable's flag word) and by a global suppression switch used during bulk operations such as loading a config file. When validation runs, it is handed the *old* value (the current string) and the *new* one, and a false return aborts the whole set: the value does not change. This is how a console variable can refuse an out-of-range or disallowed value at the source.

Second, there is a **set-counter** that increments on every successful set. It acts as a write seqlock, a monotonic stamp that readers and the callback walk can use to notice that a value moved underneath them. The callback walk carries its own seqlock as well, so a callback that itself mutates the variable's callback list does not corrupt the iterator mid-walk.

Third, there is a single **global change hook**: one process-wide callback that fires on *any* console-variable change, receiving the variable, its old value, and its new value, but only when the value actually differs (compared as interned strings). This is the natural origin of the client's console-variable-changed event, the thing that lets the rest of the client, and Lua, react to configuration changing at runtime.

The public entry to setting is the `/console set NAME VALUE` command handler. It hashes the name, looks it up, and, if the variable exists, checks the flag word to decide whether this caller is even allowed to change it before calling the internal set path. If the name is *not* found, it does not error; it registers a brand-new user variable on the spot. That is why typing `/console set somethingNew 1` creates `somethingNew` rather than complaining: the set command doubles as a registrar for user-defined variables.

### Registration: the 448-dial schema

A console variable comes into being through the public registrar, which delegates to the real registration body. That body hashes the name, probes the table, and either updates an existing entry in place (if the name was already registered) or allocates a fresh console-variable object, interns its default value and description, inserts it into the table — resizing the table when the load factor demands it — and runs the initial value through the same set path described above. It applies a flag mask, marks the variable user-set when appropriate, and, unless a flag bit suppresses it, registers a matching console command so the variable is also reachable as a command name.

The registration call sites are what make the console-variable system legible from the outside. Each one passes the name, a flag immediate, a default, and a description as constants, so the whole schema can be read straight out of the registration sites: 443 of the roughly 448 resolved, the few failures being names built dynamically at runtime. The flag word on each registration encodes how the variable behaves: whether it persists per-account or per-character, whether it is a graphics-preset tier, whether it is secure/protected and settable only at boot, whether it fires change events. (The exact semantics of several flag bits are an implementation detail beyond this discussion; this chapter uses only the ones the set path actually acts on — the validation-skip gate at bit 9, and the presence-of-callbacks gate — and treats the broader bit table as the schema's territory.)

## Worked example: reading a boolean toggle

Follow one real read all the way through: a subsystem checking whether a boolean toggle is on.

1. **The name becomes a hash.** The consumer has the variable's name as a compile-time constant. It folds the first byte into the FNV basis to form the seed, hashes the tail through the shared case-insensitive string hash, and ends with the 64-bit FNV-1a value. No string survives past this step.

2. **The hash finds the slot.** The lookup masks the hash to a starting index and walks the triangular probe under the table lock. The matching slot's key equals the hash; the lookup returns the console-variable pointer. (Had the name never been registered, the probe would have hit an empty slot and returned null, and the consumer would fall back to its compile-time default.)

3. **The value is read, not fetched.** The consumer reads the cached-scalar field directly off the returned object and tests it against zero. That is the whole "get": a lookup and a field read, inlined, with no typed-getter call in between. The boolean is in hand.

Now the mirror, a write: `/console set` for the same variable hashes the name, looks it up, checks the flag word to confirm the change is permitted, and calls the internal set path. If a validator is registered and bit 9 is clear, it vets old-against-new; on acceptance the set-counter bumps, the per-variable callbacks fire, and, if the value truly changed, the global change hook runs, which is where a console-variable-changed event ripples out to anything listening, Lua included. The scalar field the read in step 3 consulted was written on exactly this path.

## How it connects

**Lua reaches the registry by name.** The console-variable API namespace (the get-value, get-bitfield, and their set-side siblings) is a thin bridge onto the same lookup-and-field-read and the same set path described here; a Lua get-value call hashes the name with the identical FNV-1a and walks the identical table. This is one of the surfaces *The Scripting Runtime* and *Method Tables and the Public Surface* expose to addon code.

**The hash is shared with the container toolkit.** The case-insensitive FNV-1a the registry keys on is the same string hash *The Hashed Containers* documents for the attribute map and the client's other case-insensitive string maps: same basis, same prime, same lowercase fold. Recognising the arithmetic in one place lets you name it everywhere; the console-variable table is one more instance of the client's single string-hash family.

**The global change hook feeds the event bus.** The one process-wide callback that fires on any change is the plausible origin of the console-variable-changed event on the client's event system (*The Event System*), which is how configuration changes propagate to code and UI that care.

**Persistence sits above it.** The config loader restores saved values into the registry at startup via the same set path (with callbacks suppressed during the bulk load), and a parallel per-account/per-character mirror layer can shadow a global value; that mirror overlay is noted here as context rather than mechanism, its internals out of scope.

## What's open

Three things this chapter does not settle.

**The full console-variable struct layout is not fully settled (Unverified).** The exact field map of the object is not pinned down in every detail, and this chapter deliberately leans only on the fields the set path demonstrably reads and writes: the current value as an interned string, the cached scalar used by every boolean read, the set-counter bumped on each write, the callback vector, and the validation-skip flag bit. The remaining offsets (which field holds the coded default versus the startup default, where the name and the struct's own copy of the hash sit) are an implementation detail beyond this discussion. The lookup, the globals, the FNV basis, the registrar chain, the set path, and the flag-bit gates are all settled (Certain); the uncertainty is confined to a few struct offsets.

**The typed string-get accessor is not confirmed (Unverified).** The boolean/integer read is established (lookup plus the cached-scalar field). The accessor that hands back a *string*-valued console variable through a wrapped handle resolves to a thunk, and its exact identity is `(Unverified)`; it is otherwise left alone.

**The mirror-overlay layer is out of scope.** The per-account/per-character override system that can shadow a global console-variable value is a parallel registry, left to the reader. It is real and it matters for persistence, but nothing about its mechanism is claimed here.

## Design takeaway

Here is the shape worth carrying away: **a registry whose "getter" is not a function.** The client could have exposed a typed accessor per variable; instead it exposes one lookup primitive and lets every consumer inline the field read itself, keeping a single value in two synchronized forms (a canonical string and a parsed scalar) so that reads are a hash and a load with no conversion on the hot path. The write path carries all the policy (validation gate, change callbacks, a global hook, a seqlock) while the read path carries none of it. That asymmetry — cheap, dumb reads; rich, guarded writes — is a recurring shape in the client, and the console-variable system is its clearest instance: configuration you can read anywhere for almost nothing, and change only through one well-policed door.



# Diagnostics and Developer Experience


*How the client helps the people who build it: a diagnostic surface assembled almost entirely out of subsystems the book has already explained — named log channels, console-variable debug toggles, the taint-violation loop, and a watchdog that watches the threads.*

## Why it exists

A client this large is debugged far more often than it is written. Someone is always trying to answer a question about a running copy of it: why did that frame hitch, why did an addon get blocked, which server did the connection fall back to, why did the machine that crashed crash. The people asking are not only the studio's own engineers; they are support staff reading a log a player uploaded, QA reproducing a bug, and, at the edge, addon authors trying to understand why their protected call was refused. A game that ships as a binary with no debugger attached still has to be *inspectable*, and the inspection has to be cheap enough to leave on in a retail build.

The striking thing about how the client answers this is that it builds almost no bespoke diagnostic machinery, no separate debug runtime. Instead the diagnostic surface is a *composition* of subsystems that already exist for other reasons: logging is the log-channel subsystem, debug toggles are console variables, the richest diagnostic in the client (the taint-violation report) is a byproduct of the security gate rather than a tool built on the side, and freeze detection rides on the thread pool's own watchdog. This chapter is therefore a synthesis: it shows how four already-explained subsystems add up to a developer experience rather than introducing a new one. That framing also sets the honesty bar, because a diagnostic surface is exactly the kind of thing that invites confident storytelling about features that may not be there. Where a mechanism is established, this chapter walks it; where only its *existence* is established — a string, a thread name — the chapter says so and stops. Several things people expect a large commercial client to have are not in evidence here, and those are named at the end as `(Unverified)`, not narrated as if they work.

## The diagnostic surface, by subsystem

### Structured logging: the diary everything writes to

The foundation is the log-channel subsystem (*The Log Channel Subsystem*). Every part of the engine that wants to leave a record opens a named channel (a file in the client's logs directory with its own in-memory buffer) and appends lines to it through the subsystem's four log primitives. The design choice that matters for diagnostics is that a write is almost always just a copy into a buffer: logging is cheap enough that chatty subsystems can log freely in a retail build without making frames late. A diagnostic facility that is expensive gets switched off, and then the diary is blank exactly when you need it; this one is cheap by construction, so it stays on.

What makes it a *developer* surface rather than one undifferentiated log is that the channels are split by subsystem. More than thirty channel names are defined in the client: the networking and connection layers, the thread pool, sound, graphics, model loading, the login and in-game UI, the addon loader, patch and hotfix delivery, and the taint tracker among them. A support engineer opens the one file that matters instead of grepping a firehose. (A channel *name* being defined means the engine *can* open that file, not that every named channel is live in a given session (Certain). The safe statement is "more than thirty channels are named and defined; a subset is opened per session" — a precise live roster is `(Unverified)`.)

Two of these channels are themselves diagnostics for subsystems this book covers. The taint tracker writes its reports to a taint channel through exactly these primitives, the same write-channel primitive a taint investigation and a logging investigation both converge on. And the thread pool logs its own structure as it comes up: during initialization, for each of its three priority tiers, it writes a `"Creating %u %s priority threads"` line naming the count and the tier (Low / Mid / High). That one log line is a developer reading the engine's own account of how it configured itself on this machine, the first entry in a diagnostic trail that explains the shape of the process before any work has run.

### Console variables as debug toggles

The second pillar is the console-variable registry (*Console Variables and Runtime Configuration*). Most of what makes console variables a diagnostic tool is simply that they are *named, runtime-settable knobs reachable by anyone*: from C++ reading its own setting, from the `/console set NAME VALUE` command, and from Lua's console-variable API namespace. A developer does not rebuild to flip behavior; they set a variable by name while the client runs.

A visible slice of the registered schema exists specifically to serve debugging and diagnosis. The enumerated schema includes toggles whose defaults are off and whose descriptions are explicitly about debugging:

- a cast-allocation debug toggle (default `0`), paired with a cast-limit debug variable (default `100`) that caps initiated casts in progress.
- an animation debug *visualization* (default `0`): `1` for the player, `2` for the target, `3` for all, turning an internal animation value into something you can see on screen.
- an asset-tracking instrumentation toggle registered with no special flags, off by default.
- a low-latency-mode tunable — not a debug toggle but a diagnosable value with an enumerated meaning (a disabled state, a built-in mode, and several vendor latency-reduction modes), the kind of value a performance investigation reads and sets.

The console surface around these knobs is what makes them usable interactively. The registry backs three console commands proven in the research: a reset command, which restores every variable (or one named variable) to the value the config file loaded at startup; a default command, which restores to the *coded* compile-time default instead; and a list command, which lists the registered variables with an optional substring filter — a developer asking the running client to enumerate its own configuration. The ability to flip a debug visualization on, watch, and then reset back to the shipped state is the loop these commands exist to serve.

A design note ties this to logging. Setting a variable can fire a single process-wide *global change hook* that receives the variable, its old value, and its new value whenever the value actually differs (Certain). That hook is the plausible origin of the client's console-variable-changed event (Likely) — the registry does emit a change event — which is how a configuration change ripples out to the rest of the client and to Lua. For a diagnostic surface this matters: a toggle flipped in the console does not just sit in a field, it *announces* itself, so the code that reacts to the setting and anything watching the event bus both learn about the change through the same door.

### The taint-violation loop: the richest diagnostic in the client

The single most developer-facing diagnostic the client produces is not a tool built for the purpose; it is the error path of the taint security gate (*Enforcement and Error Flow*, *Protected Properties*). When a tainted value reaches a protected context under strict enforcement, the gate's binary-op checker does not silently fail; it calls the non-returning secret-value error raiser, backed by four distinct format strings. Those format strings *are* the diagnostic: they turn an internal security refusal into a human-readable report naming what was refused.

The mechanism up to that raise is established and worth stating as pseudocode, because it is the part a developer actually relies on (Certain). For a value carrying the one-byte taint tag, in an active taint context:

```
if value.taint_tag != 0 and taint_context_active:
    if mode == STRICT                              # the call's enforcement mode
       or (mode == CONDITIONAL
           and executing_addon_lua_state != null):  # an addon callback is running
        raise_secret_value_error(...)               # non-returning: the diagnostic
    else:
        mark_taint_touched(call_info)               # propagate, no report
```

The reason this is a *good* diagnostic, and not just an abort, is the conditional branch. The gate distinguishes an addon callback currently executing (an addon Lua state is active — raised) from engine-internal code (no addon Lua state active — allowed to propagate). So under conditional mode the violation report fires precisely when it is actionable: an addon was driving when a tainted value reached a protected context, and the error says so, rather than crashing anonymously or blaming the engine. This is the feedback an addon author sees when a secure call is refused, and it is the trail a support engineer follows when a player reports "an addon stopped working after the patch."

Here the chapter must mark its boundary. The *raise* — the gate, the mode selection, the error strings — is established (Certain). What happens *after* the raise is not. The violation-callback tail (the path from the violation-callback dispatch through a callback implementation into the forbidden-action event a player sees) is `(Unverified)`. So the chapter claims the diagnostic report is *produced* at the gate; it does **not** claim to have established how that report becomes the on-screen "an interface action failed because of an add-on" dialog, nor that a developer can subscribe to a scriptable guard-event stream. The subscription story inherits the same unverified tail and is left as `(Unverified)`.

### Freeze detection: the watchdog that watches the threads

The last established piece of the surface is freeze detection. The thread pool (*The Threading Model*) runs a dedicated, non-pool watchdog thread, one of a small set of named threads that live outside the three worker tiers. Alongside it is a format string, `"Freeze Detected: thread %llu has been frozen for %u seconds"`, built to name a specific thread and a stall duration. Between the named thread and that string the intent is unambiguous: the client watches its own threads and reports when one has stopped making progress for too long (Certain).

That is as far as this chapter goes on the watchdog, deliberately. The *existence* of freeze detection is established (Certain): a real thread with a real purpose-built message. The *mechanism* is not: how the watchdog samples liveness, what counts as "frozen," what the timeout is, and what it does once it fires are `(Unverified)`. The honest statement is "the client detects frozen threads and logs them by thread id and stall duration" — the diagnostic exists and names its subject; its internals are open.

## Worked example: flipping a debug toggle and reading the result

Walk the one loop that ties the proven pieces together: a developer turning on a debug visualization and reading what it produces.

1. **Set the toggle.** The developer uses `/console set` on the animation debug visualization variable, setting it to `3` to visualize the animation for all units. The console handler hashes the name with the registry's case-insensitive FNV-1a, looks it up, checks the flag word to confirm the change is permitted, and calls the internal set path. The value moves from `0` to `3`.

2. **The change announces itself.** Because the new value differs from the old, the set path fires the global change hook with `(variable, "0", "3")`, the plausible origin of the console-variable-changed event, so the rendering code that reads the toggle and anything on the event bus both learn the toggle moved through the same mechanism any console-variable change uses. The visualization appears.

3. **Read the diary if something is logged.** Any subsystem that records diagnostics does so through a named log channel: a line is formatted into that channel's buffer and flushed to its file in the logs directory when the buffer fills or the channel closes. The developer opens that one subsystem's file rather than a merged log.

4. **Restore the shipped state.** The reset command returns the variable to the value the config file loaded at startup (or the default command to the compile-time default), firing the change hook again as it moves back to `0`, and the visualization turns off.

Every hop in that loop is an established mechanism from an earlier chapter: the FNV-1a lookup and the set path from the console-variable system, the global change hook feeding the event bus, the named buffered channel from the log subsystem, the console reset command. The diagnostic "feature" is just those parts arranged into a loop a developer can drive.

## How it connects

This chapter is downstream of nearly everything. It leans on the **log-channel subsystem** for its output, the **console-variable registry** for its toggles and its console commands, the **event system** for the console-variable-changed propagation a changed toggle rides, the **taint enforcement** gate for its richest report, and the **thread pool** for both the "Creating N threads" startup trace and the watchdog. It introduces no new primitive of its own; it is the view of those subsystems *from the perspective of someone debugging the client*.

The direction of dependence is worth stating. The diagnostic surface is a consumer, not a provider: it reads console variables that other subsystems registered, writes to channels other subsystems own, and reports on a gate the security model runs for its own reasons. That is why it needed no bespoke machinery: the hooks it uses were all put there for the subsystems' own purposes, and diagnostics is the second thing they happen to be good for.

## What's open

This is a synthesis chapter, so its boundary is mostly inherited from its sources — and several expected features are simply not in evidence. Named plainly:

**Live in-process debug tooling is `(Unverified)`.** A client of this size might plausibly ship a frame inspector, a memory profiler, a network inspector, or a render debugger behind developer-only console variables. None of them is in evidence here. They are not described in this chapter as working features, because nothing establishes them. They are named here only as the obvious gap: present in outline in how one imagines a large commercial client, but not shown in this one.

**Telemetry opt-out is `(Unverified)`.** The client contains "telemetry" and "opt out" strings, and a parallel telemetry pipeline is catalogued elsewhere. But the specific shape people assume — an *anonymous, opt-out* telemetry stream — is `(Unverified)`. The chapter does not claim the client ships anonymous opt-out telemetry; the strings exist, the semantics are not established.

**The crash dump and the watchdog exist but their mechanism is `(Unverified)`.** There is a real crash-dump configuration/exception formatter string (it names the retail config, the exception platform, and the current frame and tick) so the client demonstrably *writes* a crash report that captures run state (Certain). And the watchdog thread with its "Freeze Detected" message demonstrably *exists* (Certain). What neither is established to do is *how*: the dump-write path, any upload-on-restart offer, how the watchdog samples thread liveness, and what it does when a freeze fires are all `(Unverified)`. The honest statement for both is "it exists and names its subject; the mechanism is open."

**The taint violation-callback tail is `(Unverified)`.** As the mechanism section said, the report is established as produced at the gate (Certain), but the path from the raise through a violation callback into the interface-side forbidden-action dialog is `(Unverified)`, and so is any scriptable subscription to a guard-event stream. The chapter does not upgrade either to fact.

## Design takeaway

**Diagnostics as a byproduct, not a product.** The client's developer experience is almost entirely composed of subsystems that exist for other reasons: logging is the log subsystem, debug switches are console variables, the best error report in the client is the exhaust of the security gate, and freeze detection is a line of the thread pool's own watchdog. Nothing here is a tool bolted on the side; each diagnostic is a second use of a hook already present. That is both the strength and the limit of the design: it is cheap, always-on, and coherent precisely because it reuses the machinery the engine already trusts, and it is correspondingly thin wherever a dedicated tool would have been needed instead. The same lesson reads in reverse: the richest place to learn how a client thinks about itself is not a debug menu, it is the error strings, the log channel names, and the debug console variables the engineers left switched off but present in the shipped client.



# The Protection Layer


*A tour of everything the client does to keep from being read, tampered with, or impersonated — named defense by defense, at the level of confidence each one is established, and no further.*

## Why this chapter is a survey

Every other chapter in this book takes one subsystem and walks it to the bottom. This one does the opposite on purpose. The client's protection layer is not a single subsystem. It is a loose federation of defenses, built by different teams across different eras, living in two separate binaries, some of them not even present in the files on disk. A few of these defenses are understood end to end; for several, the architecture is clear but the exact binary encoding of some internal values is an implementation detail beyond this discussion. Walking any one of them to the bottom is its own subject. What a reader needs first is the map: what the defenses are, what each is for, and how they fit together. That is this chapter. Where a defense has a full mechanism, this book gives it elsewhere; here we name it, say what it does and why it is there, and move on.

The honest framing matters more here than anywhere else in the book, because a protection layer is the part of a program most likely to be guessed about confidently and wrongly. Much of the public writing on anti-tamper is pattern-matched across titles: a constant that was true in one game asserted about another, a mechanism named from a single matching feature. The account here repeatedly had to resist exactly that temptation and walk a confident guess back. So the running discipline of this book — state each claim at the confidence it actually holds, name the boundary where certainty stops — is not a disclaimer tacked on at the end. It is the chapter's spine.

## The shape of the problem

A game client that talks to a paid, competitive, shared world has three distinct things to protect, and they pull in different directions.

**It must not be read easily.** The more legible the client is, the faster someone builds a bot, a cheat, or a private server from it. So parts of the client are deliberately hard to read.

**It must not be tampered with undetected.** Making the code hard to read does not stop someone from patching it: overwriting a check, hooking a function, inserting a breakpoint. The client therefore needs a way to notice that its own code or data has been altered, and to report it.

**It must prove who it is talking to, and keep that conversation private.** A client that can be impersonated, or whose traffic can be read off the wire, is a client whose server cannot trust anything it says. So the transport is authenticated and encrypted.

These are three separate problems, and the client answers them with three separate bodies of machinery: a **loader shell** and an **anti-tamper engine** for the first two, a server-delivered **scan framework** (the server-side anti-cheat module) layered on top, and **transport cryptography** for the third. The rest of the chapter takes them in that order.

## The loader shell

The client executable on disk is not self-sufficient. It imports essentially nothing directly (its import table names a single companion module) and it leans on that module, the loader, for two jobs: resolving the real operating-system calls it needs at runtime, and standing guard over the process while it runs. The loader is a separate binary with its own version stamp, and this book is careful never to conflate the two; the client executable is the subject, the loader is machinery it rides on.

The first job is import hiding. A normal Windows program advertises its dependencies in a readable import table (here are the system calls I make) which is a gift to anyone analyzing it: the import table is a table of contents for the program's behavior. The client gives that gift to no one. Its imports resolve through the loader, and the resolution is deliberately opaque: each call site reaches its real target through a per-call obfuscation stub that folds in live process state, so that the final address cannot be computed without actually running the process (Certain). The real import table can be reconstructed only by emulating those stubs against a faked process context; it is not something a static tool can read off the file. That is the point. "Match the imports to find what the program does" is a standard first move against an unknown binary, and the loader defeats it completely.

One point here is worth stating carefully, because it is easy to get wrong. The loader is often described as *decrypting the client's code at runtime*, a shell that unpacks an encrypted executable into memory. That strong claim does not hold (Certain): the loader's own body is plaintext on disk, byte-identical between the file and RAM, with its apparent impenetrability coming from control-flow obfuscation rather than encryption. A related and even sharper point concerns the loader's `.eid` data section: routines that *look* exactly like decryption of an internal name pool are obfuscation theater over data that is already plaintext, the "decrypt" step feeding a copy of plaintext through motions that change nothing (Certain). This is one of the cleanest lessons in why a defended binary must be treated skeptically: the code's shape lies about its purpose. (The client executable's *own* code pages are a separate matter from the loader body; how much of the client is delivered encrypted versus obfuscated belongs to the loader's own treatment, which this chapter does not re-walk.)

## The anti-tamper engine

Hiding the code is the first layer; noticing when someone edits it anyway is the second. The client's anti-tamper machinery comes in two tiers that are easy to confuse; this chapter keeps them distinct.

The first tier lives *inside the client executable itself*: a lightweight, inlined integrity check compiled into the epilogue of a focused set of defense-sensitive functions. This surface is not blanket coverage. On the order of a few hundred functions carry it, clustered around exactly the places where player intent or object identity is decided: the scripting-language entry points, spell casting, movement, PvP queueing, the object-manager lookups. Each instrumented function, on its way out, scrambles its own return address with a cheap arithmetic cookie and checks it against a precomputed table of legitimate call sites. In outline:

```
on function exit (instrumented functions only):
    h = scramble(return_address - secret_cookie)
    if h is in the precomputed valid-return-address table:
        record a normal observation
    else:
        divert to the integrity-failure path   # caller was hooked or spoofed
```

Three design decisions in that small mechanism are worth naming. The scrambling is deliberately *not* cryptographic (a trivial reversible transform) because its job is to defeat casual scanning, not a determined attacker. The whole check is *inlined* into every protected function rather than factored into one shared helper, because a shared helper would be a single easy hook point; inlining means an attacker has to patch the check out of every function individually. And the secret cookie can be rotated per build, so analysis of one build's table does not hand an attacker the plaintext return addresses of the next. The check is also compartmentalized by *type* (return-address verification, byte-level call-site provenance, mid-function checkpoints) with each variety independently rotatable, so defeating one variety still trips the others (Certain). This tier is cheap, pervasive within its chosen surface, and designed around the assumption that any single bypass will be found; its real value is forcing an attacker to defeat many orthogonal checks at once.

The second tier lives in the loader and is the heavier machinery. The studio ships a cross-title anti-tamper engine, and its namespace places it precisely: it is a sub-namespace of the company's internal telemetry-and-risk system, surfacing in the loader as a single risk-report message type (Certain). That framing matters. The loader is not, at bottom, a bouncer that blocks you; it is a *telemetry and risk-reporting* module that happens to include tamper scans as one of its inputs. When it decides something is wrong, what it does is build a report and send it: the enforcement happens later, server-side, out of the client's hands.

The loader's single most distinctive mechanism is how it watches the process. Rather than register an exception handler through the documented Windows interface (the move a debugger makes, and the move a defender is expected to make) the loader patches a function-pointer slot inside the operating system's own exception-dispatch path, the slot the system reads *before* it walks any registered handler list (Certain). In pseudocode, the OS dispatcher does roughly this on every user-mode exception:

```
on any user-mode exception (before any handler runs):
    if the pre-dispatch slot is set:
        call the slot's function with (context, exception_record)
    ... only then walk the normal handler chain ...
```

By owning that slot, the loader sees *every* exception first (access violations, breakpoints, single-steps) ahead of any debugger that attached afterward. On top of that it keeps a private, read-only shadow copy of its own image to compare against, replicates a per-session canary across many locations so a single patch cannot be cleanly undone, and fingerprints the sizes of the system modules it depends on. There is also a deliberate self-inflicted null-dereference used as a tripwire: the loader arranges a fault at a distinctive offset so its own dispatch hook can recognize "this is my trap, not a user bug" and run a check (Certain). These are the mechanisms; the loader's own treatment walks them in full, and this survey only names them.

Two honesty boundaries belong here. First, *whatever decides when to run these checks* — the scheduler — is not settled. There are signs of counters advancing at steady rates that would suggest a periodic loop, but that reading is downstream of the one mechanism that is certain, which is fundamentally *event-driven*: the anti-tamper body runs when an exception reaches the loader's dispatch hook (Certain). This chapter therefore describes the engine as event-driven and treats any specific fixed cadence as **(Unverified)** rather than stating a rate as fact. Second, the loader is engineered to resist being read while sitting still: its control-flow flattening, its hashed import resolution, and its runtime-only mechanisms mean several of its behaviours are only observable with the process actually running. That is a feature the defenders built, not a gap in the account, and this chapter names it as such.

## The server-delivered scanner — present as a design, absent from this binary

There is a third tier of protection: a server-delivered scanning framework, the server-side anti-cheat module. It is important to this chapter precisely for one architectural fact about it — **it is not in this binary** (Certain).

The model is a thin client-side runtime that downloads scan modules from the server on demand and executes them. The modules are not shipped in the executable; they arrive over the wire, run, report, and are discarded, which is exactly what makes the framework easy for the server to change at will and impossible to find resident in the client. The tell-tale signatures of a resident scanner (the module name strings and the distinctive custom-format magic number that other systems use) are not present: the client executable carries only a single related string and none of the resident scanner infrastructure. The custom-format marker that would indicate shipped scan modules is **absent** from the file (Certain), matching the model in which the modules are delivered by the server per session rather than carried in the client.

Two things follow for this book. One, there is a defense that genuinely matters for this client that can be described only as a *model*, because the client-side half of it does not exist until the server hands it over: a concrete illustration of why a retired client has limits as a specimen. Two, it clarifies the relationship between the three tiers. The inlined checks and the loader engine are the client's *own*, always-resident defenses; the server-delivered scanner is a *server-owned* framework the client merely hosts. The distinction between the loader engine and the server-delivered scanner is one of **ownership and direction** (who writes the checks and who pushes them) not of static-versus-live. Both can scan a running process; the difference is whose code it is and where it comes from.

## The transport layer

The last defense answers the third problem, proving who the client is talking to and keeping the conversation private, and here the architecture overturns a long-standing assumption worth stating plainly.

In the mental model carried over from an open-source server re-implementation, the world protocol was protected by a simple per-packet stream cipher keyed at login. That cipher is not present in this build: there is no per-packet stream cipher on the game stream at the socket (Certain). Instead, the transport is built on a current, standard TLS stack — OpenSSL, with both a standard TLS 1.3 path over the reliable connection and a parallel QUIC path over the datagram connection, with per-connection traffic keys derived through the standard modern key-derivation function (Certain). The identity-and-session material that earlier models mistook for a packet-cipher key is actually authentication proof and key-agreement input, not a cipher key in its own right.

This leaves one honest gap. The game stream is read as plaintext *at the socket* (the bytes handed up from the receive call are not stream-ciphered) but whether the component that reassembles and dispatches those bytes applies any further per-packet transformation inside its own body is **(Unverified)** — that body is control-flow-flattened, the same wall that bounds several of this book's deepest packet-path details. So the claim this chapter makes is bounded exactly: the transport-level cryptography is modern TLS/QUIC, not the legacy stream cipher (Certain); whether a residual per-packet cipher survives deeper in the stack is **(Unverified)**, and no identification of such a cipher, least of all the legacy one by name, is asserted.

## How the protection layer connects to everything else

The protection layer is not off to one side; it threads through most of the subsystems this book covers.

It meets the **scripting guard** directly. The client runs untrusted addon code against its real interface, and the taint system is the containment answer, but the protection layer backs it up. The same defense-sensitive functions that carry the inlined integrity check are, substantially, the functions the taint model guards: spell casting, secure actions, object lookups. And when the client detects an addon reaching for something it should not, that detection does not just block the action in the moment; it also feeds a risk report, identifying the offending script by a content hash of its code rather than by name, so renaming a known-bad addon does not evade it (Certain). The guard and the reporting pipeline are two surfaces on the same concern.

It also shapes the **networking** chapters. The import-hiding model the loader uses recurs inside the client executable as an anti-tamper call-dispatch table for the system calls on the network path, and the transport-crypto facts here are the same ones those chapters depend on. And it sets a boundary that several chapters share: a family of the client's most sensitive routines — the deepest packet-path bodies, certain frame accessors — sit behind the same control-flow-flattening wall, which is the single largest reason this book marks some paths "architecture established, deepest encoding detail out of scope."

Most of all, the protection layer is *why this book's method is what it is.* The discipline of stating every claim at the confidence it holds, and naming the boundary where certainty stops, was not adopted in the abstract. It was forced by exactly this material, which is engineered to mislead and does so readily until each apparent reading is checked against behaviour.

## What's open, and where the wall is

A survey owes an honest ledger of what it is *not* claiming.

The loader's anti-tamper **scheduler** — whatever decides when checks run — is not settled (Unverified); the engine is described here as event-driven, and any fixed periodic cadence is left as **(Unverified)**. The full set of the loader's registered check handlers is known only as a lower bound, not enumerated. The loader's obfuscation and runtime-only mechanisms are built so that several of its behaviours only reveal themselves with the process running — a defense the studio engineered on purpose, not a gap in the account. **The server-delivered scanner** can be described only as a model, because its client-side modules are not present in the retired files. The deepest layer of the **transport** — whether any per-packet transformation survives inside the dispatch body — is control-flow-flattened and is **(Unverified)**; the cipher there, if one exists, is **unidentified**, and nothing in this book names it. And the correction history is itself a boundary worth respecting: several confident-looking readings of this layer (that the loader decrypts itself, that it dispatches through the documented exception interface, that a particular data routine decrypts a name pool) each looked right before closer examination overturned them. They are recorded precisely so the next reader does not re-derive them.

The honest summary is that the protection layer is the part of this client understood *least completely* and demanding the *most care*, which is fitting, since it is the part built specifically to resist understanding. This chapter has given the map; the territory, where it has been charted at all, is charted in the treatments the map points to.

## Design takeaway

If there is one transferable lesson in the protection layer, it is that the client's defenses are built around the assumption that any single one of them will be defeated. The inlined checks are cheap and individually bypassable, but there are many kinds of them and they are independently rotatable. The import hiding is crackable, but only with a running process. The loader's integrity fabric is redundant by design — a shadow copy, a hundred canary replicas, module fingerprints — so that patching one check cannot cleanly erase the others. And the whole thing resolves not to a client-side verdict but to a *report*, pushing the actual judgment server-side where the attacker cannot reach it. The architecture does not try to be unbreakable. It tries to make breaking it expensive, loud, and, through the telemetry pipeline, observed. That is a more honest security posture than "unbreakable," and a more durable one.



# Rendering: Client to GPU


*Everything the interface wants to show has to become buffers and draw commands a GPU can execute; this chapter is about the machinery that turns a tree of frames into those buffers and hands them to the graphics backend, and about where that hand-off ends and the black box begins.*

## Why it exists

The previous chapter left the interface as a tree of **base UI frame** nodes: a parent pointer, a child list, a strata band, a frame level, a pair of show bits, a name. That structure answers "what is on screen and how does it stack," but it is inert. A tree of frames does not draw itself. Something has to walk that tree every frame, decide which frames contribute visible pixels, collect their geometry (the quads behind a texture, the glyph rectangles behind a line of text) and turn all of it into the one thing a graphics card actually consumes: vertex and index buffers, plus commands that say "draw these, with this shader, bound to these textures."

That translation is the renderer's job, and it sits under real pressure. It runs every single frame, sixty or more times a second, for an interface that can hold thousands of frames. It cannot afford to rebuild everything from scratch if nothing changed, nor to allocate fresh memory for every quad. And it has to stay portable: the same engine ships against more than one graphics API, so the code that *decides what to draw* must not be welded to the code that *talks to the driver*. The client answers all three pressures with the same move it uses elsewhere: a layered abstraction with a hard seam in the middle, a pool behind the per-frame churn, and a cache keyed by frame so unchanged work can be reused.

This chapter traces that path from the frame tree down to the exact instruction where the client stops being portable engine code and dispatches into a specific graphics backend. That instruction, a virtual call on the graphics-device object, is the boundary. Everything above it is in scope and proven; everything below it is a named black box.

## The mechanism

### The graphics layers, and the seam that makes them portable

The graphics subsystem is built as three stacked compilation units (Certain). From top to bottom: **the graphics API layer** is the façade the rest of the engine calls; **the graphics device** is the device abstraction, the interface that says *what* a graphics device can do without saying *how*; and beneath the graphics device sit two sibling backend implementations, **the default graphics backend** and **the Direct3D 12 graphics backend**, each a full implementation of the graphics-device contract against a different underlying technology. The directory nesting makes the relationship explicit: the two backends live in their own default-backend and Direct3D-12 subfolders under the common graphics-device source, two interchangeable concrete classes behind one abstract one.

```mermaid
flowchart TD
    api["graphics API layer (façade the engine calls)"]
    device["graphics device (abstract device: what a device can do)"]
    defaultBackend["default backend (concrete backend)"]
    d3d12["Direct3D 12 backend (concrete backend)"]
    api --> device
    device --> defaultBackend
    device --> d3d12
```

Which backend runs is a configuration choice, not a compile-time one. A default-backend-enabled console variable selects it, and its registered default value is `1`, whose own help text reads "Default backends Enabled." So **the default backend runs by default**; a value of `0` forces the Direct3D 12 path and `2` selects an experimental default-backend mode. Crucially, this is *not* a hot switch. Changing the graphics API does not swap implementations mid-frame; it sets a pending **graphics restart** that tears down and recreates the device at a frame boundary, after which the newly created device object carries the new backend. The abstraction is chosen once, at device creation, and then held fixed, which is exactly why the rest of the engine can call through it blindly.

That "call through it blindly" is the whole point of the seam. The live device is a singleton reached through a single global pointer — call it the device pointer. Engine code that needs the device to do something does not call a named function; it makes a **virtual call through the device's vtable**:

```
# the engine's universal way to ask the device to do something
device = *g_device              # the singleton backend object
device.vtable[slot](device, args...)   # dispatch into the default or Direct3D 12 backend
```

Because the device pointer holds whichever backend was created, that one virtual dispatch lands in the default or the Direct3D 12 backend without the caller knowing or caring which. **This virtual call is the scope edge of this chapter.** We follow the data all the way to it; the implementation it dispatches into (the backend's own buffer and texture state machine, its command lists, the driver underneath) is a named black box. (The interior really is the backend (Certain): the default backend's side carries resource-state wrappers over its own buffer and texture types; the Direct3D 12 side is a cluster of Direct3D 12 and graphics-vendor extension imports. We name those and stop.)

### A frame's drawable content becomes a render batch

Walking the frame tree every frame and re-deriving its geometry from scratch would be wasteful, so the client interposes a cache. For each frame that produces drawable content, the engine keeps a **render batch**, a collected bundle of that frame's geometry ready to be filled into buffers. The mapping is a chained hash map keyed by the frame itself: **base UI frame pointer → render batch pointer** (Certain). (The map's node type is a chained-hash node over a pair of frame pointer and batch pointer in the in-house container namespace; the render batch is a real class with its own runtime type record.)

What does a batch hold? Two kinds of sub-collection, because a frame produces two kinds of drawable thing:

- an array of fixed-size **sub-batch records** — the engine's per-renderable geometry units (the type behind them is the renderables sub-batch); these carry the quad/mesh geometry and the GPU resource handles for it, and
- a **text/string batch map**, keyed by a 64-bit handle (a font, texture, or material key) whose values are **text/texture sub-batch** objects. Text rendering collects per-font, per-glyph descriptors — named batched-render font descriptors, held in a thread-safe hash table — and each distinct descriptor becomes a text/texture sub-batch holding that run's geometry.

So a frame's visible strings and textures from the previous chapter land here as concrete entries: a line of text in a unit frame becomes glyph geometry grouped under its font into a text/texture sub-batch; a bar's backdrop texture becomes quad geometry in a sub-batch record. The tree described *what*; the batch holds *the geometry of what*.

### Build, cache, invalidate — all through a pool

The per-frame update of a batch is not an in-place diff. It is a **recycle-swap** backed by a pool. The build function pulls a fresh, zeroed batch record from a dedicated object pool, const-initializes a handful of its header fields (a seed count, a float color/scale component set to 1.0, flags and buffer pointers cleared), links the new batch in as the current one, and saves the *previous* batch aside. It then drains the old batch and returns it to the same pool.

```
build_frame_batch(frame_slot):
    new = pool.acquire()            # fresh batch from the render-batch pool
    init_header(new)                # seed count, color/scale = 1.0, pointers cleared
    old = frame_slot.current        # the previous frame's batch
    frame_slot.current = new        # swap the new one in
    teardown_and_recycle(old)       # drain old, return it to the pool
    return new

teardown_and_recycle(old):
    destroy_sub_records(old)        # the fixed-size geometry records
    destroy_string_batch_map(old)   # the u64 -> text/texture sub-batch map
    pool.release(old)               # back to the pool, not the heap
```

So "invalidate" means *the prior frame's batch is drained and recycled*, and "build" means *a fresh pooled batch is populated*. The cache is churned per frame rather than persistently diffed: the keying by frame earns reuse of the *slot and the pool block*, not necessarily of last frame's filled geometry. This leans directly on the memory design covered in the allocators chapter: like interface frames themselves, render batches are same-sized, high-churn objects, and the client recycles them through a pool so the common make-fill-drain cycle never hits the general heap. The batch destructor walks its string-batch bucket table, freeing each text/texture sub-batch down its own destructor chain, then iterates the fixed-size sub-records and frees each one: ordinary structured teardown, after which the whole block goes back to the pool.

### The fill, and the submit seam

Inside a batch's sub-records and text/texture sub-batch entries live the actual GPU resource handles. A sub-batch record carries a small bank of pointer slots — vertex buffer, index buffer, and texture/material handles — and the device owns the metadata that gives those buffers meaning. In particular the device holds a **vertex-buffer-format** table: a map from a 64-bit format key to a vertex-buffer-format object. A vertex buffer by itself is just bytes; the format record owned by the device says how to interpret those bytes (position, texture coordinate, color layout) when the buffer is drawn. The geometry written into a batch's vertex buffer is interpreted per this device-owned format at submit time.

The *fill* — writing the packed position/uv/color of each quad or glyph vertex into the mapped buffer — happens inside the batch build, in the body that populates each sub-record and text/texture sub-batch. The *submit and release* of those buffers and textures is the graphics-device virtual call. The sub-record handle-management path makes the seam explicit: for each of its live resource handles it either releases the handle **through the device vtable call** or, if release must be deferred, flips a "pending free" bit and leaves it for later. Before releasing a texture handle it first consults the device's own texture caches — a texture-file-hash → texture map and a solid-texture-key → texture map — so a batch's texture is itself a cache entry in the device, and the release goes back through the device that owns it.

```
release_sub_record_handles(record):
    for handle in record.gpu_handles:       # vertex/index buffer + texture slots
        if handle is live:
            prep_release(handle)             # consult device texture caches first
            device = *g_device
            device.vtable[RESOURCE_SLOT](device)   # <-- SCOPE EDGE: dispatch into backend
        else:
            handle.flags |= PENDING_FREE     # defer
```

That `device.vtable[RESOURCE_SLOT](device)` call is where this chapter stops. Everything up to it (the frame tree, the batch, the sub-records, the format table, the texture caches, the buffer handles) is engine-side and established (Certain). The instant control crosses that virtual call it is inside the default or the Direct3D 12 backend, manipulating the backend's own buffer/texture state or emitting into a Direct3D 12 command list. We name the backend and go no further.

### The frame scaffold around it all

The per-frame batch churn runs inside a graphics-layer frame scaffold. The engine keeps a per-frame statistics object (governed by the frame-stats console variable), and a begin/end pair wraps each rendered frame; it is at that frame boundary that device-lost handling and any pending graphics restart are processed, so the backend recreation discussed above happens here, between frames, never in the middle of one. (A shader-pipeline toggle, the cacheless-shader-mode console variable, sits in the same graphics configuration family as the default-backend-enabled console variable.) The internals of the begin/end bodies are an implementation detail beyond this discussion; what is established (Certain) is that the batch submissions happen within this scaffold and that the restart/device-lost handling lives at its boundary.

## Worked example: a line of text from frame to the submit call

Follow one concrete thing to the edge: a frame shows a line of text, say a unit frame's name label.

The frame is a base-UI-frame node in the tree from the previous chapter, currently shown and visible (its show bit set, and every ancestor's too). When the renderer processes it, it looks up the frame in the frame→batch map and builds (recycle-swaps) a fresh render batch for it from the pool. The label's text is grouped by its font: the engine forms a batched-render font descriptor for that font, and under a 64-bit key derived from it, a **text/texture sub-batch** is created in the batch's string-batch map to hold the glyph geometry. The glyphs' quads, each a few vertices of position, texture coordinate into the font atlas, and color, are packed into that batch's vertex buffer during the build. The buffer's byte layout is governed by a vertex-buffer-format the device owns, looked up by format key; the font atlas is a texture the device caches.

When those buffers and the atlas texture are submitted or released, the path runs through the sub-record/text-sub-batch handle management, which reaches the singleton device and makes the **virtual call through its vtable**. That call dispatches into whichever backend the default-backend-enabled console variable selected at device creation, the default backend by default. From there the text's vertices become a real draw in the backend's command stream. That final dispatch is the scope edge; the glyphs becoming lit pixels is the backend's and the driver's business, and this chapter does not claim to know it.

A UI quad (a bar's backdrop texture rather than text) takes the same shape through the sub-record geometry rather than the string-batch map: quad vertices packed into a vertex buffer, a texture handle, submit/release through the same device vtable call. Same seam, same edge.

## How it connects

**The frame tree feeds this subsystem.** The base-UI-frame tree from *The UI as a Tree* is the input: its show/visible bits decide which frames contribute, its strata and frame level decide draw order, and each drawable frame is the key into the frame→batch map. This chapter is the "then what" after the tree is laid out.

**The memory design backs the churn.** The render-batch pool is the same pattern *Allocators and Object Lifetime* describes for interface frames: a per-class recycling pool over the shared heap, exploiting that batches are same-sized and high-churn. Build acquires from the pool; teardown releases back to it; the general allocator is not in the common path.

**The graphics-device abstraction is where portability lives.** The three-layer graphics stack is a textbook strategy-pattern seam: one abstract device, two concrete backends, selected by configuration and held fixed per device lifetime. Everything the engine draws funnels through the one vtable so the engine never names a specific graphics API.

## What's open

Most of what this chapter does not establish sits *below* the scope edge by design, so the backend interior comes first.

**The backend interior is out of scope on purpose.** Past the graphics-device vtable call lies the default backend's buffer/texture state machine and the Direct3D 12 / vendor-extension command path. This chapter documents up to the virtual call and names the backend as a black box. That is the stated scope line.

**The per-vertex store loop is an implementation detail beyond this discussion.** The *structure* of the fill is established (Certain) — where the buffer pointer, the device-owned format key, and the resource handles live — but the exact instruction loop that packs each vertex's position/uv/color into the mapped buffer is left to the reader. We know the batch is filled and how its pieces are laid out; the byte-level store loop of one quad is an encoding detail out of scope here.

**The main-loop caller is `(Unverified)`.** The batch churn is driven once per frame (Certain), but the caller that reaches the build function is indirect: the dispatch comes through the interface-script render traversal, and the precise "main loop → render the UI" edge is `(Unverified)` — a named next step, not an established link.

**World geometry is scoped out.** Terrain chunks and models (built by a terrain-chunk geometry factory and a mesh geometry factory) are a named band in the render subsystem, but their deep vertex build is control-flow-obscured and left to the reader. They go through the *same* device vtable seam (which reconfirms the scope edge across the whole renderer) but their build path is deliberately out of scope here. This chapter is the *UI* render path to the GPU edge.

The render-to-texture cache (a cached-frame-buffer map keyed by frame, a sibling of the batch map) is band-located (Unverified); the plausible reading is that frames flagged render-to-texture get a cached GPU target instead of re-batching, but that is `(Unverified)` and this chapter does not lean on it.

## Design takeaway

**A hard abstract seam between "what to draw" and "how to draw it," with a pool and a per-frame cache in front of it.** The engine decides what to draw entirely in portable terms (frames, batches, sub-records, format keys) and crosses into a specific graphics API at exactly one kind of instruction: a virtual call on a singleton device. That single seam is what lets two completely different backends (the default backend and the Direct3D 12 one) sit behind one body of rendering code, chosen by a console variable and swapped only at a controlled device restart. In front of the seam, a pool absorbs the per-frame batch churn and a frame-keyed cache gives the renderer a place to reuse work. It is a lean, conventional graphics architecture, and the clean seam is exactly what lets the whole UI path be followed from a frame to the edge, and lets this account stop, cleanly, at the point where portable engine code ends and the backend begins.



# Timers and Scheduling


*The interface constantly needs to do something a little later — flash a warning in three seconds, repaint a bar ten times a second, retry once the server answers — and the timer subsystem is the small piece of native machinery that lets Lua ask for "later" and then actually delivers it, once per frame, off a millisecond clock.*

## Why it exists

Addon and interface code is written in Lua, and Lua on its own has no clock and no scheduler. Yet a huge amount of what the interface does is time-shaped: a cooldown sweep that needs to tick, a boss-timer bar that counts down, a tooltip that appears after a hover delay, a "try again in a moment" after a failed action. All of this is expressed through a tiny Lua surface — the deferred-timer API: a fire-after-a-delay call to run something once after a delay, a cancelable variant that hands back a handle you can cancel, and a repeating-timer call for something that repeats a set number of times.

Those three calls are the whole public contract, and they hide a scheduling problem. Who holds the pending work between now and when it is due? What clock decides "due"? When exactly does a due callback run — immediately, or at some safe point? And because the callbacks are Lua, often untrusted addon code, there is the same question the rest of the client keeps answering: how do you run that code without letting it poison the secure parts of the interface?

The client answers all of this natively, below the Lua line, with a design that is almost aggressively simple. There is no heap, no priority queue, no red-black tree of due-times. There are two flat lists of pending timers and a single sweep that runs once per frame. The simplicity is the point, and the rest of the chapter is why it holds up.

## The mechanism

### The timer object: one-shot or ticker, behind a variant

When Lua asks for a timer, the native side builds one entry and files it. Every entry is the same fixed-size slot in a vector, and inside that slot lives a tagged union: a two-arm variant from the in-house container namespace holding a one-shot-timer struct and a ticker-timer struct (Certain). The two arms are the two kinds of timer: the one-shot fires once, then is gone; the ticker fires, reschedules, and fires again. A small discriminant word in the slot records which arm is live, the standard variant "active index," which the fire path reads to decide how to treat the entry.

The timer's actual state lives in an inner object the slot points at, and its fields are (Certain):

- a **next-due time**, in milliseconds,
- an **interval**, in milliseconds (for tickers),
- a **remaining-iterations** count (for tickers with an iteration limit),
- a flag marking whether the timer repeats, and
- a **callback holder** — the object that owns the reference to the Lua function to call.

That is the entire per-timer state. Note what is *not* there: there is no linked-list pointer, no heap index, no position-in-a-sorted-structure. An entry does not know where it sits relative to other timers, because the subsystem never sorts them.

### Two registries, split by delay — and neither one is a heap

The single most important structural fact is how pending timers are stored, and it is the fact most likely to be gotten wrong by assuming the textbook design. A scheduler "should" keep its pending work in a priority queue keyed by due-time, so the earliest-due item is always cheap to find. This client does not. It keeps **two independent flat vectors**, and the thing that decides which vector a timer lands in is not its due-time but simply **whether its delay is zero**:

- the **immediate registry** holds zero-delay timers: a fire-after-a-delay call with a zero delay and friends, "run this on the next frame";
- the **delayed registry** holds everything with a positive delay.

Both are ordinary growable vectors — a base pointer, a count, and a capacity — holding the fixed-size timer slots back to back. (The capacity word reuses its top bit as a flag, masked off whenever the real capacity is read; a small implementation detail, not a scheduling feature.) New timers are always appended at the tail, in call order. **Insert never sorts.** By construction, then, the registry is not a priority queue (Certain): a heap would have to sift the new entry into place by due-time, and this code simply writes it after the last one and bumps the count.

The routing happens in the fire-after-a-delay / repeating-timer handler (Certain). The delay comes in from Lua as a floating-point number of seconds; the native code validates it is positive, guards against an overflow that would blow past a representable millisecond count, multiplies by one thousand to convert seconds to milliseconds, and truncates to an integer. It then branches on that integer:

```
schedule(delay_seconds, callback, ...):
    delay_ms = trunc(delay_seconds * 1000)      # seconds -> integer ms
    due_ms   = now_ms() + delay_ms              # stamp the due-time

    entry = make_timer_entry(due_ms, callback, ...)

    if delay_ms == 0:
        drain_immediate()                       # sweep the immediate set right now
        immediate_registry.append(entry)        # ... then file this one for next frame
    else:
        delayed_registry.append(entry)          # wait for the due-gated drain
```

There is a genuine quirk here, slightly surprising: when a zero-delay timer is scheduled, the handler **runs the immediate drain immediately**, before appending the new entry. So the call that schedules a zero-delay fire-after-a-delay also sweeps whatever immediate timers were already waiting, and the new one itself then rides along to be fired on the next frame. The delayed path does no such thing; a delayed timer is simply filed and left for its own due-gated sweep.

### The per-frame drain

Nothing above runs the timers. The registries just accumulate. The firing happens in a **single sweep that is driven once per frame**, from the frame tick, right before the frame's other end-of-frame cleanup work. (This is the same per-frame pump described in the execution-loop chapter; the timer drain is one of the steps that pump performs. The exact top-of-loop driver function is an implementation detail beyond this discussion — see the boundary section.)

The sweep handles the two registries with two drains of the same basic shape. The **immediate** drain fires its entries unconditionally; the **delayed** drain fires only the entries that have come due. Both work by relocating entries out of the live registry into staging storage and then walking that staging copy, which is precisely what lets a firing callback safely schedule *new* timers without corrupting the list being walked, the same re-entrancy instinct the event system uses for its listener lists.

The immediate drain opens with a coarse gate on the clock itself:

```
drain_immediate():
    if clock_not_yet_initialized:  return
    if now_ms() <= last_tick_ms:   return       # clock hasn't advanced a whole ms; idle

    move every entry  immediate_registry -> staging
    clear immediate_registry                    # live list now empty; safe to re-enter

    fire_loop(staging)                          # fire each; survivors go back
```

That "clock hasn't advanced" gate is a real short-circuit (Certain): within a single millisecond the drain does nothing, because nothing can have newly come due at millisecond resolution. The whole subsystem works in integer milliseconds, not in the floating-point seconds the Lua time query usually returns: the clock source is a plain 32-bit elapsed-millisecond counter, and every due-time, interval, and comparison is integer-ms arithmetic.

The delayed drain is the same relocate-and-walk, with one addition: before firing an entry it checks the entry's own due-time against the current clock. This is the per-entry due gate (Certain):

```
drain_delayed():
    now = now_ms()
    for entry in delayed_registry_staging:
        due = entry.next_due_ms
        if due > now:        continue            # not yet due -> skip, leave it pending
        fire_and_reschedule(entry, now)          # due -> fire
```

So the delayed registry *is* the scheduled set, and it carries its own filter in place. There is no separate "move ready timers from pending to active" step; the drain simply walks the whole delayed vector each frame and skips the ones that are not due yet. That is affordable precisely because the lists are expected to be short; it is the trade the design makes in exchange for never having to maintain a sorted structure.

### Firing one timer: validity, the Lua call, and reschedule-or-drop

The heart of both drains is the per-entry handler that actually fires a timer and decides its fate. It runs in a clear order (Certain):

```
fire_and_reschedule(entry, now):
    if callback_is_stale(entry):                 # owner gone / cancelled
        return DROP

    invoke_callback_tainted(entry.callback)      # the Lua pcall, under the taint barrier

    if entry is one_shot:
        return DROP                              # one-shot timer: fire once, gone
    if entry.remaining_iterations <= 0:
        return DROP                              # ticker exhausted
    entry.remaining_iterations -= 1
    entry.next_due_ms = now + entry.interval_ms  # reschedule the ticker
    return KEEP
```

The **validity gate** comes first. Before firing, the handler asks a liveness predicate whether the callback is still good. A timer is treated as stale (and silently dropped without firing) when its callback holder has been invalidated, which the predicate detects two ways: the holder has been explicitly marked cancelled, or the holder's recorded epoch no longer matches a global generation counter, meaning the frame or instance that owned the callback has since been torn down and recreated. Either way the timer fires nothing and is reclaimed. This is how a timer whose owner disappeared quietly stops existing, without anyone having to hunt it down in the vector.

If the callback is live, the handler **fires it**, and this is the one place the timer subsystem touches the rest of the client's machinery rather than its own. It does not just call a C function pointer. The callback is a Lua function, stored by reference in the Lua registry, and it is invoked through the exact same taint-instrumented path that the scripting runtime uses for frame script handlers: the invoke helper loads the shared `lua_State`, consults the two-tag taint context, and fetches the stored function from the registry by its reference before calling it under protection. It is the *same* path, not a parallel one (Certain): the timer fire uses the identical Lua-registry pseudo-index constant (`0xffffd8f0`) that the frame-script binding fire uses. A timer callback is taint-governed in exactly the way a button's click handler is; the scripting-runtime chapter is where that barrier is explained, and the timer subsystem simply routes through it.

After firing, the handler decides **reschedule or drop**. A one-shot timer is always dropped — it fired, it is done. A ticker with no iterations left is dropped as exhausted. Otherwise the ticker consumes one iteration, recomputes its next due-time as *now plus interval* (relative to the current clock, not to the original schedule, so a slow frame does not make a ticker try to "catch up") and survives. The fire loop re-files survivors back into the staging that becomes next frame's working set; dropped timers are released, which includes dropping the Lua registry reference to their callback and decrementing a global live-timer count. Dropping the registry reference is what finally lets the Lua function be collected.

### Cancel is lazy

The cancelable-timer and repeating-timer calls hand Lua a cancelable handle, and cancelling it does **not** reach into the vector and erase the entry. It cannot afford to: the drain may be mid-walk, and scanning the vector to find and remove one entry is exactly the work the design is trying to avoid. Instead, cancel is lazy: it **invalidates the callback holder** (the same holder the validity gate inspects), and then does nothing else. The entry stays in the registry, untouched, until the next frame's drain visits it, finds the validity gate now reports stale, fires nothing, and drops it on the spot. Cancellation is therefore a mark, and reclamation is the drain's ordinary job. (How the mark is reclaimed is established (Certain): an invalidated holder is detected and dropped by the drain. The precise Lua-facing cancel method that *writes* the mark is an implementation detail beyond this discussion; it is noted in the boundary section.)

## Worked example: a fire-after-a-delay that fires once, and a repeating-timer that repeats

**A fire-after-a-delay with a three-second delay and a callback function.** Lua hands the native handler a delay of three seconds and a function. The handler validates it, multiplies by one thousand to get three thousand milliseconds, reads the millisecond clock, stamps the entry's due-time as *now + 3000*, and, because the delay is not zero, appends the entry to the **delayed** registry as a one-shot timer. Nothing fires yet. Over the next roughly three seconds, every frame's delayed drain walks the registry, reaches this entry, compares its due-time against the current clock, finds *due > now*, and skips it. On the first frame where the clock has reached the due-time, the comparison flips, the validity gate confirms the callback is still live, and the handler invokes the callback through the taint-instrumented Lua path. Because it is a one-shot, the handler returns "drop": the entry is not re-filed, its registry reference is released, the live count drops, and the timer ceases to exist. It fired exactly once.

**A repeating-timer with a 0.1-second interval, a repaint callback, and ten iterations.** Here the handler also validates an iteration count (ten) and an interval (0.1 seconds → one hundred milliseconds), files a ticker timer into the **delayed** registry with its due-time set one hundred milliseconds out, and hands Lua a cancelable handle. Each time the drain finds it due, it fires the callback, sees iterations remaining, decrements the count, and reschedules the next due-time as *now + 100 ms*, then survives into the next frame's working set. After the tenth fire the remaining count reaches zero; on that fire the handler takes the "exhausted → drop" path and the ticker is reclaimed. Had any callback cancelled the handle midway, the next drain would have found the holder invalidated at the validity gate, fired nothing further, and dropped it — the repeats simply stop.

## How it connects

**It is driven by the execution loop.** The timer subsystem does not run itself any more than the event bus does. The per-frame pump described in the execution-loop chapter is what invokes the drain, once, at a fixed point in each frame tick. This chapter is the structure of the registries and the fire logic; that chapter is the beat on which the sweep happens.

**It fires through the scripting runtime's taint barrier.** The final mile of a timer — invoking the Lua callback — is not the timer subsystem's own invention. It reuses the exact registry-ref-and-taint fire path that the scripting-runtime chapter describes for frame script handlers, down to the same Lua registry pseudo-index. A timer callback is untrusted Lua treated with the same caution as any other handler; the timer subsystem's job ends at "the callback is due and live," and the scripting runtime's taint machinery takes it from there.

**It is a sibling of the event system.** The event bus and the timer registries are two instances of the same per-frame-drained design: accumulate work in a plain structure, sweep it once a frame, and guard the sweep against callbacks that mutate the structure mid-walk (the event bus with a deferral flag and queue, the timers with relocate-into-staging). Read together they show the client's house pattern for "run queued work safely each frame."

## What's open / the boundary

**The top-of-loop driver is an implementation detail beyond this discussion.** The drain is driven once per frame from the frame tick, immediately before the frame's other end-of-frame cleanup (Certain). The specific driver function at the very top of that loop sits inside a larger startup routine with no tidy function head to name. The *fact* that the drain runs once per frame at a fixed point is settled (Certain); the exact entry point that calls it is left to the reader, and this chapter deliberately does not invent a name for it.

**The staging-buffer choreography has two readings (Unverified).** The exact bookkeeping of how entries are shuffled between the live registry, a scratch vector, and the buffer that is actually walked while firing admits two interpretations — essentially, whether one staging buffer is shared between the immediate and delayed sweeps or each has its own. This is noted honestly as not fully settled. It is also non-load-bearing: every established fact in this chapter — two registries split by delay, unordered and tail-appended, drained once per frame, the immediate set fired unconditionally and the delayed set gated by `next_due <= now`, reschedule-or-drop, lazy cancel, integer-millisecond clock, no heap — holds identically under either reading.

**The Lua-facing cancel method is an implementation detail beyond this discussion.** The native reclamation of an invalidated timer is settled (Certain); the precise Lua method on the returned handle that *sets* the invalidating mark is left to the reader. What cancel *does* to the drain is established; the exact write it performs is out of scope here.

## Design takeaway

**Choosing linear scans over a priority queue, on purpose.** A scheduler textbook would reach for a heap keyed by due-time; this client keeps two unsorted vectors and walks them whole every frame, skipping the not-yet-due ones. That looks naive until you count the costs it avoids: no sift on insert, no rebalance on removal, no heap index to keep consistent while arbitrary Lua callbacks reschedule and cancel timers from inside the sweep. The design bets that the number of live timers at any instant is small and the frame rate bounds how often the scan runs, and under that bet, "scan everything, fire what's due, re-file what survives" is not just simpler but genuinely cheaper than maintaining order nobody needs. The split into a zero-delay set and a delayed set is the one piece of structure it keeps, and only because "fire next frame" and "fire when due" are genuinely different jobs. It is the same minimalism the rest of the client shows around per-frame work: keep the structure dumb, make the sweep safe, and let the frame be the clock.



---

# Part IX — Hiding the Round-Trip (Latency)

*One trick, repeated: act on a local guess, reconcile with the server.*



# Hiding the Round-Trip


*The game is server-authoritative — it owns the truth of your health, your position, and whether a spell casts — yet the client has to feel instant across a hundred milliseconds of wire. This part is about the single trick the client uses, over and over, to square that circle: act now on a local guess, then reconcile against the server's answer when it arrives.*

## Why this part exists

Imagine the honest client. Every time you press a button, it sends a request to the server and shows you nothing until the server answers. You take a hit, and the bar holds still until an update arrives. You step forward, and your character stays put until the server confirms the step. On a local network this would be fine, since the round-trip is a rounding error. Across the real internet, with tens to hundreds of milliseconds each way, it is unplayable: every action lands a visible fraction of a second after your finger moved, and the game feels like it is arguing with you.

The server cannot simply hand authority to the client, either. An MMO that trusted each client's claims about its own health, position, and spell outcomes would be trivially cheatable. The server has to own the truth. So the design sits on a hard tension: **the server is authoritative, but the client must feel instant.** Waiting is honest and unplayable; not waiting is playable and insecure.

The client resolves the tension by refusing to choose. It *does* wait for the server (the server's word is always final) but it does not make *you* wait to see something. It shows you a confident local guess immediately, sends the real request, and quietly fixes up the guess when authority arrives. Done well, the guess is almost always right, the fix is invisible, and the player experiences a responsive game sitting on top of a strict server.

## The shared idea: speculate, send, reconcile

Every chapter in this part is the same three-beat loop wearing different clothes:

1. **Speculate.** On a local clock, with no packet involved, write down a guess for the thing the server owns — a lower health number, a started cast, a new position — and show the player *that*, this frame.
2. **Send.** Transmit the real request or intent to the server. (The outbound leg mostly belongs to other chapters, *From Click to Command* and *The Wire*, and is only referenced here.)
3. **Reconcile.** When the server's authoritative answer arrives through the inbound path, bring the guess into line with the truth.

The loop is identical across the subsystems. What differs, and what makes each subsystem its own chapter, is the **reconciliation policy**: *how* the client brings a wrong guess back to the truth, tuned to the shape of the thing being predicted. The policy is where the design judgement lives, and all five reward a look side by side:

- **Health** predicts on damage, then **hard-snaps** on reconcile: overwrite the guess with the truth, no blend. It is the simplest policy, a single scalar replaced wholesale. There is no rollback and no continuous integration to correct.
- **Casts** preempt the cast locally, then **commit or roll back** by the cast GUID: a speculation that can be *rejected*, so it needs an explicit teardown path keyed to a handle shared by the guess and its eventual verdict.
- **Your own movement** integrates position every frame from local input, then reconciles against the server's correction, a continuously-advancing guess rather than a one-shot one.
- **Everyone else's movement** is the opposite problem: no action of your own to predict, only a trickle of jittery updates to present smoothly. The policy is an **adaptive, per-unit jitter buffer** feeding an **ease toward each authoritative target**, the richest policy of the five.
- And the policy itself, generalised, gets its own short essay: **snap the coordinates, smooth the clock**, correcting crisply in space while spending the smoothing budget on *when* updates apply, not on *where* the thing is drawn.

If you take one sentence from this part, take that last one. The naive instinct is to smooth the *value*: slide the avatar over, blend the health number toward the truth. This client almost never does. It corrects the value crisply and spends its smoothing elsewhere, in the presentation layer or in the arrival timeline. The design essay *Snap, Don't Slide* draws that out in full.

Seen together, the four live subsystems are one trick with four dials turned to different settings; each dial names what it predicts, how it reconciles, and the feel that policy buys.

```mermaid
graph TD
    T["The shared trick: act on a local guess, reconcile with the server"]
    T --> H["Health<br/>SNAP<br/>predict: health down on a hit<br/>reconcile: overwrite with truth, no blend<br/>feel: the bar reacts the instant you are hit"]
    T --> C["Cast<br/>COMMIT / ROLLBACK<br/>predict: the cast starts locally<br/>reconcile: confirm or retract by cast GUID<br/>feel: the cast bar begins before the server answers"]
    T --> M["Own movement<br/>INTEGRATE<br/>predict: dead-reckon position forward each frame<br/>reconcile: fold in the server correction<br/>feel: you move the frame you press a key"]
    T --> R["Remote movement<br/>DE-JITTER / EASE<br/>predict: nothing of your own<br/>reconcile: buffer, render in the past, ease to each target<br/>feel: other players glide instead of teleporting"]

    classDef trick fill:#1f2d3d,stroke:#4a6fa5,color:#ffffff
    classDef dial fill:#22313f,stroke:#5b8a72,color:#ffffff
    class T trick
    class H,C,M,R dial
```

## The recurring signature

One deeper structural fact ties all of this together, and it deserves naming on its own because it recurs in every subsystem. Across health, casts, and movement, the **authoritative value is brought into line by a server-driven inbound path**: the binding that pulls the server's answer off the wire and promotes it onto the object. That path is, in each case, reached through runtime-bound, reflection-walled machinery, so the exact store is an implementation detail beyond this discussion; what is certain in each case is its *effect*. The client's **speculative mirror**, by contrast, is ordinary, locally-written code: a predicted-health field, a preemptive cast slot, a predicted-position vector, all scribbled on freely by plain client logic.

The client predicts a *shadow* and reconciles it. It rarely (in the health case, *never*) writes the authoritative truth itself. Health is the one case where that is certain as a *negative* (Certain): there is no client-side value-store into the authoritative-health field, so the authoritative value is reached only through the server binding and every client computation touches the predicted mirror alone. For casts and movement the claim is narrower and honest: the authoritative promotion is an *effect* that comes from the server path (Certain), with its exact store an implementation detail beyond this discussion — not a guarantee that no client instruction ever touches the authoritative slot. That separation — a mirror you may scribble on, a truth you receive and promote — is the architectural backbone of the whole part.

## How the part is layered

The latency-hiding behaviour is spread across several cooperating layers; it helps to see the whole stack before meeting any one piece:

- **Native speculation:** the compiled code that writes the local guess (the damage predictor, the preemptive cast write, the per-frame position integrator). This is the hot, trusted path; movement's predictor sits deliberately *outside* the Lua taint model.
- **Native reconcile:** the inbound handlers that apply the server's authority (the health snap, the commit/rollback keyed by the cast GUID, the movement correction and the per-unit jitter buffer).
- **UI interpolation:** the presentation smoothing that makes even a hard snap look gentle. The health bar runs a per-frame frame-delta lerp toward its target, so a snapped *value* renders as a smooth sweep of the *bar*; the cast bar advances on the client clock. The value snaps; the pixels glide.
- **The addon event surface:** the Lua signals that let the interface observe the loop: the spellcast-sent event on the speculative start, the spellcast-succeeded / spellcast-failed events on the server's verdict (all keyed by the same cast GUID); the unit-health-changed event for reconciled health; the incoming-heal-prediction event for the incoming-heal overlay.
- **Console-variable tuning:** a few console variables that tune the *feel* without changing the shape: a spell-queue window (the input buffer that lets a chained cast fire the instant the current one ends) and the movement jitter window (the early-apply and late-apply event bounds, which bound how much the client nudges a message's apply-time to absorb jitter). *Console Variables* covers these.

Keep this as a map, not a walk; each mechanism chapter picks up its own slice in depth.

## What's coming

Five chapters follow, ordered shallow to deep. Read them in roughly this order:

- ***Hiding the Round-Trip: Predicting Health*** — the gentlest first example, and the one to start with. A single scalar, predicted on damage and hard-snapped on reconcile, with no rollback and no continuous correction. It is the smallest complete version of the machine, and the others point back to it as the clean case.
- ***Hiding the Round-Trip: Speculative Casts*** — a step up: a speculation that can be *rejected*, so it carries an explicit rollback path. Preempt the cast on the client clock, send, then commit or tear down by the cast GUID.
- ***Predicting Your Own Movement*** — the outbound half of movement: local input becomes a predicted position integrated every frame, then streamed to the server as intent.
- ***Smoothing Everyone Else*** — the richest chapter, and the deep end. Dozens of remote units, each rendered on its own small, self-tuned delay, fed by an adaptive per-unit jitter buffer and eased toward each authoritative target.
- ***Snap, Don't Slide*** — the design essay that names the policy running under all of the above: correct in space, smooth in time.

Health is the shallow end on purpose, and worth a word of calibration before you start it: health "prediction" is modest and **asymmetric**. The speculative value predictor is **damage-only**; it speculates your health *downward* on a hit, never upward on a heal, because showing you health you do not have is the dangerous direction. The incoming-heal display is a separate, cosmetic *forecast* of a heal or shield the server has already announced (a "heal is being cast on you," painted ahead of its landing) not a predicted health value at all. Do not over-read health; it is the least ambitious instance. Movement, and remote smoothing especially, is the deep end.

This part also leans on siblings outside the latency arc, naming rather than re-deriving them: *The Wire* (the socket seam), *The Packet Dispatcher* (inbound routing to handlers), *The World Model* (GUID-to-object resolution and the server object-update path that writes authoritative fields), *The Event System* (the `UNIT_*` fan-out), and *Console Variables* (the tuning surface). Each is its own chapter; this part borrows their results and points back to them rather than restating what they own.

## The honesty boundary: the server is a black box

One boundary governs this entire part, and it must be stated before any mechanism, because it is easy for a reader to come away believing more than the research supports.

**Everything in this part is the client's half of a two-sided system. The server is a black box.** How the server computes authoritative health — the real damage math, the absorbs, the order of operations. Whether and how much prediction or lag-compensation lives on the server side. How the timestamps the client stamps on its messages relate to real-world or server time. **All of it is out of scope and unknowable from the client alone.** The movement timestamp, for instance, is raw local monotonic time with no server anchor (Certain), which means the *absolute* staleness of any message the client sends is something the client itself cannot know.

This is a **boundary of the subject, not a gap in the account.** The server's logic is simply not part of the client, and no further study of the client would reveal it. A reader should not finish this part thinking the server has been described. It has not. This part describes a client that receives numbers and reacts to them, gracefully and cleverly, not a simulation that produces them.

There is a second, narrower honesty note, of a different kind. A couple of the deepest inbound bindings — the exact instruction that pulls an authoritative value off the wire and stores it onto the object — are runtime-bound or reflection-walled, reached through subscriber callbacks. In those cases the *effect* is certain (authoritative health, for example, is written only by the server path and never by the client), while the single store that does it is an implementation detail beyond this discussion. These are honest edges, named where they occur in the mechanism chapters: not gaps to apologise for, and not claims dressed up as more than they are.

## Takeaway

When a value is owned by an authority a round-trip away, and showing it late feels worse than showing it slightly wrong, keep two copies: a local prediction you may scribble on, and an authoritative one you may only receive and replace. Predict in the safe direction. Reconcile by a crisp correction, not by blending truth with your guess. Spend your smoothing budget on the presentation and on *when* updates apply, not on the quantity itself. The client makes that bargain for health, for casts, and for movement, with the same instinct each time and a reconciliation policy fitted to each field. Once you see the machine in the shallow end — health — you will recognise it everywhere else in this part.



# Hiding the Round-Trip: Predicting Health


Health is the simplest place to watch the client lie well. You take a hit, the bar drops *now*, before the server has said a word about it. This chapter is the cleanest instance of the pattern the whole "Hiding the Round-Trip" part is built on: **speculate, then reconcile.** It is simpler than casting (no rollback, just a correction) and simpler than movement (no continuous integration of a motion state). If you want to understand the architecture before meeting its complicated cousins, start here.

## Why it exists

The part introduction *Hiding the Round-Trip* lays out why a server-authoritative client cannot make the player wait a round-trip to see server-owned state change. Health is the *simplest* instance of that bargain, for a concrete reason: a speculated cast can be rejected, so it needs an explicit rollback path; a speculated position is integrated frame over frame, so it drifts and needs continuous correction; a speculated health value needs neither. It is a single scalar that gets *replaced* wholesale when the real one lands: speculate, then snap. That is the entire lifecycle.

For health the guess is a damage estimate. When a damage event reaches the client, it subtracts the amount from a locally-held number and the bar reacts on the same frame. The server's authoritative figure is still in flight; the player never notices, because the number they were shown is almost always right.

## The mechanism

The client keeps two separate health numbers on each unit, plus the maximum:

- **Predicted health:** the client's local guess. This is what the bar reads by default.
- **Authoritative health:** the server's figure, written *only* when a server object update arrives.
- **Max health:** the ceiling, also server-written, used as the clamp bound.

These are distinct fields. The whole design hinges on that separation: the client scribbles freely on the predicted value and treats the authoritative value as read-only truth it is not allowed to invent.

### Predicting forward: damage only

When damage happens, and *only* when damage happens, a client-side predictor adjusts the *predicted* field. It is a clamped subtraction:

```
on damage(unit, amount):
    new = predicted_health(unit) - amount
    new = clamp(new, 1, max_health(unit))   # never below 1, never above max
    set_predicted_health(unit, new)
```

Two details here matter (Certain). First, the floor is **1**, not 0: the predictor will not speculate a unit into death. Death is the server's call; the client refuses to pre-empt it. Second, the input is a *damage* event. Melee swing damage and generic damage both drive this path; there is more than one code route into the subtraction, but they all do the same clamped decrement.

Heals are the striking asymmetry. **Heals are not predicted forward.** The heal path only *reads* predicted health; it never pushes the number upward speculatively. There is a good reason, and it is a design choice, not an oversight: an over-predicted heal would show the player health they do not have, which is far more dangerous than an under-shown bar, since it invites a fatal decision. Damage prediction, by contrast, errs toward showing you as *more* hurt than you might be, which is the safe direction. So the client speculates downward on damage and waits for authority on healing.

(There is one more subtlety (Certain): the setter short-circuits when the new value equals the current one, so no change means no work. A clean no-op on redundant updates. Nice, but not load-bearing for the story.)

### Reconciling: snap, don't blend

When a server object update lands with a fresh authoritative health, the client reconciles. The reconcile is the plainest operation imaginable, a copy:

```
on authoritative_update(unit):
    # authoritative_health(unit) was just written by the object-update path
    set_predicted_health(unit, authoritative_health(unit))   # hard snap
```

Predicted health is *overwritten* by authoritative health. There is no averaging, no easing, no partial blend of the two numbers. The guess is discarded and the truth takes its place. If the prediction was right (the usual case) the snap is invisible because it writes the same value. If the prediction was wrong, the number jumps, instantly, to the correct one.

This is the same discipline the movement system follows under the banner "snap the value, lerp the bar" (see *Snap, Don't Slide*): corrections to the authoritative quantity are a **hard set**, never a slide. The client does not try to make a wrong value gracefully *become* a right value in the data model. It replaces it.

### Reading: predicted or authoritative

The read path chooses which number to return. The Lua-facing health query takes a flag ("use predicted?") and branches on it:

```
unit_health(unit, use_predicted):
    base = use_predicted ? predicted_health(unit) : authoritative_health(unit)
    return round(base * display_scale(unit))
```

The default read is the predicted value, which is what makes the bar feel instant. A caller that explicitly wants the server's last word can ask for the authoritative field instead. (The resolver also has a cached-override path, gated by a capability bit on the unit, where a value is pulled from a global lookup table instead of the resident field; this exists for special display cases and sits alongside the plain read rather than replacing it.)

### The third layer: even the snap looks smooth

There is a lovely final move here, and it is the part most people get wrong when they describe it. The data-model snap is hard — predicted health is overwritten in one step. But the *bar on screen* does not jump. The health bar is driven through a smoothing mixin that eases its displayed value toward the target a little each frame:

```
each frame:
    displayed = frame_delta_lerp(displayed, target, 0.25)   # ~quarter of the gap per frame, fps-independent
    if close_enough(displayed, target): displayed = target
```

So a mispredict reconciling to the server shows up as a quick glide, not a flicker. The target value snapped; the pixels catch up over a few frames.

Keep the two halves distinct, because the precision is the whole point:

- **The value snaps.** Predicted health is replaced by authoritative health, hard.
- **The bar lerps.** The on-screen fill eases toward that new value at a fixed factor per frame.

The visual smoothness is entirely in the presentation layer. The data model never blends two numbers together. (The value-snap and setter paths are native-client code (Certain); the bar's ease comes from the client's own interface source (Likely).)

Three layers, then, in order: **predict the value** (clamped decrement on damage), **snap on reconcile** (overwrite with authority), and **lerp the bar** (ease the display). That stack is the chapter.

### Incoming heals: a separate speculative display

One thing sits beside this and is easy to confuse with the health predictor but is not the same mechanism, and the distinction matters enough to be blunt about it. The UI paints *incoming* heals and absorb shields onto the health bar ahead of their landing: segments drawn past the current fill showing "a heal is on its way" or "you have a shield." This is a dedicated display driven off its own events, computed by a heal-prediction calculator and clamped so the painted segments do not overflow the bar.

It is a cosmetic *forecast* of a heal or shield the client has already been told about, not a prediction of the health value, and it is modest by design. It does not speculate a number into existence the way the damage predictor does; it draws a ghost segment for an incoming amount the server has already announced, and it does not touch predicted health at all. When the heal actually lands, authoritative health moves up, the bar glides to meet it, and the painted segment shrinks: a hand-off from "predicted segment" to "real fill." So healing is visually anticipated in a separate overlay, while the health *number* itself still waits for the server. That keeps the safe-direction rule intact: the value you can be killed by is never speculated upward.

## Worked example: one hit, predicted and confirmed

Trace a single sword swing against you.

1. **The swing resolves on the server** and a damage event reaches your client. The predictor reads your predicted health, subtracts the swing amount, clamps to `[1, max]`, and writes the result back to predicted health. This frame.
2. **The bar reacts.** The default read returns predicted health, the smoothing mixin notes a lower target, and over the next few frames the fill eases down. You see the hit immediately.
3. **Some milliseconds later, the server's object update arrives** carrying your new authoritative health. The object-update path writes the authoritative field.
4. **The client reconciles:** predicted health is overwritten by authoritative health, a hard snap. If the predictor guessed right, this writes the same number and nothing visible happens. If it guessed wrong (an absorb you didn't account for, a heal that landed in the same window), predicted health jumps to the correct figure.
5. **The bar follows.** It eases toward whatever the snapped value now is. The correction, if any, reads as a quick slide.

The player's experience: instant feedback, correct almost always, and self-healing when it isn't.

## How it connects

Health prediction is one of several instances of the same architecture, and it is the one the others point back to as the clean case:

- ***Snap, Don't Slide*** uses health as its parallel and coins the phrase this chapter lives by, "snap the value, lerp the bar." Health is the example that chapter is pointing at.
- ***Hiding the Round-Trip: Speculative Casts*** is the next step up: a speculated cast can be rejected, so it carries an explicit rollback keyed by cast GUID. Health has no rollback; the reconcile is just a snap.
- ***Predicting Your Own Movement*** and ***Smoothing Everyone Else*** are the most complex instances: a continuously integrated state that drifts and must be corrected every frame. Health is a single scalar that is simply replaced.

On the plumbing side, the reconcile is triggered by the server object-update path described in ***The World Model***, the same inbound binding that writes every other server-owned field onto a unit. The events that tell the UI to re-read health and to repaint the incoming-heal overlay are part of ***The Event System*** (the authoritative-health change is a coalesced, once-per-frame signal; the incoming-heal change is its own event).

## What's open / the boundary

The hard boundary here is the obvious one: **the server is a black box.** Everything in this chapter is the *client's* behaviour. The authoritative health value appears on the unit via the server object-update path, and *how the server computed it* (the real damage math, the order of operations, the absorbs) is entirely out of scope. This chapter describes a client that receives a number and reacts to it, not a simulation that produces the number.

One fact makes that boundary unusually crisp, and it is the deepest point in the chapter: **the client never writes authoritative health itself** (Certain). There is no client-side value store into the authoritative-health field — only a constructor's zero-init and copies *out* of it. The authoritative field is written solely by the server-driven object-update binding; every client-side computation touches only the predicted mirror. The client predicts a shadow value and never lays a finger on the real one.

That binding (the exact instruction that pulls the new health off the wire and stores it into the authoritative field) is reached through a runtime-populated subscriber callback, so the precise store is an implementation detail beyond this discussion. What it *does* is certain (Certain) — authoritative health is written only there — while the single instruction that does it is left to the reader.

## Design takeaway

The pattern generalises past games. When a value is owned by an authority a round-trip away, and showing it late feels worse than showing it slightly wrong, keep **two** copies: a local prediction you may scribble on, and an authoritative one you may only replace. Predict in the safe direction (here: downward, never toward a fatal over-estimate), reconcile by hard overwrite rather than by blending truth with your guess, and spend your smoothing budget in the *presentation*: ease the pixels, not the number. The value snaps; the bar lerps. It is the smallest complete version of the speculate-then-reconcile machine, and once you see it in health you see it everywhere else in this part.



# Hiding the Round-Trip: Speculative Casts


*When a player presses a cast, the cast bar, the cooldown swipe, and the global cooldown all begin instantly, before the server has heard a word about it; this chapter follows how the client fakes that start locally and then quietly reconciles it against the server's authoritative answer.*

## Why it exists

The part introduction *Hiding the Round-Trip* sets up the tension this chapter inherits: the server owns whether a spell casts, but the player cannot be made to wait a round-trip to see the cast begin. This chapter is the *actions* instance of the part's speculate-then-reconcile loop, and its distinguishing feature is that the speculation can be *rejected*, so unlike health, it carries an explicit rollback.

The instant a cast begins locally, the client *speculates*: it writes down a cast as though it had already started, starts the cast bar filling, begins the cooldown swipe, and plays the cast animation — all on the client's own clock, with no packet involved. Then it sends the request. Later, when the server's answer arrives, the client *reconciles*: if the server confirms the cast, the speculative state is committed and promoted to authoritative; if the server rejects or interrupts it, the speculative state is torn down and the predicted cooldown is retracted.

The system that owns this is a C++ class, the client spell-cast object, whose source file sits under the client's spell module (Certain). The speculative start has its own internal word: the client does not call it "prediction," it calls it **preemptive**, as in *preempt the server*. That naming is worth keeping, because it captures the intent exactly: do the work first, ask permission after.

## The mechanism

The loop has three legs. First the client **preempts**: it fabricates a local cast on cast-begin. Then it **sends** the request to the server (that leg belongs to the *From Click to Command* chapter and is only referenced here). Then it **reconciles**: an inbound message from the server either commits the speculative cast or rolls it back. The clean part of the design is that all three legs are keyed on the same handle, the *cast GUID*, so the speculative start and its eventual outcome always find each other.

### The preempt: fabricating a cast on the client clock

When a cast begins locally, the client runs a cast-begin path that writes a complete *active-cast record* into the caster object. This is not driven by a packet. It is driven by the player's input and the engine's cast dispatch. The record it writes includes the spell id, the target handle and target GUID copied from the cast request, the source and target coordinates, and, critically, two timestamps taken from the client clock.

The client clock here is a plain global millisecond counter, written only by the operating-system timer update and read by this timing code. It is *not* packet-sourced (Certain). That is the whole trick: the cast's start and end times are computed locally, so the cast bar has a start and an end before the server has acknowledged anything.

```
on cast_begin(caster, request, castTimeMs, preemptFlag):
    if request.spellId != 0:
        caster.castGeneration  += 1              # a per-caster sequence counter
        caster.predictedSpellId = request.spellId
        caster.targetHandle     = request.targetHandle
        caster.targetGuid       = request.targetGuid
        caster.sourceCoords     = request.sourceCoords
        now = clientClockMs()                     # NOT from any packet
        caster.castStart = now
        caster.castEnd   = now + castTimeMs        # end computed locally
```

Immediately after writing the record, if the cast's target is the caster itself, the path fires a cooldown UI event: the *same* event the inbound server cooldown handler fires when a real cooldown packet arrives. Firing it here, locally, on cast-begin, is a predicted cooldown: the action-bar swipe and the global cooldown begin on the client's own clock, ahead of the authoritative cooldown the server will later send.

```
    if request.target == caster:
        fireCooldownUpdateEvent(spellBookState, { spellId })   # same event the
                                                               # server cooldown
                                                               # handler fires
```

Then, if no cast is already active on the caster, the path starts the preemptive visual and animation. This writes a second block of local cast state (a cast source position and orientation, the active casting-spell id, the cast GUID, the target) and plays the cast animation and visual kit. At its tail it stamps a cast-start timestamp from the client clock (if one is not already set) and starts a local *cast-timeline scheduler* running. None of this reads a packet; it is pure local state plus visuals.

What makes the cast bar fill smoothly is this timeline scheduler. The client keeps a global doubly-linked list of active spell-cast records, the live "casts in flight" table, read from dozens of sites across the spell system. The scheduler walks each cast's list of timed stages and fires a stage the moment the client clock passes that stage's scheduled time. In other words, the client runs the cast *forward on its own clock*, independent of the server:

```
each frame:
    now = clientClockMs()
    for cast in activeCastList:
        for stage in cast.pendingStages:
            if now >= cast.castStart + stage.delay:
                fire(stage)
                move stage -> cast.doneStages
```

The UI layer leans on exactly this. The cast bar is not driven by the smoothing mixins other bars use; it is a plain status bar advanced by a per-frame update against the client clock, from the predicted start. The client clock *is* the smoothing: the bar glides because it is being integrated locally, not stepped by server ticks. When the server's timing disagrees, the reconcile adjusts the end time and the bar simply slides to match.

### The send

Between preempt and reconcile, the client sends the cast request to the server. That leg — the Lua cast-spell-by-id call call resolving through the binding table to a native handler, which builds a difficulty-stamped request payload and hands it to the transport — is the subject of the *From Click to Command* chapter, and is not re-derived here. For this chapter two facts are enough: the request goes out carrying a cast GUID, and by the time it does, the client has already shown the player a started cast.

### The reconcile: commit or roll back, keyed by cast GUID

Eventually the server answers. Its answers arrive as inbound messages routed through the packet dispatcher (specifically the same spell switch-table dispatcher family that handles cooldowns) and the handlers are installed at spell-subsystem startup by the same initializer that installs the cooldown handlers. Three inbound messages matter to this loop, and by their behavior they play three roles:

- an **authoritative cast-start apply** (the cast-begin message),
- a **success / commit** message (the cast-success message),
- a **failure / interrupt** message (the cast-failed message).

A note on honesty here: the message *identities* and their routing to these handlers are certain (Certain). The *role names* — calling them "cast-start," "cast-go," and "cast-failed" — are a strong inference from what the handlers do (Likely), not a wire-name literal; the wire-class names for these three messages are `(Unverified)`. So this chapter describes them by role.

Both the commit and the rollback handlers begin at the same place: one shared lookup that finds the speculative cast by its GUID. That lookup walks the active-cast list first, matching the incoming GUID against each record's stored GUID; failing that, it consults a GUID-keyed hash map, the in-house GUID-to-cast-pointer registry that tracks casts by GUID. On a miss, it creates a record, stores the caster GUID and cast GUID into it, and inserts it into the map. This is the join: the server's message and the player's speculative cast meet through a single GUID lookup.

```
reconcile(incoming):
    cast = findOrCreateCastByGuid(incoming.castGuid)   # list, then GUID map
    if cast == null: return
    # ... then either commit or roll back ...
```

**On commit** (the success message), the handler sets a *confirm bit* on the cast record, applies the server's cast stage and flags, resolves the caster, applies the authoritative unit visuals, and then finalizes — walking the event-bus subscribers and firing the spellcast script events that tell the UI and addons the cast landed, before removing the cast record.

```
# commit (cast-success message)
cast = findOrCreateCastByGuid(incoming.castGuid)
if cast and spellAllowed(incoming.spellId):
    cast.flags |= CONFIRM_BIT              # arm the confirm bit
    applyServerStage(cast, incoming.stage)
    finalizeAndFanoutEvents(cast)          # fires the spellcast-succeeded event, etc.
    finalizeRecord(cast)
```

**On rollback** (the failure/interrupt message), the same GUID lookup runs, and then a failure body reads the server's result code, sets the same confirm bit, tears down the predicted active-cast and visual state, and, importantly, *retracts the predicted cooldown*: it walks the cooldown store, zeroes the matching spell's fields, and fires the cooldown UI event again so the swipe the client started on cast-begin is pulled back. Then it fans out the appropriate script event: a normal stop versus a real failure or interrupt, depending on the result code.

```
# rollback (cast-failed message)
cast = findOrCreateCastByGuid(incoming.castGuid)
if cast and spellAllowed(incoming.spellId):
    cast.flags |= CONFIRM_BIT
    handleFailureOrInterrupt(cast, incoming.resultCode, incoming.spellId)
    retractPredictedCooldown(incoming.spellId)   # undo the preempt cooldown
    fireCooldownUpdateEvent(spellBookState, { spellId })
    finalizeRecord(cast)
```

Two details make this loop tight rather than hand-wavy. The first is the confirm bit. The shared finalizer that flushes a cast's timed events is gated on that bit: the commit flush runs *only* when the confirm bit is set. Both inbound handlers set the bit before reaching the finalizer, which means the arrival of a server message is exactly what unlocks the flush. The speculative cast runs forward on the client clock, but it is not *committed* until the server's packet arms the confirm bit. That is the reconcile boundary expressed as a single flag.

The second detail is the handoff from speculative to authoritative state, which holds in both directions (Certain). The caster object carries *two* mirror sets of cast slots: a preemptive set and an authoritative set. The preempt write (on cast-begin) fills the preemptive slots (the predicted spell id, the predicted start and end) and zeroes the authoritative ones. The authoritative cast-start apply (the server's cast-start message) does the exact opposite: it fills the authoritative slots with the real spell id and the real window, and *clears the preempt field*. The same visual-apply helper is called from both. So when the server confirms, the client swaps ownership of the cast from the speculative slot to the authoritative slot on the same object: the latency-hider's authoritative replace, made concrete as two mirror field-sets swapped on confirmation.

```
# preempt write (cast-begin):           # authoritative write (server cast-start):
caster.predictedSpellId = spellId       caster.predictedSpellId = 0      # cleared
caster.authoritativeSpellId = 0         caster.authoritativeSpellId = spellId
caster.predictStart = now()             caster.authStart = now()
caster.predictEnd   = now()+castTime    caster.authEnd   = now()+castTime
applyVisual(caster, spellId)            applyVisual(caster, spellId)     # same helper
```

The whole loop collapses to one picture: the client preempts on its own clock, sends the request, and then the server's answer forks the speculation into a commit or a rollback, both matched back to the speculative cast by the same cast GUID.

```mermaid
sequenceDiagram
    participant Player
    participant Client as "Client (own clock)"
    participant Server as "Server (authoritative)"

    Player->>Client: "presses cast"
    Note over Client: "PREEMPT on client clock"
    Client->>Client: "cast bar / cooldown / GCD begin now (no packet)"
    Client->>Client: "write speculative cast, stamp cast GUID"
    Client->>Server: "send cast request (carries cast GUID)"

    Server-->>Client: "answer (cast-success OR cast-failed)"

    alt "cast-success message"
        Note over Client: "find speculative cast by cast GUID"
        Client->>Client: "SET confirm bit"
        Note over Client: "confirm bit SET -> flush gate opens"
        Client->>Client: "COMMIT: promote speculative to authoritative (mirror swap)"
    else "cast-failed message"
        Note over Client: "find speculative cast by cast GUID"
        Client->>Client: "SET confirm bit"
        Note over Client: "confirm bit SET -> flush gate opens"
        Client->>Client: "ROLLBACK: tear down cast bar, retract predicted cooldown"
    end
```

## Worked example: one cast, pressed and confirmed

Trace a single instant cast the player presses, that the server accepts.

1. The player presses the ability. On key-down (the client defaults to firing action buttons on key-down, not key-up, to shave the release delay) the cast-begin path runs.
2. The path writes an active-cast record into the caster: spell id, target, and a cast window computed from the client clock — start is *now*, end is *now + cast time*. A cast GUID is stamped into the record.
3. Because the cast targets the caster, the path fires the cooldown UI event locally. The global-cooldown swipe starts filling immediately.
4. The preemptive visual starts: the animation plays, the cast bar begins advancing on the client clock, and the local cast timeline begins scheduling the cast's stages. To the player, the cast has already begun, with zero perceived latency.
5. The request goes out to the server (the *From Click to Command* leg), carrying the cast GUID.
6. A round-trip later, the success message arrives (the cast-success message). The dispatcher routes it to the commit handler. The handler looks up the speculative cast by its GUID, finds the record the preempt created, sets the confirm bit, applies the server's stage, and finalizes, firing the spellcast-succeeded event out to the UI and any listening addon, keyed by the same cast GUID the whole loop has carried.
7. The confirm bit, now set, unlocks the commit flush in the finalizer. The authoritative cast-start apply (if the server also sent the cast-start message) fills the authoritative slots and clears the preempt field. The speculative cast is now the real cast. The player never saw a seam.

Had the server *rejected* the cast instead, step 6 would route to the rollback handler: same GUID lookup, but the failure body tears down the predicted visual, retracts the cooldown swipe it had started, and fires the spellcast-failed or spellcast-interrupted event. The cast bar disappears and the swipe snaps back: the cost of being wrong about a speculation.

## How it connects

This chapter sits in the middle of several others. The **From Click to Command** chapter owns the send leg (how a Lua cast-spell-by-id call becomes an outbound request) and this chapter picks up at the local speculation that runs alongside that send. The **packet dispatcher** chapter explains how the three inbound reconcile messages are routed to their handlers through the spell switch table, the same mechanism, and the same subsystem initializer, that installs the cooldown handler. The **event system** chapter owns the spellcast-event fan-out: the commit and rollback handlers hand off to the event bus, and that is where the UI and addons observe the loop. The reconcile key, the cast GUID, is exposed all the way out to Lua: it rides on the speculative spellcast-sent event and on every later cast event, so an addon ties a speculative cast to its confirmed or failed outcome by the same GUID the native code uses.

The feel of the loop is tuned by a small set of console variables, covered in the **console-variables** chapter. The most important is a spell-queue window (400 ms by default): the input-buffer window that accepts a *next* cast during the tail of the current cast or global cooldown, so a chained ability fires the instant the current one ends rather than after another round-trip. The spell queue is what makes ability chaining feel continuous; the preemptive cast is what makes each individual press feel instant. Firing on key-down and running the cast bar on the client clock are the other two feel levers.

Finally, this is one of three siblings. The same speculate-then-reconcile pattern appears in **health prediction** (incoming heals and absorb shields drawn ahead of the server's authoritative health) and in **movement** (local motion blended against server corrections). Actions, health, and movement are three instances of one architecture; this chapter is the actions one.

## What's open / the boundary

A few edges are honestly short of fully proven, and the prose above has kept to the proven side of each.

- **The message role names (Likely).** The routing of the cast-begin, cast-success, and cast-failed messages to their handlers is certain (Certain). Calling them "cast-start," "success," and "failure" is a strong inference from handler behavior (Likely), not a confirmed wire name; the wire-class names for these three messages are `(Unverified)`. The chapter names them by role for that reason.
- **The GUID-keyed cast map's node type.** The GUID→cast map is the reconcile lookup structure (Certain): it is read from across the spell band and keyed exactly as a by-GUID reconcile needs. Its specific internal node-type layout is an implementation detail beyond this discussion, so the chapter describes the map by its role.
- **The predicted cooldown is behavioral, not a named module.** There is no self-named "predicted cooldown" subsystem. What is certain is the behavior (Certain): the cast-begin path fires the cooldown event locally, and the server's cooldown message later overwrites the authoritative store, with the rollback path retracting the predicted swipe. "Predicted cooldown" is a true description of that behavior, not a module name the client uses.
- **The full outbound encode.** The field-by-field assembly of the cast request is the *From Click to Command* chapter's open edge, not this one; here it is simply the send leg.

Everything else in the loop is certain (Certain): the local speculative write and its client-clock timing, the predicted-cooldown fire, the active-cast list and the cast-timeline scheduler, the finish and the teardown bodies, the cast-GUID lookup shared by commit and rollback, the confirm-bit flush gate, and the preempt↔authoritative slot mirror swapped on confirmation.

## Design takeaway

The transferable idea here is narrow and durable: when an authoritative server owns the truth but a human owns the impatience, let the client *lie forward on its own clock* and reconcile backward against the authority. The discipline that keeps the lie honest is a single shared key (the cast GUID) that binds the speculation to its eventual verdict, and a single bit (the confirm bit) that marks the exact moment the authority has spoken. Speculation without a reconcile key is just a desync waiting to happen; a reconcile key without a commit flag is a loop that never knows when it is safe to finish. The client spell-cast loop has both, which is why a pressed cast can feel instant without ever letting the client overrule the server.



# Predicting Your Own Movement


When you press the forward key, your character starts moving *that frame*, long before any server has heard about it. The client does not ask permission to move you; it moves you itself and tells the server afterward. This chapter is about that outbound half of the loop: how local input becomes predicted motion on screen, and how that motion becomes a message on the wire.

## Why it exists / the problem

The part introduction "Hiding the Round-Trip" frames the bargain this chapter inherits: a server-authoritative client cannot make the player wait a round-trip to see their own character move. Movement is the instance where the predicted state is a *position* that the client integrates forward every frame from local input (a continuously-advancing guess rather than a one-shot one) and streams to the server as intent.

This chapter covers the *outbound* leg of that instance: input, integration, and send. It keeps its own copy of the local player's position and advances that copy immediately from local input, trusting that the server will (almost always) agree; the player sees instantaneous, smooth motion because the client is *predicting* the authoritative state rather than waiting for it. The reconcile leg (snap-back to an authoritative position) and the remote-player counterpart live in the sibling chapter "Smoothing Everyone Else."

A note on scope that shapes everything below: the server is a black box. Every claim here is about what the *client* does, what it computes, stamps, and transmits. What the server does with those messages, how it validates them, how it lag-compensates: none of that is part of the client and none of it is claimed here.

## The mechanism

### The mover and its predicted position

Each unit in the client owns a movement component, an instance reached through a fixed slot on the unit. The research names this component **the mover**. It is the single object that holds everything movement needs: the current velocity-related state, a table of speeds, two bitfields that describe *how* the unit is moving, and (the field this whole chapter orbits) a predicted position, a three-float vector `{x, y, z}` that is the client's live, local answer to "where am I right now."

That predicted-position vector is what the renderer draws and what the outbound packet carries. It is not a value handed down by the server; it is a value the client integrates forward every frame.

### Integration: `pos += v * dt`, on the frame clock

The core of local prediction is almost embarrassingly simple (Certain). Every frame, the client takes the mover's current speed, multiplies it by the elapsed time since the last frame, and adds the result into the predicted position:

```
// per frame, for the locally controlled mover
v  = GetEffectiveSpeed(mover)      // scalar speed magnitude
dt = frameDelta                    // seconds since last physics step
mover.pos.x += vx * dt
mover.pos.y += vy * dt
mover.pos.z += vz * dt
```

Two details in that sketch are load-bearing (Certain).

First, `dt` is the **frame delta from the movement/collision clock**, not any wall-clock or network timestamp. The integrator reads a per-frame elapsed time computed by the movement engine's own clock context, the same clock tied to the collision module. This matters: the predicted position advances in step with how fast the client is rendering frames, decoupled entirely from the separate millisecond clock the client uses for message timestamps (more on that clock below). The engine integrates in small sub-steps, sweeping against collision geometry between them, so the real loop advances the position in slices rather than one big jump. The `pos += v*dt` store is the commit at the end of a slice.

Second, `v`, the speed magnitude, is not a constant. It comes from an effective-speed computation on the mover, and that computation is where "walking vs running vs swimming vs flying" and "am I slowed or hasted" actually enter the prediction.

### Choosing a speed: two bitfields and two gates

The mover carries two separate bitfields that together decide *how* it is moving:

- A **64-bit move-flags field**, the input/physics state. Bits in here mean "strafing left/right," "pitching up/down," "falling," "attached to a transport," and so on. One particular bit (bit 52) is a **speed-scale-enable** flag.
- A **32-bit move-mode word**, the capability/mode state: walk vs swim vs fly, rooted, transport mode, and a master "movement is active" bit.

The effective-speed routine reads both and applies two gates in sequence (Certain):

```
GetEffectiveSpeed(mover):
    if not (mover.modeWord & USE_REAL_SPEED):   // mode-word gate
        return DEFAULT_SPEED_CONST               // a fixed fallback constant
    if mover.moveFlags & SPEED_SCALE_ENABLE:     // move-flags bit 52
        return mover.scaleFactor * mover.speed   // scaled
    else:
        return mover.speed                        // raw selected speed
```

`mover.speed` here is a single "currently selected speed magnitude" slot. The mover also holds a *table* of speeds (separate slots for walk, run, flight, and swim) and the client's own Lua speed getter reads exactly those four, confirming what they are. The selected-speed slot is filled from one of those table entries upstream, by the handlers that process a mode change (entering water, mounting, taking off). Which table slot gets chosen for which mode is `(Likely)`, not fully pinned. What *is* certain is the rest (Certain): the single selected-speed slot is what the integrator multiplies by `dt`, and the two gates above decide whether it is scaled or replaced by the fallback constant.

The same bit-52 scale gate is *inlined* into the integrator itself: the per-frame velocity build re-tests the speed-scale-enable flag and applies the scale multiplier only when it is set, the same logic as the standalone routine above (Certain). The move-flags bit genuinely changes the path the integrator takes, not just a value it reads.

### Input comes from native commands, not Lua

What flips those move-flags? Input. And here the movement path diverges sharply from the UI. A world movement key (forward, strafe, jump) is bound to a **native function-pointer command**, not to a Lua handler. Pressing it runs compiled client code that sets or clears a bit in the mover's move-flags; the per-frame integrator then does the rest.

This placement is deliberate and it has a consequence the rest of the book cares about: movement runs **outside the Lua taint model** entirely. The secure/taint machinery (see "The Guard Problem" and the protected-execution chapters) gates *UI action* execution, what an addon is allowed to trigger. Movement is not an addon-triggerable action; it is a native command on the hot path, with no taint tag anywhere on it. An addon cannot press your movement keys, and correspondingly the movement predictor never pays the taint tax.

One honest edge: the exact table that maps a key token to its native movement command is reached by computed base, so that table is an implementation detail beyond this discussion, but the key-to-setter edge itself is established (native command, sets a move-flag) (Certain). That does not affect the prediction story; the setter's *effect*, a move-flag bit changes, is what the integrator consumes (Certain).

### From flags to a message: the outbound selector

Predicting the position is half the job. The other half is telling the server. The client does this with the client movement-command family: the start-moving-forward command, the stop-moving command, the jump command, the set-facing command, the movement-heartbeat command, and roughly a hundred more covering every movement state.

Choosing *which* command to send is a pure function of which move-flag just changed. The selector is a chain of bit tests on the mover's 64-bit move-flags that tail-jumps to a matching per-command marshalling routine (Certain):

```
selectAndSend(mover):
    if forward-edge set:   -> marshal(start-moving-forward / stop-moving)
    if jump-bit set:       -> marshal(jump command)
    if turn-edge set:      -> marshal(set-facing / turn)
    ... one branch per movement state ...
```

This is "which movement message does my current flag state require," evaluated against the flags the input commands just set.

### Marshalling the movement status

Each per-command marshalling routine builds a **movement-status message struct** — the status block that is the payload of every movement message. Before packing, the message passes a gate: a per-command allow-mask check, plus a check that the mover is the *locally controlled player* (you don't send movement for units you don't drive). If allowed, a marshal driver snapshots live mover state into the status struct:

```
MovementStatus {
    guid        = mover's GUID            // packed, written first
    moveFlags   = mover.moveFlags         // the full 64-bit field
    moveTime    = clientTimestamp         // 32-bit, see timing below
    position    = mover.pos {x, y, z}     // the predicted position
    facing      = mover.orientation
    // then presence-gated sub-blocks: transport, fall, speed-change,
    // spline, inertia, advanced-fly
}
```

The position written into that struct is the *same predicted-position vector the integrator stores into*: the client sends the position it has been showing you, not a recomputed one. The move-flags are the full 64-bit field. The timestamp is a 32-bit `moveTime` whose source is specific and important (next section). After the fixed fields come presence-gated optional sub-blocks: if you are on a transport, a transport block is appended; if you are falling, a fall block with vertical velocity; if a speed change is in flight, a speed block (which reads the run-speed table slot); and so on.

The per-command serializer then writes the wire bytes in order: the command code, then the packed GUID, then the 64-bit flags, then the 32-bit time, then the three position floats, then facing, then the bit-packed presence sub-blocks. It writes them through the client's byte-stream primitives (the write-u32, write-u64, and write-string helpers) into a byte-stream buffer, the exact stream shape the rest of the outbound path already understands.

### Handing off to the network

From there, movement is just another outbound command. The filled byte-stream buffer goes to the same send machinery every outbound command uses: the send-command-to-socket routine encodes it and enqueues it, and it ultimately reaches the OS socket `send` call on the game connection (traced in "The Wire" and the send-drain research). The one computed-base step at the very end (dispatching through the message's serialize-slot) is the *same* mechanism the spellcast outbound path already characterizes ("Speculative Casts," and the shared message serialization in "Serialization in Reverse" / the-packet-dispatcher). It is not a new wall and it is not re-derived here; the command-to-serializer binding is pinned by the project's packet-vtable catalog. Movement reuses the wire; it does not reinvent it.

### Timing: when the packet goes out

There are two distinct timing questions, and the research separates them cleanly.

**The timestamp on the packet.** The `moveTime` field is a 32-bit millisecond value drawn from the client's **monotonic millisecond clock**, a counter that only ever increases, read through a per-context time accumulator. Two things about it matter for honesty (Certain):

- It is **raw local time**. The client never computes a server epoch and never offsets this value to server time. The only subtraction near the clock on this path is `now − lastProcessed`, which is local elapsed time (a frame-rate gate), not a server-skew correction.
- Because it is raw local time with no server anchor, *absolute staleness is unknowable from the client's side*. The client stamps "my clock says now"; what that means relative to the server's clock is a server-side concern we cannot see.

(This is a different clock from the one the collision integrator uses for `dt`, and different again from the general per-frame OS-timer cell the client exposes as its client-time getter. Movement's timestamp uses the higher-precision monotonic timer specifically.)

**When sends fire.** There are two legs, and they are gated differently:

*Event sends fire immediately on an input edge.* The moment a move-flag changes (you start moving, stop, jump, turn) the selector dispatches the matching movement command in the same scheduler pass, with no timer between the input and the send. There is no interval compare on this leg. Start/stop/jump/turn are edge-triggered and instant.

*Heartbeats are timer-gated while moving.* As long as the local player is in motion, the client also emits a periodic movement-heartbeat command to keep the server's picture fresh between edges. This is driven by a per-frame scheduler built around a **rolling deadline**, not a fixed interval. The proven shape:

```
scheduler step:
    now = monotonicMs()
    if now - lastProcessed < 4:          // 4 ms floor
        return                            // skip this pass entirely
    elapsed = min(now - lastTime, 250)    // 250 ms per-slice cap
    sendTime = curTime + elapsed
    ctx.stampedTime = sendTime
    if localPlayerControlled and movementActive
            and sendTime >= ctx.deadline: // reached the rolling deadline
        sendHeartbeat(mover, sendTime)
    advanceDeadline(by processed slice)
```

The hard bounds are a **4 ms floor** (the send pass runs at most about 250 times a second) and a **250 ms slice cap** (a single catch-up never processes more than a quarter-second of movement at once) (Certain). The heartbeat fires whenever the accumulated send-time crosses the rolling deadline, while the mover is the locally controlled player with movement active.

What there is *not*, in this build, is a literal "~500 ms heartbeat" constant (Certain). The long-standing folklore figure is simply not present. The steady-state period is an *emergent* property of the deadline scheduler, bounded at or below 250 ms per slice and at least 4 ms per pass, and the exact effective period is `(Unverified)` (a single named interval does not exist; the deadline is advanced by elapsed time, not reseeded to now-plus-a-constant). There is a move-*flag* label "Frequent Heartbeat" in a name table, but that is a flag name, not a tunable interval.

## Worked example: pressing "forward" and running in a straight line

Trace one keypress all the way to the wire:

1. **Input.** You press the forward key. Its bound **native command** runs and sets the forward bit in the mover's 64-bit move-flags. (No Lua, no taint check — this is native, off the hot path's secure machinery.)

2. **Prediction starts that frame.** On the next physics step, the integrator reads the effective speed: the mode word says "use a real speed," the speed-scale bit decides scaled-vs-raw, and the selected run-speed magnitude comes out as `v`. It multiplies `v` by the frame delta `dt` and adds it into the predicted position. You visibly start moving — immediately, with zero server involvement.

3. **The edge send.** In the same scheduler pass, the flag-to-command selector sees the forward edge and marshals the start-moving-forward command. The gate confirms you are the local player, the marshal driver snapshots the predicted position, the full move-flags, a monotonic-ms `moveTime`, and your facing into a movement-status message struct, and the serializer writes command code + GUID + flags + time + position + facing into a byte-stream buffer. It goes out through the standard send path. This happened with no timer delay.

4. **Heartbeats while you run.** As you hold forward, each frame the integrator keeps advancing the predicted position, and the deadline scheduler periodically emits the movement-heartbeat command carrying the current predicted position and a fresh timestamp, bounded by the 4 ms floor and 250 ms cap, firing each time the rolling deadline is crossed.

5. **You release the key.** The native command clears the forward bit; the selector sees the stop edge and immediately marshals the stop-moving command with the final predicted position. The integrator stops advancing. Heartbeats cease because movement is no longer active.

Throughout, every position the server ever hears is a position the client had already drawn.

## How it connects

Movement's outbound path is one spoke of a wheel. It **consumes** input (the native command dispatch described in "Input Events and the Frame They Hit" sets the move-flags this chapter integrates) and it **produces** outbound commands that ride the shared outbound machinery: the message serialization and byte-stream buffer of "Serialization in Reverse," the command-to-serializer dispatch of the-packet-dispatcher, and the socket drain of "The Wire." The timestamp story leans on the client's clock and scheduling machinery (see "Timers and Scheduling" and "Console Variables" for the jitter-smoothing console variables).

Within the latency-hiding arc ("Hiding the Round-Trip"), this chapter is the self-movement instance of the speculate-and-send pattern. Its siblings are "Speculative Casts" (the same speculate-then-reconcile shape for spells, and the chapter that owns the shared outbound send dispatch), the health-prediction chapter (predicted-vs-authoritative values on the unit), and "Smoothing Everyone Else," which is the *remote* counterpart: this chapter sends *your* position; that one receives and smooths *their* positions. The reconcile leg for your own movement (what happens when the server disagrees and snaps you back) also belongs with the smoothing/reconcile material rather than here.

For where the originating click becomes a command in the first place, "From Click to Command" owns that story; movement is the case where the "click" is a held key and the "command" is a stream of movement commands.

## What's open / the boundary

**The server is a black box.** This is the firmest boundary in the chapter, and it is a boundary of the subject, not a gap in the account. Everything above is the *client* side: what it predicts, stamps, and sends. What the server computes from these messages, how (or whether) it validates the predicted position, how it lag-compensates, and what it sends back as authority: none of that is part of the client and none of it is claimed. The reconcile leg (the client *applying* a server correction) exists as a tolerance-based snap idiom (Certain), but binding it to the decoded wire fields runs into the obfuscated unit code region and is covered, honestly and with its boundary, in the smoothing/reconcile sibling, not here.

**The timestamp is raw local time.** Restating it as a boundary: because the client never computes a server epoch, the absolute staleness of any `moveTime` it sends is unknowable from the client alone. It is monotonic and locally sourced (Certain); what it means on the server's timeline cannot be said.

**The heartbeat period is emergent, not a constant.** The 4 ms floor and 250 ms slice cap are established (Certain). The effective steady-state heartbeat interval is `(Unverified)` as a single number; it falls out of a rolling-deadline scheduler, and this build contains no "~500 ms heartbeat" constant. Any statement of a fixed heartbeat period would be folklore this build refutes.

**Two mechanism details are partially pinned.** The per-mode copy that selects *which* speed-table slot becomes the integrator's working speed (walk vs run vs swim vs fly) is certain in effect but its per-mode choice is `(Likely)`. The gravity/falling integration branch, a separate vertical-velocity path gated by the falling flag, has its flag present and cleared-on-land (Certain), but its exact integrate store is an implementation detail beyond this discussion. The horizontal ground-and-slide `pos += v*dt` store is certain (Certain); the falling path's specifics are `(Unverified)`.

**The final serialize-slot dispatch is a shared, known mechanism.** The one computed-base step at the end of the send (dispatching through the message's serialize slot) is the same reflection-based binding the cast outbound path already characterizes. It is referenced, not re-derived; the opcode-to-serializer mapping is already known, so it is not an open edge for this chapter.

## Design takeaway

Call the shape **authority-with-a-local-lie**: the client owns a *predicted* copy of state that it advances from local input on its own clock, renders immediately, and streams to the authority as intent, accepting that it may have to be corrected. Three things make it work cleanly here. The predicted value and the sent value are *the same object* (no divergence between what you see and what you send). Event sends are edge-triggered and instant, while the keep-alive is a cheap rolling-deadline heartbeat rather than a fixed tick: bounded, self-pacing, and frame-rate aware. And the whole predictor sits in native code *outside* the scripting and security model, because prediction is a hot, trusted, non-scriptable path. The same three choices (predict locally, send intent, reconcile later) recur in casts and in health; movement is just the instance where the state being predicted is a position and the clock is the frame.



# Smoothing Everyone Else


*Forty other players are moving on your screen, but the server only tells you about each of them a handful of times a second, and those messages arrive out of rhythm. This chapter follows one such message from the wire to a clean, converging motion on screen, and shows that the client renders every remote unit on its own small, self-tuned delay rather than a fixed one.*

## Why it exists

The part introduction *Hiding the Round-Trip* frames the arc's shared bargain — speculate locally, reconcile against server authority. This chapter is the one instance where there is nothing of your own to speculate. Here the client has no action of its own to predict; it is a spectator to everyone else's motion, and all it has to work with is what arrives.

What arrives is sparse and uneven. A remote unit's position is not streamed continuously; the server sends an occasional movement message: "this unit started running forward, here, at this time," "it jumped," "it turned to face this way," "follow this path." Between those messages there is silence. And the messages do not arrive on a clean metronome: network jitter means three updates the server sent 100 ms apart might land on the client 60 ms, then 140 ms apart. If the client wrote each incoming position straight onto the unit the instant it arrived, every remote player would teleport, snapping forward in uneven lurches that the jitter only makes worse.

So the problem has a sharp shape: **produce continuous, smooth, believable motion for dozens of units from a trickle of jittery, discrete position reports, without the client having any authority over where those units actually are.** The client is downstream of truth. It cannot correct the server; it can only present the server's story gracefully.

The client's answer is the chapter's spine and its payoff:

1. Every inbound movement message becomes a **timestamped event** dropped into a **per-unit, time-ordered queue**.
2. A **per-frame drain** releases an event only when its scheduled apply-time has arrived — so the queue is a **jitter buffer**, absorbing the unevenness of arrival in the *time* axis.
3. That apply-time is not `now` and it is not `now` minus some fixed constant. It is governed by an **adaptive, per-unit clock offset**: a sliding minimum of how far each unit's timestamps have been running ahead of the local clock, hard-clamped to a `[-500 ms, +200 ms]` window.
4. Once an event is released and applied, a per-frame **ease-out stepper** walks the *rendered* position smoothly toward the newly-authoritative target over the interval to the next event, converging exactly, with no snap on arrival.
5. Server-driven *paths* (taxi flights, scripted creatures, charges) ride a separate **arc-length spline follower**; jumps ride an **analytic parabola**. Both sit on the same machinery.

The key insight to carry through the whole chapter: **the "render in the past" that makes this work is timestamp-driven and adaptive per unit.** There is no compiled-in interpolation-delay constant. The client estimates, separately for each remote unit, how far that unit's clock appears to lead the local clock, and schedules each event around that estimate. Jitter is absorbed in *when* events play; the residual latency becomes a small, bounded render delay; and the motion the eye actually sees is a clean mathematical ease toward a known target. That is a very different and more honest design than "buffer everything by a fixed 200 ms."

One scope boundary belongs here, before any mechanism: **the server is a black box.** Everything in this chapter is what the client does with what it receives. The client holds exactly two things it can reason about, the millisecond value each event carries in its own record and its own local clock, and nothing else. How the server computes, predicts, or validates positions, and what those carried timestamps mean relative to real server or world time, is not part of the client and is not claimed here. We will mark that boundary again where it matters most.

## The mechanism

### One mover, many drivers

Before the queue, the structure it hangs off. The thing the client animates for a unit is its **movement component** (the research calls it the mover) reached from a resolved game object. (A remote unit is found the usual way, described in *The World Model*: the server names things by a 128-bit GUID, and the client resolves that GUID to a live object pointer through the client object manager, never following a stale one.)

There is exactly one mover per unit, and it is the *same* mover whether the unit is you or someone else. When it is your own character it is driven by local input and integration (the subject of *Predicting Your Own Movement*); when it is a remote unit it is driven by the server's event stream. Same struct, same fields, same code; only the input source differs. The mover carries a 64-bit move-flags word and a 32-bit move-mode word that together select *how* it moves (walking, swimming, flying, falling, on a transport, on a spline), and it holds the state for every mechanism below side by side: the queue head, the interpolation deltas, the spline progress, the jump physics. There is no separate "remote mover" layout; the behavior is chosen by those flag words and by the type of each event. This matters for trust in the rest of the chapter: the fields the remote path reads are proven to be the same mover the local path uses, not an unrelated struct that happens to share offsets.

### Step one: every update becomes a timestamped event

When a movement message arrives for a remote unit, a small family of per-command handlers takes it. Each handler resolves the unit by its GUID, then does one of two things. If the message describes state that applies *right now*, it is applied immediately. Otherwise, in the common case for smoothing, the handler **allocates a player-move event, stamps it with a timestamp, and inserts it into the unit's event list in timestamp order.**

That list is an intrusive, ordered, thread-safe linked list hanging off the mover (a thread-safe list of player-move events). "Ordered" is the important word: insertion is by timestamp, so the list is always a sorted timeline of pending moves for that one unit. Each event record carries, at minimum, its timestamp and a code identifying the kind of move (start forward, stop, strafe, change speed, turn to face, teleport, jump, spline, and so on, roughly a hundred distinct cases).

In pseudocode, the enqueue side is:

```
on_movement_message(msg):
    unit  = resolve_guid(msg.guid)        # via the client object manager
    mover = unit.movement

    if applies_now(msg):
        apply_state(mover, msg)           # immediate (e.g. a hard teleport)
    else:
        evt = alloc_event(timestamp = msg.timestamp, kind = msg.kind)
        copy_payload(evt, msg)            # launch velocity, facing, speed, etc.
        insert_by_timestamp(mover.event_list, evt)   # keep the list time-ordered
        mark_object_dirty(unit)           # schedule it for the frame update
```

Note what this is *not*: it is not "move the unit to msg.position." The message is parked as a future instruction, tagged with when it should take effect.

### Step two: the per-frame drain is the jitter buffer

Once per frame, the client walks each dirty unit's event list front to back and applies the events whose time has come. This drain is the keystone of the whole system, and its core is a single gate:

```
drain(mover, now):
    loop:
        evt = head(mover.event_list)
        if evt is None: break

        # THE JITTER-BUFFER GATE
        if now < evt.timestamp:
            break            # this event is still in the future — hold it, stop draining

        apply_event(mover, evt)           # commit the authoritative state (switch on move kind)
        setup_interpolation(mover, now)   # arm the per-frame ease toward the new target
        unlink_and_recycle(evt)
```

The gate `if now < evt.timestamp: break` does the entire job of a classic receive-side jitter buffer. Events are applied *strictly when their scheduled time arrives*, never the instant they were received. An event that landed early waits in the list; one that landed late is applied as soon as the drain next sees it is due. The unevenness of the network is thereby flattened into a smooth, in-order release of state changes. The tuning console variables for the early-apply and late-apply event bounds, whose own help text says they exist "to try and smooth out jitter (our own and other players)," bound exactly this timing adjustment.

Most move kinds, when applied, simply write their authoritative state onto the mover: a speed change writes the new speed; a strafe-start sets a flag bit; a teleport (a special hard-set case) writes position and facing directly. The interesting cases *schedule* rather than snap. A turn-to-face shows the client using its own queue to animate smoothly: it computes the angular delta to the target facing, divides by the unit's turn rate to get a completion time, and if the turn cannot finish within this frame it allocates *another* event timestamped at the completion moment and inserts it, scheduling the finish of the turn through the same queue. The queue is thus not only a jitter buffer for incoming messages but the client's own scheduler for in-progress motion.

Every applied event, whatever its move kind, falls through a shared commit tail: it propagates the new position into the world's spatial index (so lookups and nearest-neighbour queries see the unit's new place), fires the mover's **observer callback** (the per-unit notify hook that the render transform, nameplate placement, and camera follow hang off) and then arms interpolation toward the new target. That observer is the join to the rest of the client: *The World Model* owns the object manager that mediates it, and the visual followers downstream turn "the mover's position changed" into "the model is drawn somewhere new."

### Step three: the adaptive per-unit delay — the real answer to "render when?"

Here is the subtle part, and the chapter's payoff. What is `now` in that gate, and when exactly is an event deemed "due"?

First, `now` is **the OS monotonic millisecond clock**: a hardware-counter-derived timer, scaled to milliseconds, forced never to run backwards, snapshotted once per frame and sub-stepped across it. It is deliberately *not* the frame counter. (The frame counter drives the spline follower and the local integrator, as we will see; the queue and its timing offset run on the millisecond clock. Keeping these two clocks distinct is a real design decision, not an accident.)

Second, and this is the insight, the apply-time is **not** `evt.timestamp`, and it is **not** `now` minus a fixed constant. There is no compiled-in render-delay `K` anywhere on this path; the client does not render at "newest event minus 200 ms." Instead, for each unit it keeps a **continuously adapted clock offset**, and an event becomes renderable when the local clock reaches `evt.timestamp + offset`.

The offset is computed like a textbook de-jitter estimator. On each applied movement block the client takes the difference `(evt.timestamp − local_clock)` — how far this event's own stamp leads the local clock — and pushes it into a small per-unit ring buffer of the last 32 such samples, then returns the **running minimum** over that ring. The logic is the classic one: jitter can only ever *delay* a message, never speed it up, so the lowest observed `(timestamp − clock)` delta is the best-case, jitter-free estimate of this unit's clock-vs-local relationship. The minimum filters the jitter out; the noisy, late samples are discarded by construction.

That sliding-minimum estimate is then hard-clamped to a baked window of **`[-500 ms, +200 ms]`**: the only delay constants in the entire path, and they bound an *adaptive* quantity rather than being the delay themselves. Putting it together:

```
# per-remote-unit, recomputed on each applied movement block
sample   = evt.timestamp - local_clock
ring.push(sample)                              # 32-entry per-unit ring
offset   = clamp(min(ring), -500ms, +200ms)    # sliding-minimum de-jitter, clamped

applyTime        = max(evt.timestamp, now) + offset   # never schedule into the past
renderable(evt)  = (now >= applyTime)
```

Two further wrinkles show the design's care. An event whose own timestamp is already older than the clock is first pulled up to the clock (the `max(evt.timestamp, now)` above), treated as "arrived now," never scheduled in the past. And a per-unit reset path exists: if a unit's sequence numbers jump wildly (the research gate is a sequence delta over ten thousand), the client re-baselines that unit's offset state from scratch rather than trust a stale estimate, a fresh start, not a load of any stored constant.

The consequence is the headline: **each remote unit is rendered on its own small, self-tuned delay.** A unit on a clean connection effectively plays near-live; a unit whose stream is jittery gets a little more hold, up to the +200 ms ceiling, enough to let the buffer absorb the unevenness. The offset can even go negative, down to −500 ms, meaning the client may treat a late-stamped event as already due and render slightly ahead of it. Forty units can each have forty different offsets. There is no single interpolation-delay knob because the design never needed one.

The whole path reads as a single timeline, bursty and uneven going in, steady and smooth coming out; the diagram below traces one remote unit's updates from the jittery wire, through the per-unit queue and the self-tuned apply-time gate, to the converging ease-out the eye actually sees.

```mermaid
flowchart LR
    subgraph IN["Bursty in: uneven arrivals"]
        A1["update @ 60 ms gap"]
        A2["update @ 140 ms gap"]
        A3["update @ 90 ms gap"]
    end

    Q["Per-unit time-ordered queue<br/>(each update stamped, inserted by timestamp)"]

    subgraph OFF["Self-tuned apply-time offset"]
        S["sample = timestamp minus local clock"]
        R["push into 32-sample ring<br/>take running minimum"]
        C["clamp to window<br/>[-500 ms, +200 ms]"]
    end

    G{"Gate: is local clock at<br/>max(timestamp, now) plus offset?"}
    HOLD["Hold in queue<br/>(still in the future)"]
    REL["Release on schedule<br/>(steady cadence out)"]
    EASE["Ease-out toward target<br/>frac to 0: converge exactly, no snap"]
    OUT["Smooth out: rendered motion"]

    A1 --> Q
    A2 --> Q
    A3 --> Q
    Q --> S --> R --> C
    C --> G
    Q --> G
    G -->|"not yet due"| HOLD
    HOLD -.->|"re-checked next frame"| G
    G -->|"due"| REL
    REL --> EASE --> OUT
```


Here the scope boundary must be restated plainly. Everything just described is the **client's own clock-and-timestamp arithmetic**, and it is certain (Certain): which clock `now` is, how the per-unit offset is formed as a 32-sample sliding minimum, the `[-500, +200]` clamp, the `max(evt.timestamp, now) + offset` apply-time, the renderable test. What is **not** known, and not claimed, is how `evt.timestamp` relates to real server or world time, what the true network latency is, or whether the offset equals the real clock skew or merely the lowest-jitter transport sample. The client never forms "true server time" or "staleness versus reality"; the server is simply not part of it. The model lives entirely in the client's local clock space.

### Step four: once released, the motion is a converging ease-out

Releasing an event from the buffer is only half the story, the half that decides *what* the unit's new authoritative pose is. The other half is how the *rendered* position travels from where the unit is drawn now to that new pose, smoothly, over the interval until the next event.

When the drain applies an event, its commit tail arms the interpolation. The arming routine reads the just-applied authoritative target, computes the **vector from the current rendered position to that target** (a per-axis delta) along with the matching facing and pitch deltas, and records the **time budget** remaining to reach it: the difference between the target's timestamp and `now`. It stores these on the mover and sets flags marking which of position / yaw / pitch actually differ (beyond a tiny epsilon). The mover now holds a clean little interpolation job: *here is the delta to the target, here is the milliseconds budget, go*.

What is stored proves this is **interpolation toward a known endpoint**, not free dead-reckoning. A dead-reckoner caches a velocity and a start time and extrapolates blindly forward along the last-known heading; this caches a *destination* and a *time budget*. The client moves toward where the server said the unit will be, over the time it has to get there, not blindly onward along the last velocity. If the next event never came, this motion would finish at the target and stop rather than drift off into a wall.

The per-frame stepper that consumes this job is established (Certain), and it is not a plain linear lerp. Each frame it recomputes a fraction and eases:

```
# per frame, per interpolating remote unit
remaining = target.timestamp - now          # ms still to go
if remaining < 0: bail                       # past the target — stop producing a pose
frac      = remaining / budget               # fraction STILL TO GO, in [0, 1]

# per position axis (and analogously for yaw / pitch):
#   delta  = target - oldPos   (cached at arming time)
#   L      = target - frac*delta       # the ideal straight-line point for this frac
outPos    = L * (1 - frac)  +  frac * prevPos
```

Two things make this an **ease-out toward a moving target** rather than a constant-velocity slide. First, `frac` is the fraction *still remaining*, so `1 - frac` is the fraction *elapsed*: the weight on the ideal interpolation point grows as the budget runs down. Second, `prevPos`, the previous frame's rendered position, feeds back into each frame's result. That feedback is what turns the formula into a damped, exponential-style follow: the rendered position is pulled toward the ideal line but also held partway back toward where it already was, so it accelerates in and settles out rather than marching at a fixed rate.

The endpoints are the proof that it behaves. As the budget elapses, `frac → 0`, the feedback term vanishes, and `outPos → target`: it **converges exactly on the authoritative position, with no snap**. At the instant an event is freshly applied, `frac → 1` and `outPos → prevPos`, meaning the motion begins from exactly where the unit was already drawn, again **with no snap on arrival**. The join between one event's motion and the next is seamless at both ends. Facing and pitch ride the same `frac` / `(1 - frac)` structure through angle-normalisation helpers, so the unit turns and looks around with the same ease.

The stepper writes its result into caller-provided scratch, and the caller commits it: facing goes onto the mover, and the position is routed through the same world-spatial-propagate the drain's commit tail uses. (A note on provenance: this stepper is a *dedicated* ease-out routine, distinct from the local player's `pos += velocity * dt` integrator (Certain); the remote path does not reuse the local integrator's store. The two paths share the world-propagate step and the mover, but the remote arithmetic is its own.)

One guard completes the picture and reveals the design's priorities. Before committing each frame's eased position, the stepper measures the squared distance between the newly-computed position and the currently-committed one, and compares it against a cap scaled by how many frames it is stepping. If a single step would exceed that radius (the target is implausibly far from where the unit is drawn) the stepper does **not** commit it. It **abandons position interpolation** (clears the interp flag) and lets the next authoritative event reset things, rather than smearing the unit across the screen in a long teleport-slide. The client would rather drop the smoothing for a beat and snap than show a visibly wrong glide. This is the same philosophy the design essay *Snap, Don't Slide* draws out: corrections live in space as crisp applies, smoothing lives in time, and when the two conflict, space wins.

Termination falls out naturally. There is no "am I done" flag to clear in the stepper itself: when `now` passes the target timestamp the guard bails and the stepper stops producing a pose, by which point `frac` has already driven the rendered position onto the target. Pulling the next queued event is driven entirely by the drain re-arming interpolation, exactly as steps two and four describe. The stepper is a pure consumer; the drain is the conductor.

### Step five: server paths are splines, jumps are parabolas

Two kinds of motion do not fit the ease-to-target model, and the client handles each with a purpose-built driver, both living on the same mover, selected by the move-flag word.

When the server wants a unit to follow a **defined path** (a taxi flight, a scripted creature patrol, a charge, a knockback trajectory) it sends a spline-move message carrying a list of points. The client decodes this into a move-spline and, at ingest, builds an **arc-length table**: it walks the key points accumulating the Euclidean distance between successive ones, producing a table of `{time, cumulative-distance}` pairs scaled by the path's duration and base speed. This is the standard way to parameterise a spline so a unit moves along it at a controlled speed regardless of how the control points are spaced. Each frame, the follower advances a progress accumulator through that table by the frame's delta and samples the interpolated position onto the mover:

```
# per frame, per spline-following unit  (frame-clock driven)
dt_seconds = frame_delta_ms * 0.001
advance_progress(spline, dt_seconds)      # step through the {time,distance} arc-length table
sample_position(spline) -> mover.position # write the interpolated point
```

Two details matter. The spline follower is driven by the **frame counter**, not the millisecond queue clock: it advances once per rendered frame, the same clock the local integrator uses, with the frame's delta pre-accumulated and consumed. And it is `progress += dt` through an arc-length table, genuine path following, not a velocity extrapolation and not a blend-to-target. Spline is treated as core movement, not a bolt-on: the engine registers a spline-optimization console variable alongside the rest of the movement machinery.

Jumps and falls take the third driver: an **analytic parabola.** From a jump's start time, launch velocity, and gravity, the client computes the vertical offset at the current elapsed time directly, integrating launch velocity under gravity with a terminal-velocity clamp. This is physics extrapolation, distinct from both the spline table and the ease-to-target: the arc is computed from first principles, not followed from a table or chased toward an endpoint. It is what a remote unit's vertical motion does while airborne.

All three (ease-to-target, spline-follow, parabola) coexist on one mover, their state fields sitting side by side, and the active one is chosen by the move-flag bits and the per-event move kind. That unification is the quiet elegance of the design: one movement engine, three motion models, one event queue feeding all of it.

## Worked example: a remote player starts running

Trace a single message for another player, Alcyone, who begins running forward while you watch.

1. **On the wire.** A movement message for Alcyone arrives at the socket and is decoded (the socket seam is *The Wire*; the general machinery that carries decoded facts to subscribers is *The Event System*). It carries Alcyone's GUID, a timestamp, the move kind for "start forward," a position, a facing, and a speed.

2. **Resolve and enqueue.** The movement handler resolves Alcyone's GUID through the client object manager to her live object, reaches her mover, and (because this is motion to be smoothed, not an instant teleport) allocates a player-move event, stamps it with the message's timestamp, copies the payload in, and inserts it into Alcyone's event list in timestamp order. Her object is marked dirty for the frame update.

3. **Set the schedule.** As the event is applied, the de-jitter engine pushes `(evt.timestamp − local_clock)` into Alcyone's 32-sample ring and takes the running minimum, clamps it to `[-500, +200] ms`, and sets her apply-time to `max(evt.timestamp, now) + offset`. Suppose her connection has been steady: her offset settles small, so her events play nearly live; a jitterier connection would earn more hold, up to the ceiling.

4. **Drain when due.** On the frame where the OS millisecond clock reaches that apply-time, the drain releases the event, applies "start forward" to Alcyone's mover (sets her move-flags, writes the authoritative position and speed), propagates her new position into the spatial index, and fires her observer so the renderer, her nameplate, and any camera logic learn she moved.

5. **Arm the ease.** The commit tail computes the delta from where Alcyone is *drawn* to the newly-authoritative position, records the time budget to the next scheduled target, and arms interpolation.

6. **Ease each frame.** Over the following frames the dedicated stepper recomputes `frac = remaining / budget` and writes `outPos = (target − frac·delta)·(1 − frac) + frac·prevPos` into scratch; the caller commits it through the world-propagate. Alcyone accelerates smoothly out of her old position and converges exactly onto the authoritative one as the budget expires: no lurch at the start, no snap at the end.

7. **The next message.** When Alcyone's next update arrives (she keeps running, or turns, or stops), it enters the queue the same way, and when the drain releases it the stepper re-arms toward the new target from wherever Alcyone is currently drawn. The hand-off is seamless because `frac → 1` means the new motion begins from the current rendered position.

If instead Alcyone had boarded a taxi, step 2's message would be a spline-move; her mover would gain an arc-length table and the frame-clock spline follower would carry her along the flight path. If she jumped, the parabola solver would arc her vertically. The queue and the adaptive delay stay the same underneath; only the motion model on top changes.

## How it connects

This chapter is one leg of the *Hiding the Round-Trip* arc. Its sibling, *Predicting Your Own Movement*, runs the *same mover* for your own character, but driven by local input and a `pos += velocity * dt` integrator rather than by the server's event stream. The two are the two input sources of one movement engine, which is why the jitter console variables speak of smoothing "our own and other players" in the same breath. The design essay *Snap, Don't Slide* generalises the policy this chapter demonstrates: corrections are hard sets in space, smoothing is de-jitter in time, and the deviation clamp's "abandon rather than slide" choice is that philosophy made literal. *Hiding the Round-Trip: Speculative Casts* is the third instance of the arc's shared shape (speculate, send, reconcile) applied to spell casts instead of motion.

Upstream, this chapter is fed by *The Wire* (the socket seam where a movement message becomes bytes the client can read) and relies on *The World Model* (the GUID-to-object resolution that finds the remote unit, and the object manager that mediates the per-unit observer callback). The event queue itself is a thread-safe intrusive list, the ordered linked-list primitive covered among the project's container chapters. Downstream, the observer callback is where this subsystem hands off to rendering, nameplates, and camera follow: the mover announces "I moved," and everything that draws the world listens.

## What's open / the boundary

Three gaps bound the account, and none of them change the mechanism as described.

- **The server side is out of scope by nature.** This is the firm boundary, not a loose end — a boundary of the subject. Everything above is the client's own clock-and-timestamp arithmetic (Certain). How the event timestamps relate to real server or world time, the true network latency, and absolute staleness-versus-reality are **unknowable from the client**: the client never computes them, and the server is not part of it. A reader should not assume this chapter describes how the server thinks; it describes only what the client does with what the server sends.

- **The wire-to-struct binding is reflection-walled, the one honest `(Unverified)` in the mechanism.** That each inbound movement message is decoded into an event and copied onto the mover is certain (Certain); the client's movement message schema types are reached through a computed-base reflection serializer, so binding a *specific decoded wire field* to its exact struct destination is an implementation detail beyond this discussion. The shape of the flow is certain; the last field-level link in the decode is `(Unverified)`.

- **The final spline write-back tail is partly obfuscated.** The spline sampler feeds the sampled position and facing onto the mover (Certain), but the very last store sits in an obfuscated region and is an implementation detail beyond this discussion. The mechanism (arc-length table, per-frame progress, sample) is certain; only the terminal write is left to the reader.

A minor, non-load-bearing note for completeness: there are two observed accessor paths from a resolved object to its mover component. Whether these reflect two sub-layouts or two dereference chains to the same component is `(Unverified)`; it does not affect anything in this chapter, since the stepper receives the mover as a plain pointer from the frame tick, and the field set is identical either way (Certain).



# Snap, Don't Slide


*When the server tells the client that its avatar is somewhere other than where the client drew it, the client does not slide the avatar over to the right spot. It snaps, instantly, with no spatial easing, and spends all of its smoothing effort on a different axis entirely: the clock.*

## The one idea this chapter exists for

Everything else in the movement arc is mechanism: how the client integrates your own position between frames, how it packs that into a packet, how it eases other players along toward where the server last said they were going. This chapter is a single design decision, and it earns its own section because it runs exactly counter to the intuition most engineers bring to latency hiding, and because, once you see it, you find the same move in half the client's other subsystems.

The decision is this. A correction has two things it could smooth: *where* the avatar is (its coordinates in space) and *when* an update is treated as having happened (its place in time). The naive answer smooths space. This client smooths time. Position corrections it applies as a hard set, a snap. The smoothing budget goes entirely into de-jittering the arrival timeline of movement messages, so that the crisp applies land in a smooth sequence rather than in a stuttering one.

Snap the coordinates. Smooth the clock.

## The naive expectation: slide the avatar over

Put yourself in the obvious design seat. The client has been predicting your movement locally: pressing forward integrates `pos += velocity * dt` every frame, so the avatar is always drawn at the client's best guess of where you are. (That local predictor is the subject of "Predicting Your Own Movement.") Then an authoritative update arrives and says: actually, you are *here*, slightly to the left of where you drew yourself.

The guess was wrong by a little. What do you do with the error?

The intuition almost everyone reaches for first is: ease it out. Don't teleport the avatar; that would look like a jerk, a visible pop. Instead, over the next few frames, blend the drawn position from the wrong spot toward the corrected spot, something like:

```
# the tempting approach the client does NOT use
every frame:
    pos = pos + (authoritative - pos) * k     # k small, e.g. 0.2
```

This feels right. It is smooth. It never pops. It is also what a lot of real systems do, and it is the approach this client deliberately does not take on the correction path. There is no `pos += (target - pos) * k` and no time-remaining decay toward the authoritative position anywhere in the reconcile path (Certain). The correction is a snap.

## What it actually does: hard-set the pose, de-jitter the timeline

The proven behavior splits cleanly into two halves.

**Half one, the apply is a hard set.** When an authoritative movement block is reconciled onto your avatar's mover, the decoded wire fields are copied straight onto it. Every write is a plain store of the form `field = incoming`. Flags, speeds, fall state, position, the orientation scalar: each is overwritten outright. There is no weighted term, no `dt` factor, no second store that eases the value over subsequent frames. The facing/orientation scalar is guarded by a comparison, but the guard is a *change-detector*, not a convergence threshold: the epsilon it tests against is vanishingly small (on the order of a ten-millionth), so its only job is "did this value change at all; if so, overwrite it." It is the opposite of a time-decay toward a target.

```
reconcile(mover, incoming):
    if timeGate(mover, incoming.timestamp) is not reached:
        return                     # hold — not yet (see half two)
    mover.flags    = incoming.flags
    mover.speed    = incoming.speed
    mover.position = incoming.position        # hard set, no blend
    if abs(incoming.facing - mover.facing) > tiny_epsilon:
        mover.facing = incoming.facing        # change-detect, then snap
    recompute(mover); notifyWorld(mover); fireObservers(mover)
```

**Half two, the smoothing is all in the time domain.** So where does smoothness come from, if the pose is snapped? From controlling *when* each snap is allowed to happen. Every applied movement message carries a timestamp, and before an event is applied the client runs it through a per-mover timing engine: the subsystem the early-apply and late-apply event-bound console variables name, whose own help text says it "adjusts the timing on movement messages to try and smooth out jitter." That engine derives a per-mover apply-time from a jitter-corrected latency estimate, clamped to a baked window of roughly −500 to +200 milliseconds, and an event becomes renderable only when the local clock reaches that apply-time. The full walk of that estimator (the sliding-minimum over a per-mover ring of samples, and the clamp that bounds it) belongs to its owner, *Smoothing Everyone Else*, which runs the same de-jitter buffer for remote units; here the only thing that matters is that the clamp bounds a quantity in *time*, never a blend weight in space.

So the client does not ease your avatar across space. It de-jitters the *schedule* on which authoritative poses are stamped down, then stamps each one crisply. The felt smoothness comes from the applies arriving on a steady, jitter-corrected cadence, not from any motion being interpolated through the correction.

## Why that is the right call

It looks backwards, so here is plainly why it is not.

**Easing position through space trades accuracy for the illusion of smoothness, and loses both when the guess is wrong.** If the client spends several frames sliding the avatar from its wrong guess toward the corrected spot, then for those frames it is knowingly drawing the avatar somewhere that is neither the old guess nor the new truth. If corrections are rare and small, that is a minor, invisible fudge. But corrections are not always small. When the local prediction diverges hard — you ran into something the server knew about, you were rooted, you were knocked back — the "slide" has a long way to travel, and the eye reads a long slide as exactly the thing it was meant to hide: lag. The avatar drifts, floaty and non-committal, toward a destination it should already be at. Worse, if another correction arrives mid-slide, the easing target moves again, and the avatar chases a receding goal. That compounding chase is what rubber-banding *is*.

**A snap is honest and immediate.** The avatar is always drawn at the latest authoritative pose the moment it is accepted. There is no interval during which the client is showing a position it knows is stale. Motion stays responsive because the controls keep driving the local predictor forward from the corrected truth, not from a halfway-smoothed fiction.

**The real enemy was never the snap; it was the jitter.** The thing that actually makes snapped corrections feel bad is not that they are instantaneous; it is that they arrive *irregularly*. A pose snapped onto the avatar at a jittery, bursty cadence reads as stutter even if each individual snap is correct. Fix the cadence and the snaps disappear into smooth motion. That is precisely where the client spends its effort: it cannot make the network deliver messages evenly, so it reconstructs an even timeline on the receiving side (the sliding-minimum estimate plus the bounded window) and lets the crisp applies ride that reconstructed clock. Smooth the clock, and the coordinates take care of themselves.

Stated as a trade: positional easing buys per-frame visual softness at the cost of drawing-known-wrong-positions and rubber-banding under large error; timeline de-jitter buys schedule regularity at the cost of a bounded latency window (up to a couple hundred milliseconds of hold), while keeping every drawn pose authoritative and current. For a system where correctness of position matters and large corrections do happen, the second trade is the better one.

## Keeping snap and ease straight: which path is which

This is the one place the idea is easy to garble, so the line is worth drawing sharply. The movement system does interpolate, just not here.

- **The correction / authoritative-set path**, this chapter's subject, is a **snap**. When the server's authority lands on a mover, the pose is hard-set.
- **The remote-display path** — how *other* players and creatures are drawn moving between the sparse updates the server sends for them — is an **ease-out**. That path, owned by "Smoothing Everyone Else," computes a vector to the next authoritative target and a time budget, then eases toward it each frame with a damped, frac-weighted step: `outPos = (target − frac·Δ)·(1 − frac) + frac·prevPos`, where `frac` is the fraction of the budget still remaining. That is genuine smooth motion *forward*, toward where the server said the unit is heading.

The two are not in tension, because they answer different questions. The ease-out moves a remote unit *forward* along its predicted path between updates; it is interpolating toward a future target you have been told about. The snap resets a pose to *truth* when authority arrives; it is correcting an error, not animating progress. And the crucial shared piece sits underneath both: the **time-domain de-jitter**, the sliding-minimum estimate and the −500/+200 ms window, is the common mechanism. It governs *when* events apply on both paths. Snap-versus-ease is about which path you are on; smoothing-the-clock is what both paths do with their timing. The inversion the chapter is about is narrow and exact: *corrections* snap in space while the system smooths in time. It is not the claim that nothing ever interpolates.

## How it connects

This chapter is the payoff of the movement arc. It reconciles what the local predictor produces with what the server decides.

- **"Predicting Your Own Movement"** is the thing being reconciled. The local integrator draws your avatar at a guess every frame; this chapter is what happens when that guess has to meet the server's authority: the guess is overwritten, not nudged.
- **"Smoothing Everyone Else"** is the ease-out contrast above, and the owner of the shared de-jitter buffer. Read together, the two chapters show the same movement engine running two timing policies on one timeline.
- **The round-trip prediction architecture** (the chapter on hiding the round trip) is the larger pattern this is one instance of: speculate locally, send, reconcile against server authority. This chapter is the movement system's reconcile policy, and its policy is *snap*.

There is a near-perfect parallel worth naming, because it shows this is a house style rather than a one-off. Health prediction does the same thing with a different field. The authoritative health value, when it arrives, is **set, not eased**: the same hard store, no blend (Certain). This isn't a loose analogy: there is no client-side value-store that mixes the authoritative health into the drawn one at all. The client splits its read into a *predicted* health field and an *authoritative* one, and the authoritative field is written only by the server's object-update path; there is simply no code that slides one toward the other. The value snaps because nothing was ever built to make it slide. And then the *user interface*, not the simulation, is what glides: a health bar runs a per-frame frame-delta lerp (easing a quarter of the gap per frame) so that even a hard snap in the underlying value renders as a smooth sweep of the bar. The division of labor is identical to movement's: snap the truth in the data model, smooth the presentation separately. Movement smooths its presentation in the time domain (the apply cadence); health smooths its presentation in the display layer (the bar lerp). Same spirit, same split.

## What's open / the boundary

Two limits bound what this chapter claims.

**This is the client's correction policy, and only that.** The server is a black box. Everything here is the client's own arithmetic in its own clock-and-timestamp space: which local clock it uses, how it nudges the per-mover timing baseline, the millisecond constants that bound it. The client never forms or stores "true server time" or any measure of staleness-against-reality; it has only the timestamp each message carries and its own local clock. How those timestamps relate to actual world time, what the true latency is, whether the sliding-minimum offset equals the real clock skew or merely the lowest-jitter transport sample: none of that is knowable from the client, and none of it is claimed. The boundary is drawn deliberately at the client's edge — a boundary of the subject, not a gap in the account.

**Within that scope, the snap-versus-smooth question is fully settled (Certain).** The hard-set apply (plain `field = incoming` stores plus a change-detect epsilon) and the time-domain de-jitter (the thirty-two-sample sliding minimum and the baked −500/+200 ms clamp) are both established. There is no open edge for the policy itself. The only item left to the reader, whether the live console-variable value cell is read versus the baked literal, does not change the answer, because both are time bounds, not positional blend weights. The avatar snaps in space; the smoothing is in time.

## Design takeaway

The transferable pattern is bigger than movement, and bigger than this game. When a predicted value has to be reconciled against an authoritative one, you have two axes to smooth, the *value* and the *time at which updates apply*, and the instinct to smooth the value is often wrong. Smoothing the value means deliberately displaying something you know is incorrect for a while, and it degrades exactly when corrections are largest. Smoothing the arrival timeline keeps every displayed value correct and current, and attacks the real source of perceived roughness, which is usually irregular arrival rather than the size of any single step.

Snap the truth; smooth the presentation; and prefer to smooth it in time, not in the quantity itself. The client makes this choice in movement (snap the pose, de-jitter the clock) and in health (snap the value, lerp the bar), from the same instinct. It is a good default well beyond a game: when in doubt, correct crisply and spend your smoothing budget on *when*, not *where*.



---

# Part X — Reading the World Back

*Synthesis: user-facing surfaces that combine the object model, standing data, events, and prediction.*



# Reading the World: Turning Live Objects Into On-Screen Awareness


*A health bar over a creature, a glowing ring under their target, a damage number floating up, a scrolling combat log: four surfaces that all answer the same question. How does the client make live world state visible? This chapter is the four answers, and why they are four and not one.*

## Why one chapter

The update-packet chapter ended where this one begins. The server streams changes into the world model; the client applies them, GUID by GUID, into live objects it can resolve on demand. But an object full of correct fields is invisible until something *surfaces* it. The player does not read the attribute map; they read a nameplate, a target ring, a floating number, a scrolling log line. Each of those is a different projection of the same underlying world model onto the screen.

The tempting design is one "world HUD" subsystem that owns all of it. The client does not do that, and the reason it does not is instructive: these four surfaces have genuinely different *access patterns*, and the right container for live state follows the access pattern, not the subject matter. State the shared skeleton once, because all four share it:

> Live object state (in the world model) → **resolved by GUID on demand** → held in some container chosen for its access pattern → filtered or pooled → handed to a UI surface. When state changes, the engine **fires an event identified by a 64-bit hash**, and the UI (usually Lua) re-reads.

Two pieces of that skeleton are the same mechanisms the earlier chapters established, reused wholesale:

- **GUID resolve on demand.** None of these four subsystems caches a raw object pointer and trusts it. They each hold a 128-bit GUID and, when they need the live object, hand it to the world-model lookup: the client object manager's find-by-GUID and checked-handle-resolve calls the world-model chapter described. The GUID is the durable key; the pointer is a transient result. This is what makes the surfaces robust to objects entering and leaving view: a stale GUID simply fails to resolve, and the subsystem treats "no longer resolves" as "gone."
- **Events fire by hashed id.** When a target changes or a nameplate appears, the engine does not call the UI directly. It fires a UI event whose identity is a 64-bit hash of the event name (the target-changed event resolves to a large hashed identifier, not a small enum index) routed through the taint-aware dispatcher the event-system chapter covered. The UI listens for the hash and re-reads.

What *differs* across the four, and the only thing each section below needs to teach, is the container:

- **Nameplates** need to create and destroy a surface as units stream in and out of view, many at once, bounded in count. Container: a **pooled slot-map** keyed by GUID, with node recycling.
- **Targeting** needs at most a handful of distinguished units — current target, focus, mouseover — held durably and queried constantly. Container: a **small fixed set of GUID handles** in a global state block.
- **Combat text** needs short-lived visual effects that spawn, follow a unit, and expire. Container: a **spawn-and-expire effect pool**, keyed by a monotonic sequence, expiring on unit lifetime rather than a timer.
- **Combat log** needs a high-rate stream of events, each read back once or replayed later. Container: a **freelist-backed record pool plus a retained history array**, feeding Lua one "current event" at a time.

Four containers, one pattern. The rest is detail.

## Nameplates: a pooled slot-map keyed by GUID

A nameplate is a frame (a UI object derived from the base UI frame) that hovers over a unit and shows its name and health. Churn is the problem here: in a busy fight dozens of units enter and leave visible range every second, and each needs a plate created, tracked, and torn down. Allocating a fresh frame object per unit and freeing it on exit would churn the heap continuously, so the client reaches for a bounded pool with GUID-keyed lookup.

The association is an **open hash map from GUID to plate**. The key is the 128-bit GUID; the hash is the MurmurHash3 64-bit finalizer (the `fmix64` avalanche — two large odd multiplies with a shift-xor between them) folded over the GUID's two halves, masked against a power-of-two bucket count. Each bucket is a chain of nodes, and a node is small and fixed:

```
node = { next, guid_lo, guid_hi, plate_record_ptr }   // 32 bytes
```

Crucially, **the map never allocates a frame.** The node itself comes from a per-class pool allocator (fixed 32-byte blocks); the value it points at, the *plate record*, is owned by the manager and drawn from a bounded set. There is a hard cap: the active-plate count is capped at 150 in instances and 40 in the open world (Certain), and a fixed 154-entry slot array backs the records, each record carrying a small index (0–149) into that array. A plate is therefore keyed two ways at once: by GUID in the hash map, and by a small integer slot in the fixed array. That dual keying is the whole trick. The GUID map answers "is there a plate for this unit?" in close to constant time, and the slot array bounds the memory so the pool can recycle rather than grow.

Nothing in this cluster is driven by Lua. The lifecycle is driven **per frame by a native unit-visual update driver**, which decides for each unit whether it should have a plate (a predicate call) and compares that against the unit's prior shown-state:

```
per_frame, for each candidate unit:
    want_plate = should_unit_have_plate(unit)       // includes a squared-distance test
    if want_plate and not had_plate:                 // OFF -> ON
        record = find_or_insert(guid)                // hashes guid, allocates a 32-byte node from the pool
        attach_frame(record)                         // hooks up the base-UI-frame child
        fire(nameplate_added_event)                  // event OUT to Lua, a result of the create
    elif had_plate and not want_plate:               // ON -> OFF
        remove(guid)                                  // recycle, below
```

The polarity is easy to get backwards, so state it plainly: the nameplate-added event is an event the engine **fires outward to Lua as the result of a create**, not a command that triggers one. The create is the native driver's decision; the Lua UI reacts by parenting its visual nameplate to the base frame the manager hands back. That squared-distance test, comparing the unit's offset against the `MaxNameplateDistance` setting, lives in the same per-frame driver method, so distance culling and add/remove are one pass.

Tracking an existing plate is where the GUID-resolve-on-demand pattern shows its teeth. A separate reconcile pass walks every live plate each tick and does **a full GUID re-lookup through the world model every single pass**: it does not cache the object pointer and trust it between frames, and it keeps no generation counter. The durable keys on a plate are the GUID (in the map node) and the unit token string (`"nameplateN"`). The reconcile logic is simply:

```
reconcile pass, for each plate:
    unit = find_object_by_guid(plate.guid)           // re-resolve, every pass
    if unit still resolves:
        mark_visited(plate); refresh(plate)           // keep-alive
    else:
        unlink node; free node back to pool; count--   // stale plate pruned
```

So a plate dies two ways, both landing on the same recycle path: an explicit OFF→ON→OFF from the driver, or a silent prune when the unit's GUID stops resolving. Recycling is the mirror image of create and the payoff of the pool design. The node is freed back to the same 32-byte pool it was allocated from (allocation and free share a pool tag) (Certain). The *record* is not heap-freed at all; it is reset and returned to the bounded set, its slot index stamped back to a "free" sentinel, its unit linkage cleared, its removing flag reset, ready to be handed to the next unit that walks into view. On remove the engine fires the nameplate-removed event (with a separate forbidden-plate variant), the counterpart to the added fire.

Two boundaries here. First, the actual **world-to-screen placement** of the plate — the camera projection that turns the unit's world position into a screen rectangle — is *not* in the nameplate manager at all. The manager cluster is pure GUID/token bookkeeping plus the distance test (Certain); the per-frame geometric placement is resolved by the UI layout and anchor engine, a different subsystem, through the plate's anchor. Second, the events are fired through a runtime message router using obfuscated 64-bit tokens: the fire *sites* and the ADDED/REMOVED branch (by the forbidden flag and the per-type counter symmetry) are established (Certain), but the exact token→event-name mapping is `(Unverified)` — the token-to-string resolution needs the runtime router table and is left to the reader. Whether this per-frame driver is "the" per-frame observer tick for plates is likewise `(Unverified)`.

## Targeting: a small set of GUID handles

Targeting is the opposite extreme from nameplates. There is no pool and no churn, because there are only three distinguished units the player ever holds: the **current target**, the **focus**, and the **mouseover**. The container is correspondingly minimal: a handful of GUIDs sitting in a global state block, read constantly and written rarely.

The current-target block is a small record of fixed fields: the current-target GUID (16 bytes), a **type/validity dword where the value 4 means "no/invalid target"**, the previous target's GUID (which backs the "last target" feature), a last-change timestamp, and a cached world position for the target. The focus is the adjacent block — its own GUID and cached position. The mouseover GUID lives separately, resolved in the unit-graph code. These are not pooled and not hashed; they are named slots, because there is exactly one of each.

Everything the player types as a unit — `"target"`, `"focus"`, `"mouseover"`, `"player"`, `"party1"`, `"nameplate3"` — is a **token**, and turning a token into a GUID is one function's job: the macro-keyword resolver. It is a prefix cascade, each branch reading the GUID out of the right place:

```
resolve_token(token) -> guid:
    if token == "player":    return active_player.guid
    if token == "target":    return (target_validity == 4) ? 0 : current_target_guid
    if token == "focus":     return focus_guid
    if token == "mouseover": return mouseover_resolver()
    if token starts "party"/"raid"/"arena"/"boss"/"nameplate"/"pet"...:
                             return group_table[index].guid
    if token ends "target":  recurse on the base, then take ITS target   // "targettarget"
    ...
```

The validity dword earns its place here: the `"target"` branch returns a zero GUID when the dword is 4, which is how `UnitExists("target")` comes out false with no target selected. And the recursive tail (any token ending in `target` resolves the base unit and then takes *its* current target) is how `"targettarget"` and `"focustarget"` work, falling straight out of the resolver without special data.

Once a token is a GUID, it goes through the same world-model lookup as everything else in this chapter (the client object manager's checked-handle-resolve call) to become a live object. This is the shared resolve-on-demand step. The `/target name` command is a small elaboration: the engine tries the keyword resolver first, and if the string is a plain name rather than a token, it runs a **by-name candidate scan** over the visible-unit table (bounded, up to 40 entries), resolving each entry's GUID and doing a case-insensitive name compare; the first match wins. Tab-cycling reuses the same path with a mode mask that advances to the next candidate relative to the current target.

Committing a new target writes the globals and then fans out to refresh the dependent UI and caches: the soft-target cache, quest-POI and spell-highlight state (via standing-data-table lookups), a dirty flag. And then, the piece that ties targeting into the event skeleton:

```
set_current_target(guid, validity):
    previous_target_guid = current_target_guid      // stash for "last target"
    current_target_guid  = guid
    target_validity      = validity
    refresh_dependent_ui_and_caches()
    if target_validity != 4:                         // ONLY fire for a valid target
        fire_event(target_changed_event)             // the target-changed event, by name hash
```

The guard is precise: the target-changed event fires **only when the new target is valid** (the validity dword is not 4) (Certain). The fire itself goes through the same taint-aware dispatcher as every other UI event, keyed by the 64-bit name hash. Focus and mouseover have their own hashes (the focus-changed event and the mouseover-unit-updated event) registered identically.

Targeting is also where this chapter meets the taint system most directly. The Lua targeting bindings — `TargetUnit`, `FocusUnit`, `ClearTarget`, `AttackTarget`, the whole family — are registered as protected and **taint-gated**: calling one stamps the taint mode onto the current Lua call frame. More subtly, the keyword resolver itself enforces security: when a protected unit token (a nameplate, a raid or party member, an arena unit, a target-of-target) is resolved from a *tainted* context, it does not return the real GUID. It returns a **sentinel GUID** and sets a protected bit in the caller's flag word, the mechanism by which the secure system withholds a protected unit's identity from insecure code. This is the taint model from the taint chapter, enforced at the point where a token becomes a GUID.

One boundary here, and it is a notable one. On every established selection path, **a plain `/target` sends no packet**: selection is client-local (Certain). No set-selection message is built; the globals are written and the UI refreshed, nothing more. The server learns your target *implicitly*, from the subsequent spell-cast and attack action packets, which carry the target GUID themselves (an attack, for instance, dispatches a secure-action-button action carrying the GUID, which is "attack," not a selection message). Selection is client-only on every path established; the stronger claim that the client *never* sends any selection packet in any path is `(Unverified)`, because not every reader of the target global has been accounted for. The claim is stated here at that confidence: client-local on every established path (Certain), consistent with the modern client, not established absolutely.

## Combat text: a spawn-and-expire effect pool

Floating text above the world is two separable systems, and they must not be conflated. This section covers the one that is established in the client and names the boundary at the other.

The established system is the **world-anchored text-effect manager**, the engine's signed-distance-field (SDF) text that pins a line of text to a unit in the world. The container matches a different access pattern again: these are short-lived visual effects that spawn, follow their unit, and expire, with no fixed count and no reuse of identity. The manager holds active effects in a **red-black tree keyed by a monotonic insertion sequence counter**, not by GUID. Each effect gets a unique, ever-increasing id when it spawns; the tree is ordered by spawn order. (The GUID still matters, but as a *field on the effect*, not the key — see below.) A second doubly-linked list holds effects pending destruction.

Spawn allocates a record (a fixed ~592-byte effect object), seeds it with the target unit's GUID/handle and the text, reads the unit's world transform into the record's anchor block, and inserts it into the tree under the next sequence number. The feed into this is the engine's text-effect frame API, reachable from Lua as a create-text-effect call taking a target token and the text, so what *in-game action* spawns an effect resolves into the interface scripts, outside the binary.

The characteristic mechanism is the **per-frame tick**, and it is where "follow the unit" and "expire on unit lifetime" both live:

```
per_frame tick:
    for each effect in rb_tree (by sequence order):
        unit = resolve(effect.guid)                  // client object manager, by GUID, every frame
        if unit no longer resolves:
            push effect to freelist; unlink rb-node   // EXPIRE
            continue
        effect.anchor = unit.world_transform          // re-read EVERY frame -> text follows unit
        effect.alpha  = clamp(unit.fade * 255)
        if sdf not yet built (attempt < 3):
            submit SDF-build job to the LOW thread pool   // off-thread glyph work
    service destroy list (free effects no worker still owns)
```

Three things are distinctive here (Certain). First, **the anchor is re-read every frame**: the effect's world position is not stored once at spawn; it is copied fresh from the unit's transform each tick, which is literally how the text follows a moving unit. Second, **there is no TTL, no age counter, and no velocity field** in the record. Expiry is driven entirely by unit lifetime: when the effect's GUID stops resolving (the unit left view or died), the tick expires it, the same "GUID stops resolving means gone" rule the nameplate reconcile pass used, applied as a lifecycle rather than a prune. Third, the actual glyph rasterization (building the SDF texture) is pushed to a **low-priority thread-pool worker**, which computes a distance field off the main thread and hands the result back through a locked queue that the main thread drains and uploads to the GPU. This is the same thread-pool tier the threading chapter described, used here for exactly this build.

The render is self-contained and specifically *not* the UI frame path: the manager walks its own tree during the scene render, projects each effect's world anchor through the camera matrices to clip space, and emits a textured quad through the low-level graphics-layer render-batch interface using its own SDF texture and a cached pipeline, a world-space draw, not a base UI frame.

Now the subject boundary. The **damage and heal number ticker** (the "floating combat text" that shows `-1,234` rising and fading in your chosen color) is *not* this system: that surface lives on the script side and is outside this discussion. The client has the 28 floating-combat-text settings and a near-empty combat-text API namespace (its only real C++ method sets the active unit), but the logic that turns a combat-log event into a number, picks its color, and animates its rise and fade lives in **the interface scripts**, reading those settings and the combat log and drawing with UI font strings. The idea that the text-effect manager *is* the damage-number manager is `(Unverified)` and likely false: no combat-log or damage feed into the text-effect spawn path is present. So this section covers the world-anchored text-effect pool in full and leaves the damage-number pipeline as a script-side surface outside the scope of this chapter.

## The combat log: a record pool feeding Lua one event at a time

The combat log has the highest-rate access pattern of the four: a steady stream of damage, heal, aura, and power events, each of which an addon may read back immediately and may replay later. Its container reflects both needs: a **freelist-backed record pool** for churn-free allocation, and a **retained history array** for replay, with a single "current event" pointer threading the two to Lua.

Each event becomes a combat-log record, a fixed ~872-byte record. The record stores source and destination GUIDs, names and flags, a timestamp, an event-type id, and a payload. Two design choices make it compact and general. First, the subevent name is **not stored per record**: the record holds a small integer event-type id, and that id indexes a flat table of canonical strings (`"SWING_DAMAGE"`, `"SPELL_DAMAGE"`, `"SPELL_HEAL"`, and so on) resolved only at read time. Second, the variable payload is a **discriminated union**: a single bitfield names which optional fields are present, so one record shape serves damage, heal, aura, energize, and environmental events without a per-event-type struct:

```
union_tag = entry.payload_kind              // the discriminated-union bitfield
if union_tag & DAMAGE:  read amount, overkill, school, resisted, blocked, absorbed, crit/glancing/crushing
if union_tag & HEAL:    read amount, overheal, absorbed, crit
if union_tag & MISSED:  read amount, one bool
... (one branch per set bit)
```

Storage is three cooperating structures, and there is **no single fixed ring buffer** here (Certain): (1) an allocation freelist of recycled record nodes, where a handler pulls a node or allocates a fresh one and a retired *transient* record goes back; (2) a dynamically grown **retained history array** that holds records kept for replay, governed by the retention-time setting, which is the buffer the cursor API (`GetEntryCount`, `SeekToNewestEntry`, `SeekToPreviousEntry`) walks; and (3) a fixed 2048-slot vector snapshot. The freelist-plus-retained-array is the established live model. That the 2048 vector is specifically the *refilter* working set (the snapshot taken when filter settings change) is `(Unverified)`, so it is stated that way here.

Ingest is a straight-line pipeline inside each per-event combat-log handler, which a packet handler calls when the matching event arrives:

```
on_combat_event(packet):
    entry = pool_allocate(event_type_id, source, dest, spellId, flags)   // from freelist or fresh
    entry.payload_kind |= DAMAGE                       // OR in the union tag for this shape
    fill payload fields (amount, overkill, ...)
    finalize(entry):
        entry.timestamp = now
        link onto pending list
        current_event = entry                          // the single global the Lua reader reads
        start expiry timer (retention)
        normalize GUIDs
        drain()                                        // dispatch pending entries to listeners
```

The finalize step sets a **single global "current event" pointer** to the just-finished record and then drains the pending chain, running each entry through the registered callback lists. At least one handler even applies a client-side suppression filter before a record is ever created: the heal handler runs a combat-log-suppression check up front, and an event that fails it is dropped, never allocated (Certain). This pre-allocation gate is established on the heal path specifically; the same shape plausibly guards the other handlers (Likely), but it is established on one handler, not across all of them.

Read-back closes the loop and shows why the current-event pointer exists. The Lua combat-log read-back call (the interface-script wrapper over the combat-log API namespace's get-current-event-info method) does exactly one thing:

```
GetCurrentEventInfo():
    entry = current_event                              // the SAME global finalize set
    if entry == 0: return nothing
    return serialize_all_fields(entry)                 // timestamp, subevent string, GUIDs, names, flags, payload
```

It is a **pure projection of the current entry**: it copies and owns nothing. The field serializer pushes the canonical return tuple in order: timestamp, the subevent string (resolved from the integer id through the name table), the hide-caster flag, source GUID / name / flags, dest GUID / name / flags, then the union-selected payload, resolving spell ids to names through the client spell database. Addons that want history rather than the just-fired event use the cursor API over the retained array, driven by a separate cursor global.

The combat log is also where the surface-vs-consume distinction in this chapter is cleanest. The melee-damage handler does **two independent jobs in one function** (Certain): it logs the event (allocate → fill → finalize, unconditionally), and it applies health prediction to the target unit (the path the health-prediction chapter covers). These are two straight-line, independent sub-sequences: logging runs to completion regardless of whether prediction is reached, prediction touches only the unit object and no combat-log field, and the only shared input is the damage number and the resolved target. The combat log *records* the event; prediction is a separate side-effect consumer of the same packet. That is the reading-the-world pattern stated inside one function: the same live state fans out to multiple surfaces, each with its own container.

One boundary, consistent with the event skeleton: the data flow is established (Certain) — entry set as current → callback vtable → addon Lua handler, with the filtered and unfiltered combat-log events registered as UI events — but the *exact* fire instruction inside the drain loop is `(Unverified)`, control-flow-flattened with a computed, runtime-only call target. The mechanism is established; the precise obfuscated call site is left to the reader.

## How it connects

Upstream of all four is the update-packet and world-model machinery. The update loop writes the authoritative fields and maintains the GUID-keyed object store; these four subsystems are the readers of that store, each resolving GUIDs through the same client-object-manager lookup the world-model chapter described. The GUID-keyed notification sweep that fires after an update is applied is what prods a nameplate's health bar or a target frame to refresh. The event-system chapter owns the other shared dependency: every "it changed, re-read" signal here (the nameplate-added event, the target-changed event, the combat-log event) is a 64-bit-hashed UI event through the taint-aware dispatcher, and the targeting bindings in particular are gated by the taint model the taint chapter covers. Downstream, the combat log feeds the floating-combat-text *numbers* that live in the interface scripts (the script-side surface noted above), and the health-prediction chapter is the sibling consumer of the same combat packets the log ingests.

One recurring implementation detail appears twice and is worth a line: **MurmurHash3's 64-bit finalizer**. It is the hash that keys the nameplate GUID map, and it is the same avalanche family the UI event ids use for their name hashes. The client leans on one good hash for both "which bucket is this GUID in" and "which event is this," a small unifying thread beneath two of the four surfaces.

## What's open / the boundary

Each section closed on its own named edge; collected here, the four boundaries fall into a clear pattern, because three of them are the *same kind*. Nameplates, combat text, and the combat log each trace fully up to a runtime-resolved boundary (the event token→name mapping, and the obfuscated interface-script-fire instruction in the drain loop) that needs the live router table, an implementation detail left to the reader. The mechanism is established on each (Certain); the final hop into the event router is the recurring open edge. Nameplates add a clean subsystem boundary (world-to-screen placement belongs to the UI layout/anchor engine, not the manager) and one `(Unverified)` carried honestly ("this driver is the per-frame observer tick"); the combat log adds one more (the 2048-vector-as-refilter-snapshot reading, `(Unverified)`). Targeting's edge is of a different kind: selection is client-local on every established path (Certain), with only the absolute ("the client never sends any selection packet at all") held as `(Unverified)`, since not every reader of the target global has been accounted for.

Combat text has the one boundary that is not an open edge but a subject boundary: the *damage-number* ticker players call "floating combat text" is interface-script code and outside this discussion. That makes the combat-text section the thinnest *as a world-surfacing story*, not because the account is weak, but because half the subject lives on the script side. What is in the client, the world-anchored SDF text pool, is traced end to end.

## Design takeaway

**One shared skeleton, four containers chosen by access pattern.** Live state resolved by GUID on demand, surfaced through a container, re-read on a hashed event: that spine is identical across nameplates, targeting, combat text, and the combat log. What changes is the container, and it changes for a reason you can read off the access pattern every time. High churn with a hard cap wants a pooled slot-map (nameplates); a fixed handful of distinguished items wants named global slots (targeting); short-lived unit-following effects want a sequence-keyed spawn-and-expire pool with no timer (combat text); a high-rate replayable stream wants a freelist pool plus a retained array and a single current pointer (combat log). The client does not build one "world HUD"; it builds one pattern and instantiates it four ways. The surface is cheap and interchangeable; the container is the design decision.



# Items and the Economy: One Item Model, Six Systems That Move It


*The client has one idea of what an item is, and it reuses that idea everywhere money or goods change hands: bags, vendors, trades, mail, loot, and the currency ledger. This chapter states the shared item model once, then walks the one distinctive part each of those six systems adds on top of it.*

## Why it exists

An item in this game is two different things at two different times. When you own it, it is a **live object**: a thing with identity that exists in the client's object manager, with a server-authoritative stack count, a lock state, enchant data, a durability value. When you are merely *looking* at one (in a vendor list, in the other player's half of a trade window, on the auction house) you do not own it, there is no live object for it, and all you have is a **snapshot** — an item id plus a few numbers the server told you about this particular offer.

The client refuses to model those two cases with two different item types. Instead it draws one line and draws it consistently: **per-instance truth lives on the object (or in a replicated snapshot); display metadata lives in a standing-data template, keyed by item id.** The name of a bind-on-pickup trinket, its icon, its quality color, its maximum stack size — none of that is sent per item, because it is identical for every copy of that item in the world. It lives once, in the item and item-detail standing data tables, and every system that needs to *show* an item resolves it the same way: take the item id, go ask the standing data.

This is the live-vs-LDB split the rest of the book keeps proving, and the economy subsystems are where it earns its keep. Six UIs that look unrelated (a bag grid, a merchant window, a trade panel, a mailbox, a loot roll, a currency tab) turn out to share one resolve-then-blend core. Understanding that core once means five of the six systems reduce to "the shared model, plus this one wrinkle."

## The shared item model

### A slot holds a GUID, not an item

Start with the most important design decision, because every other system inherits it: **a bag slot does not contain an item. It contains a 128-bit GUID.**

When the client wants the item in a given bag and slot, it does not look up a pointer. It reads the GUID stored in that slot, hands it to the client object manager, and gets back a live object, over exactly the same resolution path units and game objects use. Items are not a special category bolted onto the object system; they are first-class objects inside the *same* object manager, GUID-keyed, dispatched by the same type machinery as a creature or a player. This holds at the type level (Certain): an item resolves through the identical GUID-type dispatch and the same type-hierarchy mask that units use, differing only in which "is-a" bit is tested. Items and containers set the Item bit; units set the Unit bit. One object manager, one GUID-to-object dispatch, sibling types distinguished by a bit.

The bag hierarchy is two layers of this same indirection. The player object carries an array of inventory-slot GUIDs: the backpack, bank, and the sixteen *equipped-bag* slots. Each equipped bag is itself a container object, resolved from its GUID, and that container carries *its own* array of slot GUIDs, one per item it holds. So "the third item in my fourth bag" is: read the fourth equipped-bag GUID off the player, resolve it to a container object, read that container's third slot GUID, resolve *that* to the item object. GUIDs all the way down, each hop a trip through the object manager.

### Resolve, then blend

Once a GUID resolves to a live item object, the client reads two kinds of field off it and from the standing data tables, and blends them into whatever the UI asked for. The pattern is uniform enough to write as pseudocode:

```
item_info(slot):
    guid = slot.guid                          # 16-byte global object id, stored in the slot
    obj  = ObjMgr.resolve(guid)               # live object, or null if empty/stale
    if obj == null:
        return EMPTY                          # empty slot

    # LIVE fields — per-instance, server-pushed onto this object:
    id    = obj.item_id                        # read straight off the live object
    count = obj.stack_count
    locked = obj.locked_flag
    # ... enchant/gem instance data, durability, charges ...

    # LDB fields — per-type, keyed by the live id:
    template = ItemLDB.lookup(id)              # async-cached template
    icon     = template.icon                   # a FileDataID
    quality  = template.quality
    name     = template.name
    maxStack = template.maxStack

    return blend(id, count, locked, icon, quality, name, maxStack)
```

The crucial detail is the first live read: **the item id comes off the live object, not from a standing-data lookup** (Certain). The id read is a resident field on the item object. The id is then the key that unlocks everything in the template. That ordering (live object yields the id, id yields the template) is the shape of nearly every "get item info" call in the client.

A second detail matters for the systems ahead: the standing-data resolution is **asynchronous**. The template may not be in the client's cache yet when the UI asks; the client registers a callback keyed on the item id and fills the display in when the row arrives. The vendor teardown path *cancels* these per-id standing-data callbacks when its store is torn down, which is what makes the resolution async rather than inline (Certain). The currency store's async resolution shows up differently, as a standing-data callback signature baked into its type information.

### The recurring request pattern

The read side resolves and blends. The *write* side — buy, sell, send, take, accept a trade — shares its own idiom across all six systems. An outbound economy action is not a function call into the netcode. It is a small **command object** built on the stack or heap, whose **vtable pointer encodes the opcode**, handed to the realm dispatcher:

```
request_action(args):
    req = CommandObject(vtable = <op-specific vtable>)   # vtable selects the outbound command
    req.fill(args)                                        # mail GUID, item GUID, quantity, ...
    if realm_dispatcher != null:
        realm_dispatcher.enqueue(req)                     # -> realm-connection send path
```

The mail investigation stated this most plainly: each of send, take, and return builds a request object whose vtable pointer selects the command, then dispatches through the realm connection. The merchant buy path, the loot take builder, and the trade accept/cancel path all follow the same command-object-to-dispatcher shape. The dispatcher the research kept finding is the same global realm-connection object the networking chapters describe. One consequence should be flagged honestly. Because the command is carried by *which vtable* the command object uses, the actual numeric client-command codes are an implementation detail beyond this discussion; resolving a vtable to a numeric command code needs the dispatcher's vtable-to-command table, which belongs to the networking side. The *mechanism* is established (Certain); the command numbers are `(Unverified)`.

### Where the shared wall sits

One more thing is shared: the boundary. Wherever the server's number lands in a *live object*, it lands through the object-update message's component-descriptor reflection, the same runtime-populated per-component dispatch the update-packet chapter walks. The bag arrays, the item ids, the coinage money field: all are update fields written through that reflection, whose per-component function table is all-zero on disk and filled at boot. The same reflection also fronts the wire decode that fills the trade and vendor *snapshots*. So for the systems that resolve live objects or replicated snapshots, "how does the server's number actually land" is the *already-documented* shared wall, not a new seam each system opens. (Mail is the honest exception: its inbox is a plain client vector filled by a packet handler, so its record fields do not ride that reflection. They land directly, as the mail section notes.) The sections below map everything on the client side of these walls; they do not re-break them.

With the shared model stated, each system is now just its own wrinkle.

## Bags: the slot store and the diff-notify

Bags are the purest expression of the shared model, so they add the least. The one piece to draw out is how a bag *change* reaches the UI.

The client keeps a runtime cache of the sixteen equipped-bag GUIDs: a small table, all-zero in the static image, filled at runtime. When an object update rewrites the player's inventory GUID array, a sync routine walks all sixteen bag slots and diffs each current GUID against the cached one. On a difference it resolves the old and new objects, updates the cache, and fires the UI refresh callbacks (the client's own "a bag slot changed, repaint the bag" leg). This is the inventory analog of the GUID-keyed notification sweep the update-packet chapter describes for units: the authoritative write happens through the shared reflection wall, and the bag subsystem's contribution is the *diff against a cache* that turns a raw field write into a targeted UI event.

The honest residue here is small. The per-field reads of the flat container-item-info handler are an implementation detail beyond this discussion, but the clean sibling getters — one that reads the item id straight off the object, one that resolves the icon through the standing data tables — establish the resolve-then-blend mechanism (Certain). That the container-item-info handler takes the identical path is `(Likely)`.

## Merchant: a dedicated vendor vector, not the live component

The merchant window adds the first real twist, and it is a twist about *where the data lives*. There are two different vendor representations in the client, and keeping them straight is the whole point.

There is the vendor state struct, a genuine client-side-object-layer component fragment, registered into the fragment type registry like the unit tag or the base game object. That is the object-model, live-component representation of a vendor-capable object, and reaching its live field offsets binds through the same component-descriptor reflection wall as everything else. **The merchant UI does not use it.**

What the UI uses is a separate, dedicated global store: a plain vector of vendor-item message structs, one fixed-size element per vendor slot, network-decoded and copy-assigned wholesale when the vendor list arrives. The element type name (the vendor-item message struct, a client-received deserialized message) is tagged right in the vector's resize routine, and the type-name string is referenced only from the merchant-store functions, confirming this vector *is* the merchant store and nothing else. The Lua read C-APIs and the buy builder operate entirely on this vector; they never touch the vendor state struct.

So the merchant breaks the "slot holds a GUID" assumption in an interesting way. A vendor's wares are **not live objects you own** (you do not own them yet), so there is no GUID and no object. Each slot is a decoded snapshot carrying the item id, a type/filter code, a default buy quantity, and an **extended-cost id** (a key into the extended-cost standing-data row, which itself describes up to five item costs and five currency costs). The display list the UI shows is a *compacted view* over this vector: a filter predicate runs per slot, and index resolution returns the Nth *visible* slot, skipping filtered ones.

The live-vs-LDB split still holds, just with "live" meaning "replicated into the snapshot" rather than "read off an object you own": item id, type, quantity, and extended-cost id come straight off the slot; name, icon, quality, and max stack are standing-data-resolved from the id, asynchronously, exactly as the shared model prescribes.

Ingest is a clean four-step: cancel the old slots' pending standing-data callbacks, free and clear the old vector, copy-assign the newly decoded list into the global store, recompute the filtered/visible count. Buy follows the shared request pattern — resolve the Nth visible slot, clamp a stackable item's quantity to a ceiling, copy the slot's item and extended-cost into a command object, dispatch through the realm connection.

Two things to mark honestly. First, the buy path is **not taint-gated** (Certain): its only guard is an argument check, with no protected-function or hardware-event gate present. That matches the client, where buying from a vendor is not a protected action. (Keep this in mind; the next systems differ.) Second, the modern structured reader, the merchant-frame API namespace's item-info method, carries a **per-function obfuscation layer**: a self-patching byte-decrypt preamble and a deliberate flow explosion. That obfuscation is a built-in defense around that one function, and it does not block the model, because the legacy per-field readers recover the same data (id, cost, max stack) field by field. The exact field *order* that obfuscated reader returns is an implementation detail beyond this discussion.

## Trade: the two models, side by side

The trade window is the chapter's keystone, because it holds the live model and the snapshot model **in the same panel at the same time**, and the client stores the two sides in visibly different shapes to match.

**Your side is live-object handles.** The seven player slots are a small handle table: each slot stores your item's object GUID, the container GUID, and a flag byte. When the UI asks what you are offering, the client resolves your slot's GUID to your live item object and reads the display fields *off that object every call* — name, quantity, quality, usability. It stores no snapshot of your own items because it does not need one: you own them, so the live objects are right there.

**Their side is a standing-data-resolved snapshot.** The seven target slots are a wider per-slot struct, a replicated copy of what the other player is offering, populated from an inbound trade-status message. There is no live object for their items (you do not own them), so the slot carries the item id, its mod/enchant data, and a quantity, and the display resolves on demand: item id to the item standing data table for name, texture, and quality. An empty target slot is simply item id zero.

The pseudocode makes the asymmetry concrete — same window, two readers:

```
# YOUR side — live object, resolved from the handle you stored
get_player_item(slot):
    guid = player_slots[slot].guid
    obj  = ObjMgr.resolve(guid)
    if obj == null: return EMPTY
    return read_live(obj)           # name/qty/quality straight off YOUR item object

# THEIR side — replicated snapshot, standing data for display
get_target_item(slot):
    snap = target_slots[slot]       # replicated from the trade-status packet
    if snap.item_id == 0: return EMPTY
    template = ItemLDB.lookup(snap.item_id)
    return blend(snap.item_id, snap.quantity, template.name,
                 template.texture, template.quality)
```

Note even the return shapes differ: your side returns one extra value, an "enchant allowed / locked" boolean, because it can interrogate your live object for things the snapshot of their side simply does not carry. The quality on *their* side comes from the standing-data record, with a couple of hardcoded item-id special-cases and a flags-driven override (Certain); it is never taken from the packet. That is the live-vs-standing-data split stated as cleanly as the client ever states it: your half reads objects, their half reads a snapshot and the standing data, and the window shows both at once.

Each side also carries its own money and accept/lock header below its slot array, and the session is sequence-guarded: the inbound status packet carries a server sequence and a local sub-sequence, and stale updates are dropped. The side a given update targets is chosen by a flag byte in the packet.

Trade is also where the request pattern shows its **taint discipline**, in deliberate contrast to the vendor. Placing, accepting, or cancelling a trade is a protected action, so every Lua *action* entry reads its arguments through the taint-aware accessors, and the argument read itself participates in taint propagation: a tainted execution context cannot drive a trade. The pure query of the *target* side, by contrast, uses the plain non-taint-aware read, because reading replicated state is not a protected action. This asymmetry is exact (Certain): action surface taint-gated, read-only query not.

The honest boundaries: the wire-to-struct deserialization of the inbound trade packet binds through the shared reflection wall; the client-side consumer struct is fully mapped (Certain), the wire decode is the shared wall. The fired UI event *constants* are established as exact 64-bit values (Certain), but mapping each constant to a human event name (the trade-opened event, the trade-money-changed event, and so on) via the murmur hash is `(Unverified)` pending the event-id-table cross-check. And the exact command builder that emits "set trade item" to the socket reaches the cursor/teardown layer but is not followed all the way into the net stack: `(Unverified)`, a different-entry problem rather than a mechanism gap.

## Mail: a grown vector with attachment slots

Mail is the shared model at a larger scale, with two additions: a record big enough to hold a whole message, and the strongest taint gate of the six.

The inbox is a dynamically grown vector of mailbox-message records (base pointer, count, capacity with a heap-owned flag in the top bit), exactly the resize-and-fill shape the merchant vector uses, only each record is large, because a mail message carries a sender, subject, body text, money, a cash-on-delivery amount, an expiry, flags, and **sixteen inline attachment slots**. The record type is named by a type-name tag in the resize routine (Certain). A packet handler resizes the vector to the server's message count and fills each record; a mutation sets a dirty latch and a per-frame flush fires the mail-inbox-changed event to the UI event bus.

Mail is the one system where the fired event id is **known by name** (Certain): the fire site loads the 64-bit event id as an immediate, and that value equals the murmur hash of the mail-inbox-changed event name. The mailbox-opened event is the same and, tellingly, fires from a *different* translation unit (the "open the mailbox" interaction path) which separates "the frame should open" from "the list changed." A handful of other mail-family ids are derived but not individually located (Unverified), and one "all mail read" id is a valid fire whose name is not yet in the dictionary.

The attachment slots follow the shared model with a live-not-standing-data reading: each slot carries an item id (zero means empty), a quantity, and enchant/mod context, and the *displayable* metadata is resolved through the live item / data-cache layer at read time rather than re-read field-by-field from a standing-data row by the mail functions themselves. Same principle, reached through the item resolver.

What sets mail apart is the **gating on the write paths**. Take, return, and send all require three things the vendor buy did not:

- a **hardware-event gate** — the Lua call must be running inside a real hardware input event, tested by the standard high-bit check on the call frame; a non-hardware call silently no-ops;
- a **request-in-flight latch** — an "opening all" / outstanding-request flag that blocks a second request while one is pending;
- for the send-mail call, an outright **strong-taint refusal** — if the Lua state is the force-tainted context, the whole function is refused before it does anything.

Each then builds the shared command object (a request whose vtable pointer encodes take, return, mark-read, or send, stamped with the active mailbox GUID captured off the Lua call stack and the target ids) and dispatches it through the realm connection. Take additionally runs a cash-on-delivery affordability check against the player's money before sending, and return consults a returnability flag mask. This is the request pattern with the full protection stack bolted on, because mail moves goods and money between players and is exactly the kind of action an addon must not be able to trigger silently.

The one open edge, as elsewhere: the inbound wire-to-record field mapping is an implementation detail beyond this discussion, and the vtable-to-numeric-command resolution belongs to the networking side.

## Loot: parallel slot stores and the roll list

Loot is the busiest of the six on the client side, because opening a corpse spins up **two parallel stores plus a third for rolls**, and its ingest copy is an implementation detail beyond this discussion rather than the shared reflection wall.

Opening a container populates a **display slot store** (read by the loot UI's "number of items" and "slot info" calls) and, in parallel, a **loot-object store** used to build the outbound take request. The display store uses a base-selection idiom common to several of these stores, a sentinel count that selects between an inline array and a heap pointer, and each slot carries a currency flag, a quantity, a type/slot-kind code, the item id, a locked byte, and a roll/entity id. The read path is the shared model with a loot-specific flourish: for a currency slot the quality is bucketed from the quantity magnitude rather than looked up, and currency quantities are scaled; otherwise the item id drives the item standing data table for name, quality, and texture exactly as everywhere else.

Taking an item (the loot-slot call) and confirming a roll (the confirm-loot-roll call) are the request-pattern actions. Take is guarded by a "currently-open loot slot" check, validates the slot, then runs a native builder that constructs a loot-request command object, fills it by iterating the loot-object store, and dispatches it through the realm connection. Loot rolls live in the third store, a singly linked list of active-roll nodes, each with a roll id, an already-confirmed byte, and an allowed-roll-type bitmask. Confirming a roll walks the list for the matching id, checks the roll type is allowed and not already confirmed, fires the UI event, and (unless the roll is a pass) sends the roll command through a thread-local dispatcher thunk.

Loot has the project's two-tag taint model applied to the roll list head via a low-bit tag, such that a tainted execution path cannot confirm a roll; the exact taint semantics on that tagged head are `(Unverified)`, but the gating effect is established (Certain). The read path, like other queries, goes through the taint-aware number read without gating the output, because reading loot info is a query, not an action.

Two boundaries, and they are different in kind. The per-item display decode is the **shared standing-data/object-update reflection wall**, the same one. The actual loot-response-message to store copy sits inside one giant state-manager function and is an implementation detail beyond this discussion, not the shared reflection wall. And the loot event ids are fired through hashed dispatcher thunks whose specific hashed constants are not mapped back to the loot-opened / loot-slot-cleared / confirm-loot-roll event names: mechanism established (Certain), the name mapping `(Unverified)`.

## Currency: gold is a field, currencies are a sorted store

Money is where the live-vs-LDB split is cleanest of all, because gold and modern currencies are modeled completely differently, and the difference is instructive.

**Gold is not an item and not a currency row. It is a single update field on the player object:** the coinage field, a 64-bit unsigned money cell in the player-data block, a sibling of XP and the account-bank coinage. The get-money call reads it straight off the active-player object, converts the unsigned 64-bit value to a double (the conversion handles amounts with the top bit set) (Certain), and pushes one Lua number; if there is no player object it pushes zero. There is no standing-data row for gold, no template, no icon lookup. Gold is just a number on your object, which is precisely why it goes through the get-money call and not through the currency API.

**Modern currencies are a separate keyed store** owned by the currency-types table's client manager, reached through the object-manager's component-singleton slots. The indexing is the detail worth teaching: it is **not a hash map.** The live store is a vector of 4-byte currency-type ids kept **sorted**, and a lookup is a binary search by id:

```
get_currency(type_id):
    gate(component_singletons)                 # null-checked; runtime-populated
    base, n = currency_store                   # sorted array of 4-byte ids + count
    i = binary_search(base, n, type_id)        # O(log n), not a hashmap
    if i < 0: return nil
    live = entry_live_fields(i)                # quantity, caps, weekly, flags
    meta = CurrencyLDB.lookup(type_id)         # name, icon, category
    return join(live, meta)
```

On a hit, the client joins the entry's **live fields** (quantity, total and weekly caps in effect, flags) with the **static standing-data metadata** (name, icon, category) from the currency-types standing data table, and returns one merged table. The split is visible in the type names themselves (Certain): the live entry is the currency-types table's currency-list-info struct, and the static row is a standing-data row of the currency-types record type. Same resolve-then-blend as items, with the live half coming from a sorted-array lookup instead of a GUID resolve.

Two honesty notes. The currency id is not compared raw: the lookup XORs it against a per-session key off the component base before comparing, anti-tamper theater over a plain integer key, the same flavor the loader applies over plaintext; the net comparison is still id-against-key (Certain). And the currency-info reader's body, like the merchant's modern reader, carries a **flow-explosion obfuscation layer**; the binary-search mechanism is established (Certain), but the per-entry live field offsets sit one hop past the component-reflection wall and are an implementation detail beyond this discussion.

Updates follow the pattern the other systems established: the authoritative write of the coinage cell and of the currency list is the shared object-update-message reflection wall; the client then re-emits the money-changed event and the currency-display-update event to Lua through UI-event-bus dispatchers, carrying the two-tag taint tag with the event. Both re-emits are established (Certain), the authoritative write being the known wall.

## How it connects

This chapter sits on top of two others and feeds a third. **Upstream** is the object model and the update packet: every "slot holds a GUID" resolve in this chapter is a trip through the client object manager the world model chapter describes, and every authoritative field write (a bag slot, an item id, the coinage money cell, a currency amount) lands through the object-update-message component-descriptor reflection the update-packet chapter walks in full. The standing-data half of every resolve-then-blend is the standing-data-contract chapter's subject: this chapter supplies the item id; that chapter explains how the id becomes a template row. **Downstream** is the UI and taint: the diff-notify sweeps and the UI events here are what repaint bag grids, merchant lists, and currency tabs, and the taint discipline on buy/sell/send/take is the two-tag taint model the Lua/UI chapters establish, applied to the actions that move real goods. The request pattern's command-object-to-dispatcher hand-off is the front door of the networking chapters' realm-connection send path.

## What's open / the boundary

The client side of all six systems is mapped (Certain): the stores and their layouts, the resolve-then-blend read paths, the ingest routines, the request builders, and the taint gates. What is *not* established falls into three groups, consistent across the chapter:

1. **The shared reflection wall.** The authoritative write of item/slot/money fields into the live objects, and the wire-to-struct decode that fills the trade and vendor snapshots, binds through the object-update-message component-descriptor reflection, whose per-component function table is runtime-populated. This is the already-documented shared wall, not six new seams; every chapter above maps up to it and stops.
2. **Command numbers (Unverified).** The request pattern establishes that each action builds a command object whose vtable pointer encodes the command and dispatches through the realm connection (Certain), but resolving those vtables to numeric client-command codes needs the dispatcher's vtable-to-command table and belongs to the networking side. `(Unverified)`, not a mechanism gap.
3. **Per-function obfuscation.** Two modern readers, the merchant-frame API namespace's item-info method and the currency-info API namespace's currency-info method, carry self-patching decrypt preambles and flow explosions — built-in defenses around those functions. Neither blocked its model, because legacy per-field readers (merchant) or the search loop itself (currency) recover the same data; the exact return-table field order of the merchant reader is an implementation detail beyond this discussion.

Smaller named residues, all implementation detail beyond this discussion rather than mechanism gaps: the loot ingest copy body and the mail inbound wire-to-record fill. Neither is the reflection wall. Several fired UI event ids are established as exact constants (Certain) but their string names are `(Unverified)` pending the murmur event-id table (mail's two are known by name; trade's and loot's are not); and a few per-entry field offsets (currency live fields, some item-instance offsets) sit one hop past the reflection wall. None of these is load-bearing for the model this chapter teaches.

## Design takeaway

**One model, two sources: identity and per-instance truth on the object (or a replicated snapshot); shared display metadata in a keyed template, resolved by id.** The client never ships a name or an icon per item, because those are per-*type*, not per-*instance*; it ships the id and lets the standing data answer the rest. That one decision lets a bag slot, a vendor row, a trade snapshot, a mail attachment, a loot slot, and a currency entry all reduce to "get an id, resolve the template, blend." The second transferable pattern is the command object whose *type* encodes its intent: an outbound action is a small object whose vtable selects the command, handed to one dispatcher, which is why adding a new economy action means adding a command type, not editing a send switch. The taint discipline, by contrast, is *not* centralized at the dispatcher: each protected action gates itself at its own Lua entry point (the send-mail call refuses a strong-tainted state, the trade and mail actions demand a hardware event), while an unprotected one like vendor buy gates nothing. The asymmetry is a per-action policy decision, not a single chokepoint.



# Player Surfaces: The Stores Behind the Player's Own Action Surfaces


*Ask the client where a spell sits on your bar, how many quests you are tracking, or where you stand on the map, and three different data structures answer, because each question has a different shape. The spellbook and action bar, the quest log, and the map are read by slot, by id, in order, and by joining a live position against fixed geometry; the client stores each one the way its reader asks for it, not the way the server shipped it.*

## Why it exists

The update-packet chapter told the story from the server's side: the object-update message streams authoritative state into the client's object model through one uniform component-reflection path, and the single most-watched field in the game (a unit's health) rides that generic path with no special apply code of its own. That is the right design when the thing arriving is *heterogeneous field changes on arbitrary objects*. But the player's own surfaces have a different problem. The UI does not ask "what changed about this object"; it asks "what spell is in action slot 7," "how many quests do I have and what are they," "where am I on the map." Those are *queries against the player's own state*, with very specific access patterns, run many times per frame by Lua.

Answering those queries directly out of the player object's update fields every frame would be the wrong shape. The update-field block is a struct-of-arrays optimized for the apply loop's write pattern, not for a UI that wants to iterate the quest log in display order, or index an action bar by slot, or join a world position against map geometry. So for each of these surfaces the client keeps a *second* structure, a store matched to how the UI reads it, and keeps it in sync with the authoritative state behind it. This chapter is three such stores. The shared pattern is stated once here: **authoritative state behind a reader-shaped store, each store chosen for its access pattern.** From here the three sections are deliberately distinct, because the interesting part is how differently that pattern is realized.

## The action bar: a tagged-value slot array joined to the known-spells store

Start with the surface that is really two stores read together.

### The slot store

The action bar is a flat, fixed array of 228 entries, indexed directly by the internal (zero-based) slot number. Each entry is a single 64-bit packed value, and that is the whole design: the UI wants "give me slot N," so the store is an array you index by N, nothing more. No hash, no list walk, no object lookup. The accessor bounds-checks the slot, multiplies by the eight-byte stride, and loads the entry.

What makes the entry interesting is that it is a **tagged value**. The high nibble of the 64-bit word is a type tag; the remaining bits carry an id whose meaning depends on the tag. This is how one slot array holds categorically different things (a spell, an item, a built-in pseudo-action) without a parallel "what kind is this" array or a per-type slot structure. The tag tells the reader how to interpret the rest:

```
resolve_slot(slot):
    if slot < 0 or slot > MAX_SLOT: return empty
    entry = action_slots[slot]          # 64-bit packed, 8-byte stride
    tag = entry >> 60                   # high nibble = action TYPE

    if tag == 0 and entry != 0:         # a DIRECT SPELL
        spell_id = entry & 0xFFFFFFFF    # id is the low 32 bits
        # a sub-tag in the next bits marks companion/mount specials,
        # which carry a sub-index in the high half instead
        return resolve_known_form(spell_id)

    elif tag == 4:                      # an ITEM / OVERRIDE action
        key = entry & ITEM_KEY_MASK
        rec = lookup_item_action(key)    # walk the item-action table
        return item_spell_from(rec)      # the item's on-use spell, or its direct id

    else:                               # empty high nibble: a BUILT-IN action
        return classify_builtin(entry)   # macro / attack / interact pseudo-action
```

The two primary tags are exact (Certain): tag zero is a direct spell with the id in the low 32 bits (with a sub-tag distinguishing companion/mount specials and a sentinel value marking the Assisted Combat action), and tag four is an item-or-override action whose key is looked up in a dedicated item-action table to find the item's usable spell. When the high nibble is empty, a cascade of predicates classifies the slot as one of the built-in pseudo-actions (the macro/attack/interact family) and returns a hardcoded spell id. The slot type categories (spell, item, macro, mount) are not stored as separate fields; they *are* the tag.

### The join to the known-spells store

The last step in that pseudocode, `resolve_known_form`, is where the action bar stops being self-contained. A raw spell id in a slot is not necessarily the spell the player will actually cast. The player might be in a shapeshift form or spec that overrides that spell with another; the slot still holds the base id. Resolving the base id to the *current* castable form requires the player's known-spell set and override map, and those live in a different store entirely.

That store is the client's spellbook object: a single process-global object holding the known-spell set, the spell-override map, and per-spell cooldown and charge sub-state in several internal containers. Its class identity is given by the client's own type-name strings (the spellbook object, with a spellbook-item descriptor) (Certain). It is reached through one accessor whose name suggests thread-local state, but that name is a misnomer (Certain): the body touches thread-local storage only to gate a one-time lazy initialization, and the object it returns is a single global, not per-thread.

So an action-bar read is a **join of two stores**: the slot array gives a type tag and a raw id; the known-spells store turns that raw id into the spell the player will actually cast. The resolve walks the player's spec/shapeshift context, looks the id up in the book's known/override container, and returns the overridden form. This is why the spell on an action button can change when you change stance without the slot being rewritten at all: the slot still holds the same base id; only the override resolution against the spellbook object produces a different answer.

### How it reaches Lua, and the cooldown tie

Both the legacy global action-info call and the modern action-bar API namespace's get-spell call converge on the same slot-descriptor accessor. The action-info call takes the one-based Lua slot, subtracts one to get the internal index, fetches the packed entry, reads its type tag, and resolves the id through the spellbook object — then pushes the type string and id back to Lua. The get-spell call does the same convergence. The two APIs are different front doors onto one resolve.

The cooldown surface closes the loop to a subsystem the book has already covered. The action-bar API namespace's get-cooldown call resolves the slot to a spell id through both stores exactly as above, then reads that spell's record out of the spell-history cooldown cache, the same thread-safe spell-history list owned by the spell component that the spell-cast-prediction chapter described. On a local cast, the client fires a predicted cooldown into that cache before the server confirms; the authoritative server cooldown packet later overwrites it. The action bar's sweep is simply the UI reading that cache. So **the action bar is the visible surface of the proven speculative-cooldown layer**: the swipe you see counting down is the predicted value until the server replaces it.

One honesty note: the *read* path above is fully established from the accessor code (Certain), but the slot **setter** (the code that writes a packed entry into the array, whether from the Lua "place action in slot" call or a server action-sync) is an implementation detail beyond this discussion. Writes to the array go through a computed base address, so the setter body is left to the reader. The action-bar-slot-changed event that tells the UI to re-read fires from the action-bar module (Certain), though its exact firing body is likewise out of scope here. And the propagation of the spellbook-changed event when the known-spell set is repopulated by an inbound spells packet is `(Likely)` — inferred from the registered event name plus the established readers, not traced end to end.

## The quest log: a denormalized mirror, rebuilt from the player object

The quest log answers the same problem with a different container, because its access pattern is different again. The UI iterates the quest log *in order* ("how many entries, give me entry 0, entry 1…") and separately asks *by quest id* for static facts about a quest. Those are two different lookups, and the client keeps two different structures, plus a third for live objective counters.

### The three stores

The headline finding is that the active quest log is **not read live out of the player object's update fields by the C-APIs.** It lives in a dedicated client-side **mirror**: a fixed 175-entry array of fixed-size records, with a separate live entry count. This is the index-keyed store: the UI reads entry N, so the mirror is an array indexed by N, and the quest-log-entry-count call simply returns the count global. The per-entry record holds the quest's identity and its display flags: a quest id, order keys, a level, a state byte, and two flag bytes (one bit of which marks a header row rather than a real quest). The record deliberately holds *no live objective counters*; it is identity plus display state.

The second store is the **quest-definition cache**: a hash table keyed by quest id, holding the static per-quest *definitions* (title, objective text, suggested group size, level) that come from standing data, not from player state. The quest-id-keyed C-APIs (suggested group size, quest type, and so on) bypass the mirror entirely and read here. On a miss, the cache queues a request to the server for the missing definition. This is the by-id store, shaped for exactly those by-id queries.

The third store is a flat **objective-progress array** (up to a thousand fixed-size records keyed by a global objective index) holding the live fulfilled counts and per-objective state. This is where "3 of 10 wolves slain" actually lives.

So a full quest-log read is a **join across three stores**: the mirror gives identity and order, the quest-definition cache gives the static definition, and the progress array gives the live counts. The quest-info call reads the mirror entry by index, then re-keys into the quest-definition cache by the entry's quest id to pull the definition; the quest-objectives call reads the progress array and joins it against the quest-objective standing data table. The denormalization is the point: each store is shaped for one of the three lookups the UI performs.


### The producer: Rebuild

A mirror is only useful if something keeps it in sync, and that something is the quest-log object's rebuild routine. It is the producer that fills the mirror from the authoritative source — the player object's own quest field block:

```
rebuild_quest_log():
    player = resolve_player_object()        # AT-gated object-handle resolver
    clear(mirror)                            # zero all 175 entries
    entry_count = 0

    for i in 0 .. 174:                       # fixed loop over the player's quest slots
        slot = player.quest_field_block[i]   # one quest slot, read from update fields
        add_entry_from_object_field(slot)    # resolve quest id, definition-cache lookup,
                                             # and if it's a real tracked quest,
                                             # append a mirror entry + increment count

    for each dynamic_quest on player:        # a second, variable-length pass
        add_entry_from_object_field(..., is_account = true)

    fire_quest_events()                      # via the event-bus dispatcher
```

Rebuild clears the mirror, resets the count, walks a fixed 175-slot loop reading each quest slot straight out of the player object's field block, and for each real tracked quest appends a mirror entry and increments the count. A second pass handles the dynamic account-quest array. When done, it fires the per-quest UI events through the event-bus dispatcher. Rebuild re-runs whenever quest state changes: it is called from the objective-progress delta handler when a tracked change arrives, and it guards against re-entrancy with an in-progress depth counter so nested changes collapse into one rebuild.

The quest-log-changed event is the one the UI listens for. The single reference to the quest-log-changed event name is in an event-name *registration* table, not a firing site (Certain). The actual emission is the ordinary event-bus publish inside Rebuild and the objective handlers. **The event emission is understood**; it is an ordinary publish.

### Where the one wall is

This is the subsystem's cleanest lesson about where live and derived state meet. The mirror, its layout, the count, the quest-definition cache, the progress array, and the entire C-API read path are **all established** (Certain); none of them touch the object-update reflection machinery. The one place the shared object-update-message wall is touched is the *producer's source*: Rebuild reads the player object through the same AT-gated resolver the update-packet chapter flagged, and the player's quest field block is itself written by the object-update message through the runtime-installed component mutator, the same wall as a unit's health. That specific mutator is runtime-installed by design; it is the shared wall, covered in the update-packet chapter, and the quest-log model proper sits entirely clear of it.

Two things stay soft here. The state byte in a mirror entry (its 0/1/2 values) is `(Likely)` the client's incomplete/complete/failed quest state but is not nailed to a named enum. And the internal sub-layout of a single player-object quest slot (the eight fields beyond the quest id in each nine-dword slot) is an implementation detail beyond this discussion; the quest id is confirmed at the slot's start (Certain), but the remaining fields are consumed wholesale and largely re-derived from the quest-definition cache rather than copied, so their exact split is `(Unverified)`.

## The map: a live-versus-static junction

The map is the standout, because it is not one store read against another of the same kind. It is a clean junction between two fundamentally different kinds of data. One side is *live and constantly changing*: the player's world position. The other side is *static and immutable*: the geometry that says which patch of the world corresponds to which point on a map. A map coordinate is the product of running the first through the second.

### The two sides

The **live side** is pure object-model state. The player's world position is not a map-specific value; it is the same (x, y, z) the movement system maintains. This ties directly back to the movement-prediction chapters: the client-side integrator steps the player's position forward (`pos += v*dt`) and stores it on the mover, then a propagate routine pushes that value through the object model's two-stage GUID-to-object slot map into the world spatial index. The map C-API then reads the position back out of *that very same slot* (Certain): the reader walks an identical slot path to the one the integrator's propagate routine uses to write. The integrator writes the world slot; the map read consumes it. The number the map shows you is the number movement prediction produced.

The **static side** is three standing-data containers. The map-assignment table holds world-space region rectangles paired with mapped rectangles, the raw geometry of "this world region maps to this patch of this map." The map-record table holds the map records themselves: the parent-map hierarchy, the map type, the name (this is what the map API namespace's get-map-info call reads, and it reads *only* this, no live state). And a map manager indexes assignments per map type. These are the modern map-geometry system, identified by their reflection type-name strings; the legacy per-area map tables are gone entirely (Certain). This geometry never changes at runtime.

### The transform

The junction between the two sides is one transform. Given a live world point and a map, it finds the map-assignment whose world region contains the point, normalizes the point into that region's rectangle, and lerps the normalized coordinate into the assignment's mapped rectangle — then optionally walks up the parent-map chain, re-applying the same lerp at each level. Both the containment test and the normalize-and-lerp are established (Certain):

```
world_to_map(world_pos, map_id):
    # 1. find the assignment whose world region contains the point
    best = none
    for each assignment under map_id:          # chained-hash by area key
        region_min = assignment.region_min      # cached on the node
        region_max = assignment.region_max
        if region_min.x <= world_pos.x <= region_max.x
           and region_min.y <= world_pos.y <= region_max.y   # (+ a Z band)
            score = sqr_dist(world_pos, center(region_min, region_max))
            best = pick_closest(best, assignment, score)      # nearest region center wins

    # 2. normalize the point into the chosen region, then lerp into the mapped rect
    extent_x = best.region_max.x - best.region_min.x
    extent_y = best.region_max.y - best.region_min.y
    nx = (world_pos.x - best.region_min.x) / extent_x        # if extent is non-trivial
    ny = (world_pos.y - best.region_min.y) / extent_y        # else default to 0.5
    map_x = lerp(best.mapped.x0, best.mapped.x1, ny)         # normalized -> mapped rect
    map_y = lerp(best.mapped.y0, best.mapped.y1, nx)

    # 3. optionally walk up the parent map chain, re-lerping at each level
    return { map_coords: (map_x, map_y), map_id: best.map_id }
```

The containment test picks the assignment whose region contains the point, scoring by squared distance to the region center so the closest assignment wins when several overlap. Then the core of the whole subsystem (`normalized = (world − RegionMin) / (RegionMax − RegionMin)`, lerped into the mapped rectangle) produces the normalized 0-to-1 map coordinate and the map id. The parent-chain walk applies the same lerp ascending and its inverse descending, which is how a position in a small zone map also resolves on the continent map above it. The result is exactly what the UI wants: a map id plus normalized coordinates it can place a dot at.

The map API namespace's player-map-position and map-pos-from-world-pos calls both run this one transform core; the former feeds it the live mover position (read through the slot described above) and the latter feeds it a caller-supplied world point. The live-versus-static split is the spine: the get-map-info call reads only standing data and no live state, while the player-position APIs read both.

### Current zone, and the change event

Separately from map coordinates, the client tracks the player's current area as a small cluster of flat globals: a current area id, a parent area id, a few siblings, and pointers to the current zone-name and minimap-zone-name strings. These are flat globals precisely because they are read constantly (the current area id has dozens of readers) and are a single current value, not a collection. The position populator that feeds the transform also copies these area globals into its result, so the same area ids written on a zone change are the ones the map reports.

A change-detect routine owns the update: it compares a newly-arrived area id against the stored current one, commits the new ids and zone strings, and (only if the id actually changed) reaches the UI events dispatcher and raises the new-area zone-changed family (Certain). The compare, the commits, the string swap, and the guarded fire are all established. The driving server message is out of scope (the server is a black box), and the event names, as everywhere in the UI event model, are registered by name-to-hash and fire by numeric enum rather than by string.

### Where the walls are

Three gaps belong in the open prose rather than hidden. First, the map-assignment geometry floats are cached offsets on the assignment node (which is what the transform actually reads) (Certain), but the **raw per-column standing-data offsets** (where the map id, parent map id, area id and the rest sit as stored in the data file) go through computed-index column accessors and are an implementation detail beyond this discussion. This is the same computed-index standing-data form seen elsewhere in the networking work; it is not load-bearing for the transform, since the node caches what matters, but the non-geometry column offsets are a genuine gap. Second, the **"current map id" the UI tracks** is not one of the flat area-id globals; the numeric cluster is area/zone id, and the current map id is a field on a map-manager object whose location is `(Unverified)`. Third, the map API namespace's best-map-for-unit player worker runs into control-flow-flattened code one hop past its handler entry; by shape it is `(Likely)` the same transform returning just the map id, but that reuse is `(Unverified)`.

## How it connects

These three surfaces sit on top of machinery the book has already built. **Upstream of all three** is the object-update message and the component-reflection apply the update-packet chapter covers: the player's known spells, quest field block, and position are all authoritative state the server lands on the player object through that one uniform path. Each surface here is a reader-shaped store the client derives from that authoritative state. The quest log makes the relationship most explicit: its producer, Rebuild, reads the player object through the same AT-gated resolver, and the one wall it touches is the shared runtime-installed field mutator, the identical wall as a unit's health.

The action bar connects **downstream to the spell-cast and cooldown-prediction chapters**: its cooldown surface reads the same spell-history cache the local cast path writes a predicted value into, so the action bar is literally the UI face of the speculative-cooldown layer. And the map connects **upstream to the movement-prediction chapters** in the cleanest way of all: the integrator that predicts the player's world position writes it into exactly the object-model slot the map C-API reads, so the dot on your minimap is the output of the movement integrator run through immutable standing-data geometry. The three surfaces also all speak to the UI through the same UI event model the UI chapters describe — the action-bar-slot-changed event, the quest-log-changed event, the new-area zone-changed event — events registered by name-to-hash and fired by enum.

## What's open / the boundary

Each subsystem's store, layout, and read path are established and are the solid core of this chapter. The honest edges, per surface:

- **Action bar / spellbook:** the read path and the two stores' layouts are established from accessor code (Certain). The slot *setter* body (writing a packed entry, via the Lua place-action call or server sync), the action-bar-slot-changed firing body, and the known-spell container's insert path are implementation detail beyond this discussion. The spellbook-changed / shapeshift-override propagation *mechanism* is `(Likely)` — inferred from the registered event names plus established readers, not traced end to end.
- **Quest log:** the mirror, the quest-definition cache, the progress array, the Rebuild producer, and the C-API reads are all established (Certain). The entry state-byte enum mapping (Likely) and the internal sub-layout of a single player-object quest slot beyond the confirmed quest id (an implementation detail beyond this discussion) are not nailed down. The only wall is the shared object-update-message mutator that writes the source quest field — the same wall as health, covered in the update-packet chapter.
- **Map / position:** the world→map transform, the mover tie, the standing-data geometry split, the current-area globals, and the zone-change fire path are all established (Certain). Three gaps remain: the raw map-assignment standing-data column offsets (an implementation detail beyond this discussion), the location of the current-map-id field (a map-manager object, not a flat global; `(Unverified)`), and the best-map-for-unit player worker (one hop into control-flow-flattened code — its reuse of the main transform is `(Likely)` but `(Unverified)`).

None of these gaps changes the mechanism; they are the honest ceiling on carved or runtime-installed code.

## Design takeaway

**One authoritative state, many reader-shaped stores.** The client never forces the UI to query the player's raw update fields; for each surface it keeps a derived store whose *shape matches the query*: a flat array where the read is by slot, a hash table where the read is by id, a denormalized mirror where the read is in order, and a transform junction where a live value must be combined with static geometry. The cost is keeping each store in sync with the authoritative state behind it (a rebuild, an override re-resolve, a propagate-and-read), and the discipline of knowing which store is the source of truth and which is the convenience copy. The map is the purest expression of the idea: live position and static geometry are stored as the entirely different things they are, and only joined at the one junction that needs both.



# The Social Roster: Party, Raid, and Guild as Record Stores


*The client has to show you who is standing next to you and who shares your guild tag — two very different social groups that, underneath the UI, are the same kind of thing: a store of member records with a fixed per-record field layout, read one-based from Lua, rebuilt wholesale when the server sends news and then announced to the UI with a single fired event. This chapter is about those two rosters, what they share, and where they deliberately differ.*

## Why it exists

A player is never just a player. They are in a party of up to four, or a raid of up to forty, and they carry a guild tag that binds them to a roster that can run into the thousands. The UI needs all of this constantly: the party frames down the left edge, the raid grid, the guild window's sortable member list. Each of those surfaces wants the same shape of answer (give me member number *N*: their name, their class, their rank, whether they are online) and it wants that answer cheaply, because it asks for it over and over as the user scrolls and the server streams changes.

Mirroring a remote list poses a familiar problem: the authoritative data lives on the server, it changes without warning, and the client has to present a stable, index-addressable view of it to a scripting layer (the interface's Lua/script layer) that knows nothing about wire formats. The client solves it the same way in both cases, and that solution is the spine of this whole chapter: **a roster is a record store.** The client does not patch the store field-by-field as deltas arrive; when the server sends news, it rebuilds the store wholesale and fires a single event to tell the UI to redraw. The next section breaks that pattern into its parts; the two rosters after it are variations on it.

That shared pattern is why party/raid and guild belong in one chapter. But they are two separate subsystems with separate storage, separate code, and separate quirks, and we take them in turn: the group first, because it is the simpler store, then the guild, which carries the richer record and the more interesting architectural surprise.

## The shared pattern, stated once

Both rosters are the same machine with different parts:

- **A store:** a collection of fixed-size member records, addressed by index.
- **A one-based read:** Lua asks for member *N*; the C-API computes `N - 1`, bounds-checks it against a live count, and reads the record at that slot.
- **A wholesale rebuild on update:** when the server's roster message arrives, the store is repopulated in bulk rather than patched incrementally.
- **A fired event:** once the store is committed, the client broadcasts a UI event (the party-roster-changed event for the group, the guild-roster-changed event for the guild) to wake the UI.

The fired event is itself a recurring client idiom. UI events are not dispatched by string at fire time; the name is reduced to a 64-bit hash (the project's event-id work identifies the mechanism as a murmur3 hash of the event name), and the dispatcher carries that hash as it walks its listener list. The roster code does not special-case this; it fires through the same hashed-event machinery everything else uses.

With the pattern named, here is where the two diverge.

## The group store: one manager, two arrays

The party and raid roster is not forty scattered slots and it is not a field hung off each group member. It is a single heap object, the client's **group manager**, reachable through a process-global pointer. There is always a valid one: a static embedded instance is installed at subsystem init as a fallback, and the live heap manager takes over when you are actually grouped. (The fallback is one entry of a small, adjacent two-slot array of same-typed manager pointers, selected by a category selector (Certain); the two slots share an identical layout, so which one is active does not change how anything below reads it.)

Inside that one object are **two fixed-capacity arrays of member-record pointers** plus a handful of scalar fields:

- a **raid array** of 40 pointer slots, with its live member count and a cap of 40;
- a **party array** of 4 pointer slots, with its own count and a cap of 4;
- an **"in a raid group" flag** (a single bit), which gates whether raid tokens resolve at all;
- a **leader** section: a present-byte and a 16-byte leader GUID.

The caps are the long-standing limits (four in a party, forty in a raid) and they are baked into the code as hard clamps, not read from data.

Each member is a small heap record, under a hundred bytes. What the record actually *holds* is deliberately lean: the member's **GUID**, a **subgroup index** (which raid sub-group of eight they sit in, stored zero-based and handed to Lua one-based), and a couple of **role/flag bytes**. What it does *not* hold inline is just as telling: **name, class, and level are not fields in the record.** They are produced on demand. The name and class accessors both read the member's GUID and resolve it — class through the class-record standing data table, name through a GUID-keyed lookup — and the live level/online/dead state is pulled from the live unit object that the GUID resolves to through the client object manager. The record is an identity-plus-role stub; everything presentational is looked up fresh from the world model behind the GUID.

This is a sensible division. Name and class are stable facts the object model already knows; level and online-ness change moment to moment and belong to the live unit, not a cached roster row. Storing them in the roster record would just create a second copy to keep in sync.

### Tokens index the store directly

The `party1`..`party4` and `raid1`..`raid40` unit tokens that macros and the UI use are not a separate lookup; they index these arrays directly. The targeting resolver that parses a unit keyword does, in essence:

```
resolve_group_token(keyword, number):
    mgr = group_manager                    # or the static fallback
    idx = number - 1                       # tokens are 1-based
    if keyword == "party":
        count = min(mgr.party_count, 4)
        if idx < count:
            member = mgr.party_array[idx]
            return member.guid             # caller resolves GUID -> live unit
    elif keyword == "raid":
        if not (mgr.in_raid_flag):         # raid tokens need an active raid
            return none
        count = min(mgr.raid_count, 40)
        if idx < count:
            member = mgr.raid_array[idx]
            return member.guid
```

The token yields a GUID; the caller turns that GUID into a live object via the object manager. The sibling `partypet`/`raidpet` tokens walk the same arrays and return the member's pet instead. There is no separate store for these; the roster *is* the index.

### The read path, one-based

The Lua read API is a thin shell over the same store. The raid-roster query is the canonical example (Certain):

```
raid_roster_info(index):
    idx = index - 1                        # 1-based from Lua
    mgr = group_manager
    if idx >= mgr.raid_count: return nil    # bounds-check vs live count
    if idx >= 40: return nil                # hard cap
    member = mgr.raid_array[idx]
    name     = member_name(member)          # GUID-resolved, not inline
    subgroup = member.subgroup + 1          # stored 0-based, returned 1-based
    unit     = resolve_guid(member.guid)    # live object
    level    = unit ? unit.level : cached
    class    = class_record(member).token   # via class standing data
    online, isDead = unit.flags             # live unit flags
    role     = member.role_bytes            # role mask
    isLeader = mgr.leader_present and member.guid == mgr.leader_guid
    return name, rank, subgroup, level, class, ... , isLeader, ...
```

Every count-returning sibling reads the same manager: the group-member-count query returns the raid count, the subgroup-member-count query the party count, and the in-raid / in-party / is-group-leader checks all walk the same arrays comparing a passed unit's GUID against member GUIDs (and, for leadership, against the stored leader GUID). One store, many readers.

### The rebuild-and-fire

When a group roster update arrives, the store-commit routine (in the client's party-info module) does exactly the wholesale rebuild the shared pattern describes (Certain):

```
commit_group_roster(staged_members, n):
    for i in 0..n:
        copy staged_members[i] into mgr member record   # bulk copy, fixed stride
    mgr.raid_count = n                                   # commit the count
    extract group-mode flag into mgr flag field
    event_bus.fire(hash(party_roster_changed_event))     # wake the UI
```

The commit copies the staged member block in, writes the count, extracts the group-mode flag, and fires the party-roster-changed event through the per-object event bus by its 64-bit name-hash. The teardown confirms the ownership model from the other end: it frees each member record and then the manager block itself — a heap-owned, singleton-pointer shape with a fixed record size (Certain).

## The guild store: an array of record pointers

The guild roster is the same idea with a heavier record and one genuinely important architectural finding. The store is a **contiguous array of 8-byte pointers**, each pointing at a member record; a base-pointer global holds the array, a count global holds the live member total, and a second global holds the online count. The index is one-based from Lua exactly as the group store is: `record = store_base[(index - 1)]`.

What makes the guild interesting is the record. It is a named C++ type (a guild-roster-member-data type) and unlike the lean group-member stub, it is a wide record, well over a kilobyte. Its fields are read at fixed offsets inside the guild-roster query (Certain):

- the member **GUID** (the first field of the record, a standard 128-bit global object id);
- a null-terminated **name** string, stored inline in the record;
- **level**;
- a **class id** (fed to a class-file/token lookup) and a class/sex selector byte;
- a **zone/area id** (resolved through an area-name table);
- a **rank** key (turned into a rank index and a rank name through helper lookups);
- an **online** flag bit;
- a bounded **public note** and a bounded **officer note**, each run through a profanity filter before being handed to Lua;
- a fractional **last-online** value in days (which the last-online API decomposes into years/months/days/hours);
- **achievement points** and an achievement rank/order;
- some bookkeeping fields the writer uses as back-references when rebuilding.

So the guild record differs from the group record in kind, not just size: the guild caches the presentational data *inline* — name, class, zone, notes, achievements — rather than resolving it from a live object. That makes sense, because most guild members are offline and have no live unit to resolve against; the roster row is the only thing the client knows about them. Where the group record leans on the live world model, the guild record stands alone.

The guild-roster query returns seventeen Lua values (the long-standing interface-script tuple ending in the member GUID) read straight out of those fixed offsets after the same one-based bounds-check:

```
guild_roster_info(index):
    idx = index - 1
    if idx >= guild_member_count: return    # bounds-check vs live count
    record = guild_store_base[idx]          # array of pointers, stride 8
    if record == null: return
    return record.name, rankName(record.rank), rankIndex(record.rank),
           record.level, classDisplayName(record.classId), zoneName(record.zone),
           record.publicNote, record.officerNote, record.online, record.status,
           ..., record.achievementPoints, ..., record.guid
```

### The guild rebuild-and-fire

Ingest follows the same wholesale shape. A roster-build writer loop repopulates the pointer array, (re)allocating or resetting each record as it goes, and then (this is the tell that it is the same pattern) writes the member-count global and calls a post-rebuild notifier:

```
rebuild_guild_roster(n):
    for slot in 0..n:
        record = store_base[slot]
        if record is stale or missing:
            record = (re)alloc guild_member_record
        zero/init the record body
        store_base[slot] = record
    capacity_global = n
    member_count = n                        # the guild-member-count query reads this
    fire_trigger()                          # notify observers (incl. UI event pump)
```

The fire-trigger walks a vector of observer callbacks and invokes each; one of those observers is the UI event pump, and the dispatcher fires the guild-roster-changed event by its hashed event id, just as the group path fires its own event. Count set, event fired, UI redraws.

### The surprise: guild is not a club

Here is the architectural finding worth slowing down for. In the modern client the guild window lives inside the communities UI, and the communities UI is built on the clubs subsystem, a general "clubs" feature with members addressed by `(clubId, memberId)`, streams, tickets, and invitations. It would be reasonable to assume the guild roster is just a club under the hood.

It is not, at least not at the data layer. The guild-roster query and the guild-info API family read a **dedicated, legacy guild store** (the pointer array and count globals above) that is entirely separate code and separate storage from the clubs subsystem's member model (Certain). The clubs subsystem is a much larger, distinct namespace with a fundamentally different access shape (keyed by club and member id, not a flat one-based index). The guild is *surfaced* as a community in the UI (there is a notion of a guild's club id used for things like title-friend requests) but the long-standing roster data the game reads here is backed by the old guild store, not by the club member list. The two coexist.

The distinction is firm (Certain): distinct code, distinct backing storage. What is `(Unverified)` is *how* the legacy guild store gets populated — whether it is filled lazily from club data via the guild's club id, or from a legacy guild roster message off the wire. So the honest statement is: at the data layer the guild roster is its own store, not a club; whether a club ultimately feeds it is an open question.

### The ten-second request throttle

One concrete, fully-proven design detail rounds out the guild side: the roster request is client-side throttled to once per ten seconds. When Lua calls the guild-info API namespace's roster-request function, the request routine checks a timestamp global and only proceeds if at least ten seconds have passed since the last send:

```
request_guild_roster():
    now = current_time()
    if last_request == 0 or now >= last_request_deadline:
        resolve guild entity
        if valid:
            build request and hand to the event-bus dispatcher
            last_request_deadline = now + 10_000ms      # 10s throttle
```

This is the kind of small client-side governor that keeps a chatty UI from flooding the server — whether a user hammers a refresh button or several UI panels each ask on open, the requests collapse to at most one every ten seconds. The throttle itself is established (Certain); what the request turns into on the wire is `(Unverified)` (see the boundary below).

## How it connects

Both rosters sit between the **network layer** and the **UI**, and they lean on neighbours this book covers elsewhere. The group roster is downstream of the **world model**: its member records store GUIDs, and name/class/level are resolved through the same client object manager and class standing data table the object-model chapters describe. The roster is, in part, a set of GUIDs pointing into the live object store. Both rosters fire **UI events** by hashed name through the same event machinery the UI chapters cover, and both requests and inbound updates travel the same **event-bus dispatcher** and packet paths the networking chapters describe. The wholesale-rebuild-then-fire shape is itself the same idiom as the update-packet path, just at a coarser grain: where the object-update message reconciles one component at a time, the roster simply repopulates the whole store and fires once.

## What's open / the boundary

The stores, the one-based read paths, the layouts, the group store-commit, the guild rebuild, and the guild request throttle are all established (Certain). Three things are honestly not established:

1. **The inbound roster message decode (Unverified).** For both rosters, the code that reads the server's roster packet and fills the member records — the per-field wire-to-record deserialization — is an implementation detail beyond this discussion. For the group, it sits behind the data-table / hashed-event component dispatch (the same computed-base reflection wall as the object-update apply table): the store-commit is referenced only from data tables, and its apply/fire steps are indirect hashed vcalls. For the guild, the writer loop and single-record populate are established (Certain), but the handler that feeds them from the wire buffer sits upstream in the net recv path and is left to the reader. Either way, the exact **on-wire roster record format is `(Unverified)`**; what is established is the client-side store format and the read path.

2. **The guild request command (Unverified).** The ten-second throttle and gate are established (Certain), but the actual outbound command and payload the request becomes sit behind the shared **event-bus dispatcher**, a computed/indirect dispatch, the same shape as the game's other outbound paths. We have the request *gate*, not the request *bytes*.

3. **How the guild store is populated — club vs. legacy (Unverified).** As above, whether the legacy guild store is fed from clubs-subsystem data via the guild's club id, or from an independent legacy guild roster message, is `(Unverified)`. Resolving it would settle whether "guild = club" holds anywhere below the UI; today the established statement is only that their stores are distinct.

None of these gaps touches the core teaching of the chapter, which is fully established (Certain): two social groups, one store-shaped design — fixed-layout records, one-based reads, wholesale rebuild, fired event.

## Design takeaway

The transferable pattern is **mirror a remote list as a fixed-layout record store with a one-based read and a rebuild-then-notify update.** The client does not try to patch its rosters incrementally or to unify its two very different social groups into one abstraction; it gives each its own store, sizes the record to what that group actually needs (a lean GUID-plus-role stub for the group, a rich self-contained row for the guild), and keeps the update path dead simple: repopulate, set the count, fire one event. The variations that matter are exactly where the groups differ in the real world: the party/raid record leans on the live world model because its members are present and changing, while the guild record caches everything inline because most of its members are offline and the row is all the client has. Same machine, parts chosen to fit the job.



---

# Part XI — Patterns That Transfer

*The architectural ideas that recur beyond this one client.*



# Patterns That Transfer


*A game client is a specimen, not a special case; this chapter lifts the half-dozen structural patterns the client kept reusing and shows why each is a decision any large system eventually has to make.*

## Why the patterns matter more than the game

The earlier chapters each took one subsystem and walked how it works. Read together, though, they rhyme. The same handful of structural ideas keep reappearing across subsystems that have nothing else in common: the packet dispatcher and the user-interface tree and the object manager are solving entirely different problems, yet they reach for the same small vocabulary of solutions. That is not coincidence, and it is not specific to a game. It is what happens when a large, long-lived system is built by people who have met the same pressures before: certain shapes recur because the pressures recur.

This chapter is for the reader who will never touch this particular binary but will build or inherit *some* large system. The patterns below are the transferable residue of the whole book, each one a decision the client made, a trade-off it accepted, and a reason the same decision keeps getting made elsewhere. None of them is exotic. Their value is in seeing a mature, shipped, heavily-used codebase commit to them under real constraints, and understanding *why* it was the right commitment.

## Self-describing components over a central index

The first pattern is the one the packet dispatcher taught, and it is the most counterintuitive. The client receives hundreds of distinct message types off the network, and every one of them needs to reach the right subsystem's handler. The obvious design is a central lookup table: one big map from message type to handler, consulted on every inbound message. The client did not do that. Instead, each subsystem registers its *own* small table of the messages it cares about, and the dispatch fabric walks those self-describing per-subsystem components rather than consulting one global index.

The trade-off is explicit and worth naming. A single central table is marginally faster to consult and trivially easy to dump — you can read the whole routing map in one place. Self-describing components give that up: the routing map is scattered across every subsystem, and reconstructing the complete picture means finding and reading each component's registration. What they buy in return is decoupling. A subsystem owns its own message set; adding, removing, or changing the handling of a message touches only that subsystem's component, never a shared table that every other subsystem also depends on. In a codebase worked on by many hands over many years, that locality is worth far more than the small cost of not having one central map.

```
# central-index design (what the client did NOT do):
dispatch(msg):
    handler = global_table[msg.type]   # one shared map, everyone edits it
    handler(msg)

# self-describing-components design (what the client DID):
dispatch(msg):
    for component in registered_components:   # each subsystem owns one
        if component.claims(msg.type):
            component.handle(msg)              # exactly one claims it
            return
```

The lesson transfers directly: when many independent parts of a system need to be routed to, ask whether a central index is actually buying you anything beyond lookup speed, and whether that speed is worth coupling every part to a shared structure. Often the self-describing version, each part declaring what it handles, ages far better. The one cost is that there is no single map to read at a glance; that is a real cost, but it is the maintainer's gain, which is usually the right way round.

## Handle indirection with a generation check

The second pattern is how the client refers to the things in its world without ever following a dangling pointer. The world model is full of objects that come and go — units, players, items — and server messages refer to them by a long, stable name. The naive implementation hands out raw pointers to those objects and hopes nothing refers to one after it has been freed. The client instead puts a layer of indirection in the middle: references are not pointers but *handles*, and a handle is resolved through a slot map, with a generation counter that catches the stale case.

The mechanism is simple and extraordinarily robust. Objects live in slots. A handle carries both a slot index and a generation number. When you resolve a handle, you check that the generation stored in the slot still matches the generation in the handle; if the slot has been recycled for a new object since the handle was minted, the generations differ and the resolution safely fails instead of handing back a pointer to the wrong thing.

```
resolve(handle):
    slot = slots[handle.index]
    if slot.generation != handle.generation:
        return NULL          # the object this handle named is gone; fail safe
    return slot.object

free(handle):
    slot = slots[handle.index]
    slot.generation += 1     # every past handle to this slot is now stale
    recycle(slot)
```

Freeing an object bumps the slot's generation, which instantly invalidates every handle that ever pointed at it: no need to find and null out the references, because the generation check does it lazily at resolve time. This is the use-after-free problem solved structurally rather than by vigilance. The pattern appears wherever a system hands out references to objects with independent lifetimes — entity systems, resource managers, any arena of recyclable things — and it is one of the most reliably good decisions in systems design, because it converts a class of catastrophic, intermittent bugs into a clean, checkable failure. The client's object model rests entirely on this: it turns a server's name for a thing into a live pointer, cheaply and without ever following a stale one.

## One shared hash primitive

The third pattern is almost boring, which is the point. The client is full of hash tables — keyed by identifiers, by names, by composite keys — and they overwhelmingly share *one* hash algorithm: the finalizer from a well-known 64-bit hash function, used again and again across unrelated subsystems. There is a second, 32-bit member of the same family for narrower keys, and a separate algorithm reserved for one specific job (machine fingerprinting), but the dominant story is a single primitive reused everywhere.

Two things make this worth calling out. First, the engineering discipline it represents: rather than every subsystem inventing its own hashing, the codebase settled on a small, shared, well-understood set and stuck to it. That is the unglamorous kind of consistency that makes a large system coherent: one correct implementation, reused, instead of a dozen slightly-different ones, each with its own subtle bias. Second, a shared primitive is a *signature*. The two constants that define that hash family are, for practical purposes, unique to it; wherever they appear, the surrounding structure is a keyed table. A single primitive, used everywhere, makes every one of its uses recognizable at once.

The transferable lesson has two faces. For the builder: pick one good hash, implement it once, and resist the pull to reinvent it per subsystem, because the consistency pays off in correctness and in every future reader's comprehension. For anyone coming to the system later: a reused primitive is the cheapest possible lever, because recognizing it once lets you recognize every instance of it, and a widely-reused primitive turns "what is this structure" into "oh, it is one of *those*" across the whole system.

## Sticky value-marking: taint as a worked example

The fourth pattern is the one the scripting guard taught, and it is more general than the security problem it solves there. The client has to let untrusted code run against the same objects as trusted code, and it has to stop the untrusted code from making certain decisions, without being able to simply refuse to run it. Its answer is to *mark the values* rather than gate the callers: a value touched by untrusted code is given a sticky mark, the mark travels with the value as it is copied and combined, and the operations that matter refuse a marked value at the point of decision.

The generality is the point. "Mark a value with where it came from, propagate the mark through everything that derives from it, and check the mark at the boundary that cares" is a pattern that shows up far beyond scripting security: in information-flow tracking, in data-provenance systems, in anything that needs to answer "is this value trustworthy for *this* use" at the moment of use rather than at the moment of origin. The two hard parts are the two the client has to get exactly right: the mark has to get onto the right values in the first place (at every point where untrusted code can introduce a value), and it has to be genuinely *sticky*, never quietly falling off when a value is copied, combined, or passed through a helper. A mark that leaks off is worse than no mark, because it gives false confidence.

```
# the sticky invariant, abstracted from the guard:
on untrusted_write(value):
    value.mark = TAINTED            # introduce the mark at the source

on derive(result, inputs):
    result.mark = OR(i.mark for i in inputs)   # the mark propagates, never drops

on protected_action(value):
    if value.mark == TAINTED:
        refuse()                    # check at the decision point, not the origin
```

The client's version has real subtleties the dedicated chapters cover, including the exact polarity of the enforcement branch. But as a *pattern*, the shape is clean and portable: provenance as a sticky property of values, checked where it matters. Any system that has to reason about "where did this come from, and is it allowed *here*" can borrow the shape wholesale.

## Pool-and-recycle allocation

The fifth pattern is how the client gets its memory for the objects it creates and destroys constantly. Interface objects, in particular, are churned through at high rates as the UI is built and torn down. Rather than go to a general heap for each one — paying the general allocator's cost and fragmenting its arena on every create and destroy — the client acquires a fixed-size block from a dedicated pool, places the object into it, and on destruction *recycles* the block back to the pool's free list rather than returning it to the heap. The pool grows by acquiring slabs from a tagged backing allocator only when it runs dry.

This is the classic pool allocator, and the client's commitment to it is thorough: there is a fixed-block pool sitting on top of a tagged general heap, so that the hot path of create-and-destroy never touches the general allocator at all, while the pool's own growth is tagged for accounting. The trade-off is the standard one: a pool trades generality for speed and locality. It only serves objects of a fixed block size, and it holds onto memory that a general heap would have returned; in exchange, allocation and deallocation on the hot path become near-trivial, and the churn no longer fragments the main heap.

The pattern transfers to any system with a high-churn population of same-sized objects: connections, events, particles, cells, nodes. The decision to make is whether a given object population is hot enough and uniform enough to justify a dedicated pool, and the client's answer — yes for the objects the UI creates and destroys constantly — is the textbook case. A related discipline travels with it, and the client takes it seriously: because pooled and tagged memory makes leaks easy to lose track of, nearly every destructor in the client calls a leak-accounting checkpoint that charges the freed bytes back against a per-tag table. That is the unglamorous other half of a serious allocation strategy, the instrumentation that tells you, later, whether the strategy is actually holding.

## The evidence split, as a pattern for readers

The last pattern is not one the client embodies; it is one that *understanding* the client embodies, and it generalizes to anyone who ever has to make sense of a system they did not build. The distinction is between two kinds of evidence: structural evidence (the design as it stands) answers *what the system can do*, while runtime evidence (an observation of one execution) answers *what it did on that occasion*. The two are different kinds of knowledge, they fail in opposite directions, and the discipline of knowing which one you are holding is as valuable for a profiler, an operator, or a debugger as for anyone mapping an unfamiliar system.

The transferable form is a question to ask of any claim about a system you are investigating: *is this a property of the design, or a property of this run?* "The service retries three times" might be either: the retry loop is in the design (structural, universal), but "it retried twice before succeeding" is this run (observed, particular). Confusing the two produces the two classic errors: asserting a universal from a single observation ("it never does X, I didn't see it"), or treating a structural fact as if it needed to be observed to be known. The lesson is portable to any debugging session: match your evidence to your question, and never let a sample masquerade as a proof about all behavior.

## What the patterns have in common

Step back from the six and a single theme connects them. Every one is a decision to pay a small, visible cost now to avoid a large, diffuse cost later. Self-describing components cost the outside reader a central map and pay the maintainer decoupling. Handle indirection costs a generation check on every resolve and pays the elimination of a whole class of use-after-free bugs. One shared hash costs a little flexibility and pays coherence and recognizability. Sticky value-marking costs the propagation machinery and pays a defensible answer to "is this allowed here." Pooling costs generality and pays hot-path speed without fragmentation. And the evidence split costs the discipline of always asking which kind of knowledge you hold, and pays never asserting a falsehood with confidence.

That is what a mature system looks like from the inside: not cleverness, but a consistent willingness to take the trade-off that ages well. The client is a game, and a defended one, and twenty years old in its bones, yet the patterns it reused are the patterns any large system reaches for, because the pressures that produce them are not about games at all. Having seen them in one demanding specimen, a reader should recognize them everywhere, which is the entire point of studying one system this closely.
