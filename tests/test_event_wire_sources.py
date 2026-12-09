"""Owner serializers match frozen consumer contracts in source and installed packages."""
import json
import hashlib
from pathlib import Path

import pytest
from controlplane_events.contracts import event_schema
from event_schema_projection import generated_schema

SOURCES = json.loads(Path(__file__).with_name("event_contract_sources.json").read_text())["events"]


@pytest.mark.parametrize("event", sorted(SOURCES))
def test_every_owner_payload_projection_matches_its_versioned_schema(event):
    expected = generated_schema(event, SOURCES[event])
    assert event_schema(event) == expected, f"{event}: payload changed without a new schema version"


def test_installed_schema_matches_recorded_owner_contract():
    contract = json.loads(Path(__file__).with_name("event_contract_sources.json").read_text())
    assert contract["provenance"]["repository"] == "hyperme-sh/controlplane-events"
    for event, digest in contract["schema_sha256"].items():
        actual = json.dumps(event_schema(event), sort_keys=True, separators=(",", ":")).encode()
        assert hashlib.sha256(actual).hexdigest() == digest
