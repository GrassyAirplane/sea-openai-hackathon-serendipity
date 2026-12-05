"""Normalize the interview brief and the user agent's shareable projection at intake."""

from datetime import datetime, timezone
import re


def require(ok, message):
    if not ok:
        raise ValueError(message)


def strings(value):
    require(isinstance(value, list) and len(value) <= 40 and
            all(isinstance(s, str) and 0 < len(s.strip()) <= 160 for s in value),
            "Expected a list of short text entries")
    return list(dict.fromkeys(s.strip() for s in value))


BRIEF_FIELDS = ("agentId", "approvedAt", "summary", "requirements", "preferences", "flexibility", "unknowns")


def approved_brief(pid, brief):
    require(isinstance(brief, dict) and set(brief) == set(BRIEF_FIELDS),
            "Send the approved brief fields only. Exclude the selfie, transcript and evidence excerpts.")
    require(brief["agentId"] == pid, "Brief agentId must match the profile URL")
    require(isinstance(brief["approvedAt"], str), "Expected approvedAt timestamp")
    try:
        when = datetime.fromisoformat(brief["approvedAt"].replace("Z", "+00:00"))
        require(when.tzinfo is not None, "Expected timezone")
    except ValueError:
        raise ValueError("approvedAt must be an ISO timestamp with timezone") from None
    summary = brief["summary"]
    require(isinstance(summary, str), "Expected a brief summary")
    clean = dict(agentId=pid, approvedAt=when.astimezone(timezone.utc).isoformat(), summary=summary.strip())
    for field in ("requirements", "preferences", "flexibility", "unknowns"):
        items = brief[field]
        require(isinstance(items, list) and all(isinstance(s, str) for s in items),
                f"Expected a list of strings for brief.{field}")
        clean[field] = list(dict.fromkeys(s.strip() for s in items if s.strip()))
    return clean


def agent_context(pid, body):
    require(set(body) == {"agent_active", "shareable_projection"} and type(body["agent_active"]) is bool,
            "Send agent_active and shareable_projection only")
    projection = body["shareable_projection"]
    require(isinstance(projection, dict) and set(projection) == {"user_id", "profile_revision", "facts"}
            and projection["user_id"] == pid, "Expected a shareable projection for the profile URL")
    version, facts = projection["profile_revision"], projection["facts"]
    require(type(version) is int and version >= 1, "Expected positive integer profile_revision")
    require(isinstance(facts, list) and len(facts) <= 40, "Expected up to 40 shareable facts")
    out = []
    for fact in facts:
        require(isinstance(fact, dict) and set(fact) == {"topic_tag", "preference", "public_evidence_id"},
                "Expected topic_tag, preference and public_evidence_id for each fact")
        tag, pref, ref = (fact[k] for k in ("topic_tag", "preference", "public_evidence_id"))
        require(isinstance(tag, str) and re.fullmatch(r"interest\.[a-z0-9][a-z0-9_-]{0,79}", tag),
                "Supported topic tags begin with interest.")
        require(pref in ("likes", "dislikes", "neutral"), "Unsupported interest preference")
        require(isinstance(ref, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,160}", ref), "Expected public evidence ID")
        require(all(f["topic_tag"] != tag for f in out), "Duplicate interest topic")
        out.append(dict(fact))
    return dict(agent_active=body["agent_active"], profile_revision=version,
                facts=sorted(out, key=lambda f: f["topic_tag"]) if body["agent_active"] else [])
