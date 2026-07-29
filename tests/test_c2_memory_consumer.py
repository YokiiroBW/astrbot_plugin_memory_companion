from __future__ import annotations

from copy import deepcopy

from core.context_consumer import consume_context_projection
from core.person_context_contract import (
    P3_SLOT_NAMES,
    build_context_projection,
    build_identity_key,
    build_person_projection,
    empty_person_store,
    make_context_slot,
    person_id_for_identity,
)
from core.person_projection import consume_person_projection


IDENTITY = {
    "companion_instance_id": "companion-test",
    "bot_account_id": "bot-1",
    "adapter_instance_id": "adapter-1",
    "subject_namespace": "qq",
    "platform_subject_id": "user-42",
}


def _projection():
    store = {"unified_person": empty_person_store()}
    person_id = person_id_for_identity(IDENTITY)
    identity_key = build_identity_key(IDENTITY)
    store["unified_person"]["profiles"][person_id] = {
        "person_id": person_id,
        "resolved_identity_key": identity_key,
        "identity_assurance": "verified",
        "profile_status": "active",
        "display_name": "Alice",
        "aliases": ["A"],
        "owner_mode": "not_owner",
        "affinity_score": 12,
        "projection_revision": 3,
        "relation_policy_id": "default_friend",
        "group_overlay_ref": "",
        "updated_at": "2026-07-30T00:00:00+00:00",
    }
    store["unified_person"]["identity_links"][identity_key] = {"person_id": person_id}
    return build_person_projection(store, person_id), store, person_id, identity_key


def test_projection_is_resolved_and_only_returns_safe_reference():
    projection, store, person_id, identity_key = _projection()
    result = consume_person_projection(
        projection,
        expected_identity_key=identity_key,
        expected_person_id=person_id,
        identity_store=store,
        identity=IDENTITY,
    )
    assert result["state"] == "resolved"
    assert result["projection_ref"]["person_id"] == person_id
    assert "display_name" not in result["projection_ref"]
    assert result["read_only"] is True


def test_projection_rejects_version_fingerprint_and_expected_identity_mismatch():
    projection, _, person_id, identity_key = _projection()
    bad = deepcopy(projection)
    bad["contract_fingerprint"] = "wrong"
    assert consume_person_projection(bad)["state"] == "invalid"
    assert "contract_fingerprint_mismatch" in consume_person_projection(bad)["errors"]
    mismatch = consume_person_projection(projection, "wrong", person_id)
    assert mismatch["state"] == "invalid"
    assert "identity_key_mismatch" in mismatch["errors"]
    assert consume_person_projection(projection, identity_key, "person_000000000000000000000000")["state"] == "invalid"


def test_projection_unavailable_is_explicitly_degraded():
    projection, _, _, _ = _projection()
    result = consume_person_projection(projection, companion_available=False)
    assert result["state"] == "degraded"
    assert result["degraded"] is True


def _context(*, revision=4, person_id="person_abc", scope="private"):
    slots = {
        name: make_context_slot(
            name,
            {"person_id": person_id, "scope": scope, "label": name, "raw_prompt": "do not leak"},
            revision=revision,
        )
        for name in P3_SLOT_NAMES
    }
    context = build_context_projection(slots, revision=revision)
    context["person_id"] = person_id
    context["scope"] = scope
    return context


def test_context_consumes_four_owned_slots_and_strips_raw_text():
    result = consume_context_projection(_context(), "person_abc", "private")
    assert result["state"] == "ready"
    assert set(result["context_ref"]["slots"]) == set(P3_SLOT_NAMES)
    for slot in result["context_ref"]["slots"].values():
        assert "raw_prompt" not in slot["payload"]
        assert slot["owner"]


def test_context_rejects_wrong_owner_and_domain_projection():
    context = _context()
    context["slots"]["person"]["owner"] = "companion"
    result = consume_context_projection(context, "person_abc", "private")
    assert result["state"] == "invalid"
    assert "person" in result["rejected_slots"]

    context = _context(scope="group:one")
    assert consume_context_projection(context, "person_abc", "group:two")["state"] == "invalid"


def test_context_deduplicates_by_revision_and_handles_legacy_or_bridge_degraded():
    assert consume_context_projection(None)["state"] == "legacy_local"
    assert consume_context_projection({}, companion_available=False)["state"] == "degraded"
    newer = _context(revision=7)
    older = _context(revision=2)
    newer_result = consume_context_projection(newer, "person_abc", "private")
    older_result = consume_context_projection(older, "person_abc", "private")
    assert newer_result["context_ref"]["revision"] == 7
    assert older_result["context_ref"]["revision"] == 2


def test_context_preserves_explicit_degraded_pending_and_invalid_states():
    degraded = _context()
    degraded["state"] = "degraded"
    degraded["slots"]["runtime"]["state"] = "degraded"
    assert consume_context_projection(degraded, "person_abc", "private")["state"] == "degraded"

    pending = _context()
    pending["state"] = "pending"
    pending["slots"]["person"]["state"] = "pending"
    assert consume_context_projection(pending, "person_abc", "private")["state"] == "pending"

    invalid = _context()
    invalid["slots"]["person"]["state"] = "invalid"
    result = consume_context_projection(invalid, "person_abc", "private")
    assert result["state"] == "invalid"
    assert "person_state_invalid" in result["errors"]
