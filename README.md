# Inside an MMO Client: An Architecture

A book-length tour of how a large, long-lived MMO game client is built — its
network boundary, object and data model, memory and container design, UI and
scripting runtime, security model, latency-hiding, and the subsystems players
touch every session.

It is written as architecture, from the design side: how the pieces fit, why
they are shaped the way they are, and what a reader can carry to other systems.
Each claim carries an inline confidence marker — **(Certain)**, **(Likely)**,
or **(Unverified)** — so the reader always knows how solid a given statement is.

## Read it

**[book.md](book.md)** — the whole thing, 50 chapters in 11 parts.

GitHub renders the Markdown and the diagrams inline, so the fenced `mermaid`
flowcharts (the apply dispatch, the connection state machine, the per-frame
loop, the taint gate, and more) show as drawn diagrams, not code. Open `book.md`
in the GitHub web view for the best experience.

## The parts

1. **Why and How We Look** — the shape of a large client, and how to read this book
2. **The Engine Spine** — the frame loop and the machinery everything runs inside
3. **The Network Boundary** — bytes on and off the wire, and how they become messages
4. **The Object & Data Model** — what an entity is, how server state lands on it, where reference data lives
5. **Memory & Containers** — the allocators and data structures everything is built from
6. **The UI & Scripting Runtime** — the frame tree, the scripting bridge, click to command
7. **The Security Model** — how untrusted add-on code is kept from impersonating the player
8. **Supporting Subsystems** — the runtime services the engine leans on
9. **Hiding the Round-Trip** — acting on a local guess, reconciling with the server
10. **Reading the World Back** — the user-facing surfaces that combine everything above
11. **Patterns That Transfer** — the ideas that recur beyond this one client

## Scope

This is an account of architecture and design. Exact in-memory layouts and
on-the-wire encodings of specific fields are implementation details and are
left out where they are not needed to understand the design.
