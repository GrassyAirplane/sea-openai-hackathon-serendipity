# User agent

The shared design contract for representing a person in Serendipity. This folder documents the target context model and collection workflow; it is not an implemented agent backend. The clickable Next.js prototype lives in `../euan/`.

## Read in this order

- [Context model](CONTEXT_MODEL.md): the information an agent can know, provenance, visibility, and lifetime.
- [Collection and agent behavior](COLLECTION_AND_BEHAVIOR.md): how interviews, check-ins, connected sources, simulation, and feedback use that context.
- [Synthetic example](example-context.json): a fictional snapshot illustrating the proposed shape; not real user data or a formal JSON Schema.
- [Implementation plan](../euan/USER_AGENT_PLAN.md): Fable-reviewed sequencing and team integration proposals.

## Product definition

One person has one persistent user agent. The interview, daily conversation, and World Box are interfaces to its shared memory. The agent represents what the user has actually expressed; it is not a complete psychological replica and must not pretend to encapsulate everything a person is.

The agent explores possible social opportunities, answers supported questions, asks useful clarifications, and hands candidate plans to the orchestrator. The person chooses real-world participation.

## Current implementation versus target

The euan prototype implements the UI flow, local browser persistence, editable profile notes and sharing toggles, a short sample interview, daily intention, illustrated simulation controls, clarification, sample invitation decisions, and reflection. Its outputs are seeded or templated. There is no live model extraction, server-side memory, authentication, autonomous multi-user runtime, external connector, real messaging, calendar write, or booking.

## Team boundaries (proposed, to agree)

Zoe owns interview and post-interview experiences; Ryan gathers interview material. Euan owns context ingestion/extraction, memory projections, daily check-ins, and user-agent decisions. Kyle owns the authoritative world state, tick driver, venue data, and cross-user orchestrator, with Euan contributing World Box integration. Euan is the proposed single writer to personal memory. All services receive only the projection they require.

## First useful proof

Use a seeded three-agent mamak scene. Run it twice with the same seed and one changed check-in answer. Show that the agent selects a different social setting and can trace that decision to the user's words. An unknown hiking preference generates a clarification instead of a fabricated answer. Simulation history never becomes personal biography.
