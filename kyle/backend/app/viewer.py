"""Serve a saved World Box day on localhost without additional dependencies."""

import argparse
import json
from datetime import date, timedelta
from itertools import islice
from urllib.parse import parse_qs, urlsplit
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .social import visible_context
from .worldbox import DATA
from .match import POLICY
from .run_logs import RUN_TYPES, run_path
from .relationships import read_timelines, resident_metrics

TEMPLATE = Path(__file__).resolve().parents[2] / "frontend" / "worldbox.html"


def resident_view(data, resident):
    """Project a presentation replay onto the encounters visible to one participant."""
    result = {key: data[key] for key in ("venues", "days", "day", "roster", "run", "run_type", "relationship_history")}
    if "layout" in data:
        result["layout"] = dict(data["layout"])
        if "residents" in result["layout"]:
            result["layout"]["residents"] = {resident: data["layout"]["residents"][resident]}
    result.update(resident=resident, ticks=[], matches=[])
    for tick in data["ticks"]:
        encounters = [
            {key: e[key] for key in ("id", "venue_id", "participants", "turns", "gpt_from_turn") if key in e}
            for e in tick["encounters"] if resident in e["participants"]
        ]
        social = {e["id"]: e["social_context"] for e in tick["encounters"] if "social_context" in e}
        for encounter in encounters:
            cue = visible_context(social.get(encounter["id"]), resident)
            if cue:
                encounter["social_context"] = cue
        visible = {resident}
        for e in encounters:
            visible.update(e["participants"])
        result["ticks"].append({
            "time": tick["time"], "tick": tick["tick"], "encounters": encounters,
            "agents": [{"persona_id": a["persona_id"], "location": a["location"],
                        **({"activity": a["activity"]} if a["persona_id"] == resident and "activity" in a else {}),
                        **({"journey": a["journey"]} if a["persona_id"] == resident and "journey" in a else {})}
                       for a in tick["agents"] if a["persona_id"] in visible],
        })
    for match in data["matches"]:
        if resident in match["participants"]:
            result["matches"].append({key: match[key] for key in
                                      ("participants", "encounters", "encounter_ids", "summary", "scenes")})
    return result


def view_data(run_id, day=1, resident=None, run_type="test"):
    directory = run_path(run_type, run_id, replay=True)
    manifest = directory / "manifest.json"
    if manifest.exists():
        meta = json.loads(manifest.read_text())
        if meta["profile_source"] == "intake":
            raise ValueError("The presentation viewer serves synthetic replays only")
        if meta["status"] != "completed":
            raise ValueError("Choose a completed replay")
    season_path = directory / "season.json"
    season = json.loads(season_path.read_text()) if season_path.exists() else None
    days = season["days"] if season else 1
    if not 1 <= day <= days:
        raise ValueError(f"Day must be between 1 and {days}")
    data = {"venues": json.loads((DATA / "city.json").read_text()), "days": days, "day": day}
    layout_path = directory / "city-layout.json"
    if layout_path.exists():
        layout = json.loads(layout_path.read_text())
        data["venues"] = layout.pop("venues")
        data["layout"] = layout
    with (directory / "events.jsonl").open(encoding="utf-8") as stream:
        if season:
            with (directory / "days.jsonl").open(encoding="utf-8") as index:
                daily = json.loads(next(islice(index, day - 1, day)))
            stream.seek(daily["offset"])
            lines = islice(stream, len(season["schedule"]))
            data.update(summary=daily, matches=daily["matches"])
        else:
            lines = stream
            matches = directory / "matches.json"
            data["matches"] = json.loads(matches.read_text())["matches"] if matches.exists() else []
        data["ticks"] = [json.loads(line) for line in lines if line.strip()]
    match_path = directory / "matches.json"
    if not match_path.exists() or json.loads(match_path.read_text()).get("policy") != POLICY:
        data["matches"] = []
        if "summary" in data:
            data["summary"]["matches"] = []
    if not data["ticks"]:
        raise ValueError("This run has no saved ticks")
    data["run"] = run_id
    data["run_type"] = run_type
    data["relationship_history"] = (directory / "relationships.json").exists()
    data["roster"] = [a["persona_id"] for a in data["ticks"][0]["agents"]]
    if resident:
        if resident not in data["roster"]:
            raise ValueError("Unknown resident in this replay")
        data = resident_view(data, resident)
    return data


