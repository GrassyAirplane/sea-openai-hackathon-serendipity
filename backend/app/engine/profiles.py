"""Validate the intake JSON before creating a run."""

import json
from dataclasses import fields
from pathlib import Path
from typing import get_origin

from .schemas import Persona


def load_personas(path):
    rows = json.loads(Path(path).read_text(encoding="utf-8"))
    return parse_personas(rows)


def parse_personas(rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("Persona file must contain a nonempty JSON array")
    people, seen = [], set()
    for index, row in enumerate(rows, 1):
        try:
            person = Persona(**row)
        except TypeError as exc:
            raise ValueError(f"Persona {index}: {exc}") from exc
        for field in fields(person):
            value = getattr(person, field.name)
            expected = get_origin(field.type) or field.type
            valid = type(value) is expected
            if valid and expected is list:
                valid = all(isinstance(item, str) for item in value)
            if valid and expected is dict:
                valid = all(isinstance(k, str) and isinstance(v, str) for k, v in value.items())
            if not valid:
                raise ValueError(f"Persona {index}: invalid {field.name}")
        if not person.id.strip() or person.id in seen:
            raise ValueError(f"Persona {index}: blank or duplicate resident ID")
        seen.add(person.id)
        people.append(person)
    return people
