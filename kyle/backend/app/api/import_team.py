"""Send the approved parts of a local team export to Worldbox."""

import argparse
import json
from pathlib import Path
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from ..worldbox import DATA
from .team import BRIEF_FIELDS, require


def interview_payload(record, participant):
    brief = {k: record[k] for k in BRIEF_FIELDS}
    return brief["agentId"], "zoe-interview", dict(brief=brief, participant=participant)


def context_payload(snapshot):
    projection = snapshot["shareable_projection"]
    require(snapshot["user_id"] == projection["user_id"] and snapshot["revision"] == projection["profile_revision"],
            "Projection identity or revision differs from snapshot")
    active = snapshot["permissions"]["agent_active"]
    if active is False:
        projection = dict(projection, facts=[])
    return snapshot["user_id"], "agent-context", dict(agent_active=active, shareable_projection=projection)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8767)
    parser.add_argument("--token-file", type=Path, default=DATA / "private-intake/service-token")
    sub = parser.add_subparsers(dest="source", required=True)
    zoe = sub.add_parser("zoe")
    zoe.add_argument("record", type=Path)
    zoe.add_argument("participant", type=Path)
    sub.add_parser("euan").add_argument("record", type=Path)
    args = parser.parse_args()
    try:
        record = json.loads(args.record.read_text())
        if args.source == "zoe":
            pid, suffix, payload = interview_payload(record, json.loads(args.participant.read_text()))
        else:
            pid, suffix, payload = context_payload(record)
        require(isinstance(pid, str) and re.fullmatch(r"[A-Za-z0-9_-]{1,64}", pid), "Invalid participant ID")
        req = Request(f"http://127.0.0.1:{args.port}/v1/profiles/{pid}/{suffix}",
                      data=json.dumps(payload).encode(), method="PUT", headers={
                          "Content-Type": "application/json", "Authorization": "Bearer " + args.token_file.read_text().strip()})
        with urlopen(req, timeout=10) as response:
            draft = json.load(response)
        print(json.dumps(dict(id=pid, revision=draft["revision"], confirmed=draft["profile"]["matching_opt_in"])))
    except HTTPError as exc:
        parser.exit(1, f"Worldbox HTTP {exc.code}: {exc.read(1500).decode()}\n")
    except (KeyError, TypeError, ValueError, OSError, URLError) as exc:
        parser.exit(1, f"Import failed: {exc}\n")


if __name__ == "__main__":
    main()
