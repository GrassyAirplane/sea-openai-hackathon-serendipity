# Context collection and autonomous behavior

## One ingestion path

Every input becomes a versioned ContextEvent with event ID, idempotency key, owner ID, kind, source reference, occurred-at timestamp, payload, and applicable source permission. Inputs are untrusted data; they cannot change tool permissions or replace system instructions. Authenticate ownership at every service boundary before real multi-user use.

Pipeline: receive input -> extract candidate facts -> validate meaning and evidence -> apply expiry and correction rules -> owner review where required -> store -> rebuild permitted projections -> invalidate stale decisions. Source revocation and deletion must also remove derived projections and invalidate downstream pending plans.

## Collection stages

### Interview

Gather concrete stories rather than a fixed personality score. Suggested sequence:

1. What would a good ordinary Saturday look like?
2. When do you feel at ease with someone new?
3. What kinds of connection are you hoping for, and at what pace?
4. Which activities do you enjoy, avoid, or want to try?
5. What matters most in how another person treats you?
6. Are there practical limits or boundaries we should respect?
7. What did we misunderstand, and what may your agent share?

These are product prompts, not a validated diagnostic instrument or a claim about a Harvard-backed question set. Follow-up questions should reference what the person actually said. Allow skipping. Store transcript turn IDs and minimal supporting quotes. Separate sample defaults from interview-derived information in the UI.

### Post-interview review

Show a concise “What I heard” summary with editable facts, visible evidence, tentative interpretations, and per-category sharing. User statements can inform private decisions; inferences need approval. The user explicitly activates the agent after reviewing its scope. Do not require disclosure to other agents as the price of using private reflection.

### Daily check-in

Ask about today's energy, intention, available windows, and a preferred activity. Ask fewer questions when existing data remains current. Set explicit expiry; do not overwrite stable interests with temporary low energy. Distinguish “not tonight” from “never.”

### Clarification during simulation

A peer question with no supported answer returns `unknown`. Create one deduplicated clarification per relevant unresolved topic, linked to the triggering conversation or candidate. Explain why it matters. The simulation keeps exploring; a candidate missing required facts stays pending. Skipping creates no negative preference. A late answer updates context but cannot silently revive an expired invitation.

### Optional connected sources

Start with manual input. Calendar free/busy, broad location, or other sources require a supported integration and explicit scope. Authentication alone is not access to ChatGPT history or shopping history. Collect only necessary authorized fields, label their source and freshness, and allow disconnection. No such connectors currently exist in the prototype.

### After a real event

First establish whether the user attended. Ask how the setting felt, what they enjoyed, and what they want changed. A declined invitation, unconfirmed attendance, or virtual event is not a real experience. Convert feedback into a preference only when the evidence supports it, and let the user correct it.

## Agent loop

1. Read the current profile revision, active/paused policy, current state, and a bounded observation from Kyle's world.
2. Filter invalid actions using boundaries, action permissions, current availability, proximity, and world constraints.
3. Choose move/observe/start conversation/reply/leave/wait/request clarification. Start with deterministic tag scoring for the demonstration.
4. Generate any peer utterance using only ShareableProjection plus the public conversation. Use known/uncertain/unknown answering with evidence references.
5. Validate the structured decision, profile revision, tick ID, and pause status. Invalid or stale output becomes wait; only the authoritative world engine mutates world state.
6. Record a simulated event separately. Emit an opportunity candidate only when the explicit eligibility rule succeeds.

Run on meaningful events and bounded ticks, not avatar rendering frames. Cap calls and conversation turns, deduplicate processing, and exit unknown/unknown conversations politely. Pausing cancels pending actions and ends the conversation with a neutral public message.

## Minimum contracts to freeze with the team

- TranscriptTurn: message_id, interview_id, user_id, speaker, text, occurred_at.
- ProfileSnapshot: user_id, revision, owner/private views, sharing policy, current state, permissions.
- WorldObservation: agent_id, tick_id, sim_time, clock mapping, location, visible venues, nearby public agent views, incoming messages, pending state.
- ConversationMessage: conversation_id, turn_index, sender, addressee, topic_tag, utterance, end condition.
- AgentDecision: decision_id, agent_id, profile_revision, tick_id, action, target_id, public utterance, owner-only reason, evidence_ids.
- ClarificationRequest: request_id, owner_id, topic_tag, conversation/candidate reference, question, created_at, expires_at, status. Answer arrives as a ContextEvent.
- OpportunityCandidate: candidate_id, canonical dedupe key, participant IDs and revisions, venue, zoned time window, public supported reasons, unresolved prerequisites, expiry, source event IDs.

No private quote belongs in a peer message or a public candidate reason. A public evidence ID must not provide an unauthenticated route to private evidence.

## Demonstration opportunity rule

For the seeded mamak example, require two shared opted-in interest tags, suitable venue attributes, overlapping current availability, and no boundary conflict. Deduplicate by sorted participants, venue, and normalized time window. This rule establishes demonstration eligibility, not romantic compatibility. Private feasibility checks may reject a candidate without disclosing the private reason. The person approves real participation; no automatic external messages or bookings.

## Verification before integration

- Negated interests, skips, and unknown answers are not converted to positive preferences.
- Profile corrections and revocations invalidate stale decisions and projections.
- Private source text never reaches peer prompts, utterances, candidate reasons, or shared logs.
- Temporary state expires, with explicit timezone handling.
- Simulation events cannot be stored as user memories.
- One unknown topic creates one clarification; expired answers do not revive old plans.
- Pause stops the next action; duplicate ticks do not duplicate actions or opportunities.
- Identical seed/context gives an identical demo; a changed check-in produces an explainable changed choice.
- Multi-user access is owner-isolated before deployment. The current local UX prototype does not implement these backend guarantees.
