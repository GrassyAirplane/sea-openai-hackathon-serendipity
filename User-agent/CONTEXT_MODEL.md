# Person context model

Status: proposed integration contract, version 0.1. Fields are optional unless needed for a particular action. Unknown is a valid value; absence never means a negative preference.

## Context layers

| Layer | Capture | Typical lifetime | How the agent uses it |
| --- | --- | --- | --- |
| Identity and presentation | Chosen name, pronouns if volunteered, language, timezone, avatar | Until corrected | Address the person and present their chosen identity |
| Connection intent | Friendship, romance, openness, relationship goals, preferred pace | Reconfirm when relevant | Select appropriate opportunities without promising compatibility |
| Values | What matters to them, how they want to treat others, examples in their own words | Relatively stable, revisable | Ask better questions and support explainable suggestions |
| Interests | Activities, foods, topics, places, curiosity, things they want to try | Revisit over time | Find supported common interests and suitable venues |
| Social preferences | Group size, noise, familiarity, conversation style, spontaneity | Context-dependent | Choose a social setting rather than assign a fixed personality type |
| Lifestyle and routines | Volunteered routines, typical free periods, practical habits | Review periodically | Suggest plausible opportunities without inferring exact whereabouts |
| Boundaries and dealbreakers | Topics not to share, activities to avoid, desired interaction limits | Active until changed | Filter actions before scoring opportunities |
| Practical constraints | Travel radius, accessibility requirements if volunteered, budget band, timing | Until changed or expired | Check feasibility; disclose constraints only as explicitly permitted |
| Today's state | Energy, mood in the user's words, intention, current availability, preferred activity | Explicit expiry, usually that day | Adapt the current run without rewriting long-term identity |
| Real feedback | Attended or did not attend, enjoyment, reasons, what to change | Event record; derived preferences require evidence | Learn from actual experience without inventing attendance |
| Knowledge gaps | Unanswered topics and conflicting or stale information | Until resolved or irrelevant | Ask only questions that matter for the current decision |
| Permissions | Agent active/paused, permitted sources, allowed actions, category sharing, deletion requests | Immediate policy state | Determine what may be read, used, shared, retained, or acted on |

Avoid mandatory demographic profiling. Age eligibility and any romance-specific consent constraints must be explicitly designed before a real dating deployment; the prototype does not establish eligibility. Do not infer sensitive traits from names, photos, purchases, location, or conversation style. Do not store credentials in person context.

## Each memory needs evidence

A memory contains `memory_id`, `topic_tag`, typed `value`, `origin`, `status`, `source`, `created_at`, optional `expires_at`, `visibility`, and optional `superseded_by`. Sources contain a message/event ID and the supporting quote or authorized imported field. Avoid copying an entire private transcript when a minimal supporting span suffices.

- Origins: `user_statement`, `authorized_import`, or `inference`. Simulated events are excluded from this type.
- Status: `stated`, `pending_review`, `confirmed`, `superseded`, or `deleted`. An inference cannot become confirmed merely through repetition by other agents.
- Visibility: `private` by default; `shareable` only after explicit user choice for the relevant scope/category. Revocation invalidates generated projections and pending decisions.
- Expiry: expired state cannot drive a fresh invitation. Imported free/busy slots and the simulation clock must retain timezone-aware timestamps.
- Corrections: newest explicit correction takes precedence, with an audit link to the superseded record. Delete or minimize old evidence according to retention choices; an audit record must not defeat a deletion request.

State confidence as stated/inferred/unknown initially. Do not present arbitrary numeric certainty as psychological measurement. One answer is evidence for a contextual preference, not a permanent label.

## Controlled vocabulary

Start with shared tags for `interest.mamak`, `interest.food`, `interest.walking`, `interest.hiking`, `interest.books`, `interest.board_games`, `social.group_size`, `social.noise`, `social.familiarity`, `social.pace`, `intent.connection`, `today.energy`, `today.activities`, `availability.windows`, `constraint.travel`, `constraint.budget`, `boundary.activities`, and `boundary.sharing`. Extend through a versioned registry agreed with Zoe and Kyle.

Use explicit types and values: group size is a range or named category, availability is an array of zoned time intervals, interests include likes/dislikes/curious/unknown. Preserve free-text nuance and evidence alongside those values. A keyword mention does not establish an interest: “I hate hiking” must not become a hiking affinity.

## Separate projections

1. OwnerView: editable memory, quotes, tentative interpretations, gaps, sharing, and activity explanations; available only to the owner.
2. DecisionView: minimal private preferences and constraints needed for action selection. It does not generate peer-facing prose.
3. ShareableProjection: opted-in facts only, with public-safe evidence references. This is the only personal context used to generate peer messages or public opportunity reasons.
4. Orchestrator constraints: independently authorized feasibility data, such as free/busy overlap, if needed. Do not send private transcripts or expose a private reason to another participant; return a generic ineligible result when a private boundary blocks an action.
5. SimulationHistory: virtual movements, utterances, and encounters in a separate namespace. Never merge it into real experiences or infer user attraction from it.

The owner should be able to inspect why a decision happened without exposing hidden reasoning traces or another person's private notes. An empty ShareableProjection permits non-disclosing exploration, not fabricated disclosures.

## Robustness criteria

Context is sufficient for a specific action when the required evidence is current, allowed, and unambiguous. Do not use a global “profile complete” percentage as proof that the agent understands someone. Track missing prerequisites by action. For example, a mamak invitation needs an appropriate intent, compatible social setting, current availability, feasible constraints, and permission to participate; it does not need every life-history detail.

Represent exceptions: “usually quiet, but happy in a big group with friends.” The agent should ask about the situation instead of compressing that into “introvert.” Plans remain tentative if required information is unknown.
