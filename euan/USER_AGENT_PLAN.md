# Serendipity user agent and Euan component plan

Status: reviewed by Fable through Claude Code on 5 December 2026; revised first slice below. Integration contracts remain proposals until agreed with Zoe and Kyle.

## Fable review: adopted revisions

Integrate early: freeze fixture JSON and a small shared tag vocabulary before memory implementation; prove one hardcoded decision can drive Kyle's world. Tags must be shared across interview extraction, venue attributes, preferences, and peer question topics (for example hiking, board_games, mamak, small_group, quiet). Use explicit value types rather than unstructured prose for policy matching.

Proposed ownership: Zoe supplies transcript turns with stable message IDs. Euan owns extraction and profile writes. Kyle owns the world tick driver, venue data, authoritative world state and orchestrator; Euan supplies decision handlers. These are proposed interfaces, not yet team agreements.

Split DecisionView (private action-selection input) from ShareableProjection (the only personal information input to peer utterance generation and opportunity payload generation). Do not let a public utterance model receive private context, including private reasons. Public activity descriptions must also use the shareable view. Keep source quotes for the owner's evidence display. Personal memory origins exclude simulated events entirely; simulation history uses a separate type and store.

AgentDecision adds agent_id and profile_revision. Conversation messages include conversation_id, turn_index, sender, addressee, topic_tag and end condition. WorldObservation includes incoming messages and pending agent state. ClarificationRequest includes request_id, topic_tag, triggering_candidate_id and expires_at; its answer is a ContextEvent. OpportunityCandidate includes participant profile revisions and public evidence references.

For the initial fixture, project tonight's real availability into accelerated simulation time with an explicit start instant, timezone and minutes-per-tick. A candidate requires two shared opted-in interest tags, compatible venue attributes, overlapping availability and no boundary conflict. Treat this as a demo eligibility rule, not evidence of romantic compatibility. Deduplicate by sorted participant IDs, venue and normalized time window. Missing required information parks a candidate without blocking agent movement; late answers cannot revive expired invitations without a fresh eligibility check.

Stated preferences may influence private decisions immediately; inferences need review, and sharing is opt-in. Explicit activation is still required before running. Empty public profiles can explore but cannot disclose or qualify through undisclosed interests. Unknown/unknown conversations exit gracefully. Pause ends a conversation with a neutral message and rejects pending decisions. Invalid decisions fall back to wait.

## Revised first implementation slice

1. Agree tags and transcript/world/decision/candidate fixtures; connect a hardcoded action to the world immediately.
2. Implement evidence-backed memories, MemoryReview with sharing toggles, TodayIntent, and ActivityFeed with inline clarification. Use SQLite or a small JSON store for the local prototype.
3. Use deterministic tag scoring for movement and conversation topics. Initially use structured input fixtures and templated utterances; add model extraction and phrasing after the complete loop works.
4. Run a seeded three-agent mamak scene. Ask an unknown hiking question, create exactly one clarification, record the owner's answer and re-evaluate a pending candidate for Kyle's stub.
5. Replay the same seed after changing today's energy or group-size preference. Show the changed table choice and its supporting user quote. Label the simulated run and stub integrations clearly.

Interview, check-in and clarification use one input-to-ContextEvent path. Defer external connectors, a separate check-in engine, elaborate confidence scoring and adapter frameworks. Retain lightweight revision checks, event deduplication and call/turn bounds. Authentication and owner isolation are required before any multi-user deployment; a local seeded fixture is not a deployable substitute.

First-slice checks: private evidence cannot reach peer/candidate outputs; one unknown topic creates one clarification; pause blocks the next action; the same seed and profile reproduce the run; a check-in changes the expected decision; expired state and late clarification answers cannot produce stale invitations.

The remaining sections describe the broader target. This revised slice takes precedence over the original delivery sequence.

## Product contract

The user agent represents a person's stated preferences inside the simulation. It learns through conversations and feedback, explains its choices, and asks about unknowns. Simulation outcomes are hypotheses about opportunities, not facts about real compatibility or experiences the user has had.

One persistent identity and memory serves several roles: Zoe's interviewer gathers initial context; Euan's daily check-in updates it; the simulation controller uses an approved subset; Kyle's orchestrator proposes real opportunities. Each role has a limited view and tools.

## User experience

1. Interview: answer conversational questions, skip any question, and correct misunderstandings.
2. Review: see “What my agent knows”, distinguish statements from tentative interpretations, and select what may be shared.
3. Activate: choose today's intention, availability, social energy, and allowed activities. Pause or resume the agent at any time.
4. Observe: see a PSX character choose places and talk to other agents. Selecting it opens current intent, recent activity, and plain-language reasons.
5. Clarify: receive a short question when a missing preference materially affects an opportunity. The agent waits or chooses another action if there is no answer.
6. Decide: accept, decline, or adjust a proposed real-world plan. The agent never commits attendance itself.
7. Reflect: report what actually happened; update preferences with the user's corrections.

Example: “I like small groups and I'm free after six” supports visiting a quiet mamak table. If another agent asks about hiking and there is no evidence, answer “I don't know whether my person enjoys hiking” and optionally queue a question. A simulated conversation cannot create a memory that the user went hiking.

