"""Local release probe, supplied on stdin to the selected offline API image."""

import json
import sys
from collections.abc import Callable
from uuid import UUID

from alembic.config import Config
from alembic.script import ScriptDirectory
from pydantic import ValidationError

from dante.modules.chat.presentation import Record, stored


def verify(scripts: ScriptDirectory, read: Callable[[str], Record]) -> None:
    head = scripts.get_current_head()
    if not head or not any(
        step.revision == "20261228_237" for step in scripts.iterate_revisions(head, "base")
    ):
        raise SystemExit("Missing Home memory migration")

    # Use wire data independent of the installed model's defaults. An old
    # consumer may silently ignore a new restriction instead of rejecting it.
    refs = [str(UUID(int=n)) for n in range(1, 9)]
    witness = {
        "id": refs[0],
        "turn": refs[1],
        "view": refs[2],
        "revision": 2,
        "page_ref": refs[3],
        "ordered_options": refs[4:6],
        "event_ref": refs[6],
    }
    for fixture in (
        {"version": 1, "events": []},
        {"memory_boundary": "next", "summary_excluded": True},
        {"memory_boundary": "excluded", "summary_excluded": True},
        {"period_witness": witness, "events": []},
        {"quantity_basis": refs[7]},
        {"quantity_reply": refs[6]},
        {"habit_basis": refs[5], "declaration_revision": refs[4]},
    ):
        result = read(json.dumps(fixture))
        encoded = json.loads(result.model_dump_json())
        if any(encoded.get(key) != value for key, value in fixture.items()):
            raise SystemExit("Home record was not preserved")
    try:
        read('{"unknown_future":true}')
    except ValidationError:
        return
    raise SystemExit("Unknown Home data accepted")


if __name__ == "__main__":
    verify(ScriptDirectory.from_config(Config(toml_file="pyproject.toml")), stored)
    sys.stdout.write("HOME_READER_OK\n")