def render(run_id, day=1, resident=None, run_type="test"):
    payload = json.dumps(view_data(run_id, day, resident, run_type), ensure_ascii=True).replace("<", "\\u003c")
    template = TEMPLATE.read_text()
    for filename in ("worldbox.css", "city-art.js", "kl-art.js", "relationship-view.js", "agenda.js", "worldbox.js"):
        template = template.replace("<!--" + filename + "-->", (TEMPLATE.parent / filename).read_text())
    return template.replace("<!--RUN_DATA-->", payload).encode("utf-8")


def calendar_week(directory, resident, day):
    """Read one week of one resident's schedule from the indexed replay."""
    season = json.loads((directory / "season.json").read_text())
    if not resident or not 1 <= day <= season["days"]:
        raise ValueError("Choose a resident and a day in the replay")
    layout = json.loads((directory / "city-layout.json").read_text())
    start = date.fromisoformat(layout.get("start_date", "2027-01-01"))
    monday = day - (start + timedelta(days=day - 1)).weekday()
    first, last = max(1, monday), min(monday + 6, season["days"])
    with (directory / "days.jsonl").open() as index:
        offset = json.loads(next(islice(index, first - 1, first)))["offset"]
    slots = []
    with (directory / "events.jsonl").open(encoding="utf-8") as events:
        events.seek(offset)
        for line in islice(events, (last - first + 1) * len(season["schedule"])):
            tick = json.loads(line)
            agent = next((a for a in tick["agents"] if a["persona_id"] == resident), None)
            if agent is None:
                raise ValueError("Unknown resident")
            meetings = [dict(id=e["id"], people=[p for p in e["participants"] if p != resident])
                        for e in tick["encounters"] if resident in e["participants"]]
            slots.append(dict(day=tick["day"], time=tick["time"], tick=tick["tick"],
                              planned=agent.get("planned_location"), routine=agent.get("planned_activity"),
                              actual=agent["location"], activity=agent.get("activity"), meetings=meetings,
                              booking=agent.get("booking"), invitations=[p for p in tick.get("calendar_updates", [])
                              if resident in p["participants"]]))
    return dict(resident=resident, monday=monday, hours=season["schedule"], slots=slots)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id")
    parser.add_argument("--run-type", choices=RUN_TYPES, default="test")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()
    try:
        if not args.run_id:
            args.run_id = next((name for name in ("kl_timetable", "kl_connections", "demo_run")
                                if (run_path(args.run_type, name, replay=True) / "events.jsonl").exists()), "demo_run")
        directory = run_path(args.run_type, args.run_id, replay=True)
        page = render(args.run_id, run_type=args.run_type)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Could not load replay: {exc}\n")

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            route = urlsplit(self.path).path
            if route not in ("/", "/day.json", "/relationships.json", "/calendar.json"):
                self.send_error(404)
                return
            try:
                query = parse_qs(urlsplit(self.path).query)
                day = int(query.get("day", ["1"])[0])
                resident = query.get("resident", [None])[0]
                if route == "/relationships.json":
                    ledger = directory / "relationships.json"
                    if not resident or not ledger.exists():
                        self.send_error(404)
                        return
                    result = resident_metrics(read_timelines(ledger, ledger.stat().st_mtime_ns),
                        resident, int(query.get("tick", ["1"])[0]), query.get("peer", [None])[0],
                        query.get("direction", ["all"])[0], int(query.get("offset", ["0"])[0]))
                    content = json.dumps(result).encode()
                elif route == "/calendar.json":
                    if not (directory / "city-layout.json").exists() or not (directory / "season.json").exists():
                        self.send_error(404)
                        return
                    content = json.dumps(calendar_week(directory, resident, day)).encode()
                elif route == "/day.json":
                    content = json.dumps(view_data(args.run_id, day, resident, args.run_type)).encode()
                else:
                    content = page if day == 1 and not resident else render(args.run_id, day, resident, args.run_type)
            except (OSError, ValueError) as exc:
                self.send_error(400, str(exc))
                return
            self.send_response(200)
            self.send_header("Content-Type", "application/json" if route.endswith(".json") else "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)

    try:
        with ThreadingHTTPServer(("127.0.0.1", args.port), Handler) as server:
            print(f"World Box ({args.run_id}): http://127.0.0.1:{server.server_port}", flush=True)
            server.serve_forever()
    except KeyboardInterrupt:
        pass
    except OSError as exc:
        parser.exit(1, f"Could not start viewer: {exc}\n")


if __name__ == "__main__":
    main()