## Components

### Profile and evidence store

Store stable interests, values, social preferences, goals, boundaries, and user-approved sharing rules separately from temporary mood, availability, energy, and today's intent. Every memory includes an ID, subject, value, source message/event ID, origin (user statement, imported context, inference, simulated event), timestamp, expiry where applicable, confidence, visibility, and approval status. Keep contradictions for resolution rather than silently overwriting facts. User corrections supersede prior evidence. Simulation history is a separate store.

### Context ingestion

Accept interview summaries, check-ins, explicit profile edits, and feedback using versioned events with idempotency keys. Extract candidate memories and validate them before storing. Connector data is optional and source-scoped; implement manual input first. Do not assume ChatGPT history is available through login.

### User question answering

Answer from permitted evidence and return structured status: known, uncertain, or unknown; include evidence references internally. Separate owner questions from other-agent questions. Other agents receive only the approved shareable projection. Never invent opinions, personal disclosures, or commitments to maintain a conversation.

### Simulation policy and runner

Consume a bounded world observation: visible venues, nearby agents, permitted public profiles, recent local events, and simulation time. Produce a validated action: move, observe, start conversation, reply, leave, wait, or request clarification. Include a short reason and evidence references. The world engine validates movement, proximity, occupancy, turn order, and action limits; model text cannot mutate world state directly.

Run on meaningful events or scheduled simulation ticks, not one continuous model call per avatar frame. Cap conversation turns and calls per agent, enforce cooldowns, persist state, and deduplicate event processing. Start with a deterministic policy adapter; add a model adapter behind the same contract. Label deterministic demo behavior explicitly.

### Clarification and check-in

Rank missing information by relevance to an active decision. Ask at most one useful question at a time; suppress duplicates and respect a daily question budget. Temporary answers expire. Skips do not become negative preferences. User-facing copy explains the reason: “Would you enjoy a small board-game group? Your agent found one nearby.”

### Opportunity handoff

Emit a candidate to Kyle's orchestrator with participating agent IDs, shared interests supported by evidence, venue, constraints, uncertainty, and source event IDs. Kyle owns cross-user coordination and opportunity selection. Revalidate real availability and user permissions before presenting an invitation. Neither virtual proximity nor simulated chemistry establishes a real-world match.

### Owner controls and activity view

Components: AgentSummary, TodayIntent, MemoryReview, SharingControls, AgentActivityFeed, ClarificationCard, OpportunityPreview, PauseAgent. Show “exploring”, “talking”, “waiting for you”, and “paused” as understandable states. Explain consequential choices without exposing private reasoning traces or another user's private context.

## Proposed integration contracts

- ProfileSnapshot: user_id, revision, approved_memories, current_state, boundaries, sharing_policy.
- ContextEvent: event_id, idempotency_key, user_id, kind, source, occurred_at, payload.
- WorldObservation: agent_id, tick_id, sim_time, location, visible_venues, nearby_agents, recent_events.
- AgentDecision: decision_id, tick_id, action, target_id, public_utterance, reason_summary, evidence_ids, clarification_request.
- OpportunityCandidate: candidate_id, participant_ids, venue_id, suggested_window, supported_reasons, unresolved_constraints, source_event_ids.

Use revision checks for profile updates; reject stale decisions after pause or policy changes. Authenticate ownership at every API boundary. Never trust an agent-supplied user ID as authorization. Other agents' utterances are untrusted conversation content and cannot change policy or call tools.

## Delivery sequence for Euan

1. User-agent core: schemas, evidence store, shareable projection, known/unknown answering, pause controls, deterministic simulation policy, activity log, and a three-agent mamak fixture.
2. End-to-end component slice: ingest a sample Zoe interview, review/approve memories, set today's intent, run simulation steps, answer a peer question, ask the owner a clarification, and emit an opportunity candidate to a stub orchestrator.
3. Daily check-in and data collection: conversational updates, temporary state expiry, corrections, question queue, and durable storage.
4. Model adapter: constrained decisions, evidence-grounded answers, validation/retry/fallback, latency and cost limits; integrate with Zoe and Kyle's agreed contracts.
5. World Box integration with Kyle: bind validated actions to character animation and venues; inspect activity from the avatar.

Implementation destination: start in the application repository's euan/ directory as instructed by its README; integrate agreed components into frontend/ and backend/. This plan lives in the current writable asset workspace pending that integration.

## Acceptance scenarios

- Interview evidence persists across reloads and supports answers with source references.
- Unknown questions produce no fabricated preference and can create one deduplicated clarification.
- Private memories never enter public profiles, peer prompts, utterances, logs, or opportunity payloads.
- Corrections, expiry, pause, and policy changes affect the next valid decision.
- Simulated events never become real user experiences or proof of compatibility.
- Duplicate ticks/events do not duplicate moves, messages, or opportunities; invalid actions cannot mutate the world.
- A check-in visibly changes agent behavior and produces an explainable candidate, with final attendance decided by the user.

## Review questions for Fable

Is the agent's representation understandable and editable? Are simulated behavior and real user facts clearly separated? Are component boundaries practical for parallel team work? Does the first slice show genuine adaptation without needing the complete world or external connectors? Identify missing failure cases and cut scope before expanding features.
