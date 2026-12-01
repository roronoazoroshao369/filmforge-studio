"""Contract tests for the unbound private approval primitive; no real issuer."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from threading import Barrier

import pytest

from app.services.directing.human_approval import (
    ApprovalDenied, ApprovalScope, HumanApprovalBoundary, VerifiedPrincipal,
)

SCOPE = ApprovalScope("project-a", "sequence-a")
DIGEST = "a" * 64


@pytest.fixture
def boundary():
    """Only this test fixture can resolve the synthetic credential strings."""
    owner = VerifiedPrincipal("owner", "session-a", "human-owner", frozenset({SCOPE}))
    identities = {
        "interactive-a": owner,
        "other-session": replace(owner, session_id="session-b"),
        "other-owner": replace(owner, principal_id="other"),
        "worker": replace(owner, kind="worker"),
        "agent": replace(owner, kind="agent"),
        "model": replace(owner, kind="model"),
        "wrong-scope": replace(owner, scopes=frozenset({ApprovalScope("project-b", "sequence-b")})),
    }
    now = [100.0]
    service = HumanApprovalBoundary(verifier=identities.get, clock=lambda: now[0])
    return service, identities, now


def test_default_disabled_even_with_owner_named_credential():
    service = HumanApprovalBoundary()
    with pytest.raises(ApprovalDenied):
        service.issue("owner", SCOPE, DIGEST)
    with pytest.raises(ApprovalDenied):
        service.consume("owner", SCOPE, DIGEST, "forged")


@pytest.mark.parametrize("credential", [None, "owner", "local-user", "worker", "agent", "model", "wrong-scope",
                                         {"actor_id": "owner", "approved": True}])
def test_issue_denies_untrusted_identity(boundary, credential):
    service, _, _ = boundary
    with pytest.raises(ApprovalDenied):
        service.issue(credential, SCOPE, DIGEST)


@pytest.mark.parametrize("digest", ["", "A" * 64, "g" * 64, "a" * 63, None])
def test_issue_rejects_noncanonical_digest(boundary, digest):
    service, _, _ = boundary
    with pytest.raises(ApprovalDenied):
        service.issue("interactive-a", SCOPE, digest)


@pytest.mark.parametrize("credential,scope,digest", [
    ("other-session", SCOPE, DIGEST),
    ("other-owner", SCOPE, DIGEST),
    ("worker", SCOPE, DIGEST),
    ("agent", SCOPE, DIGEST),
    ("model", SCOPE, DIGEST),
    ("wrong-scope", SCOPE, DIGEST),
    ("owner", SCOPE, DIGEST),
    ("interactive-a", ApprovalScope("project-a", "sequence-b"), DIGEST),
    ("interactive-a", ApprovalScope("project-b", "sequence-a"), DIGEST),
    ("interactive-a", SCOPE, "b" * 64),
])
def test_denial_does_not_consume_valid_challenge(boundary, credential, scope, digest):
    service, _, _ = boundary
    token = service.issue("interactive-a", SCOPE, DIGEST)
    with pytest.raises(ApprovalDenied):
        service.consume(credential, scope, digest, token)
    assert service.consume("interactive-a", SCOPE, DIGEST, token) is None
    with pytest.raises(ApprovalDenied):
        service.consume("interactive-a", SCOPE, DIGEST, token)


def test_forgery_and_revocation_do_not_consume(boundary):
    service, identities, _ = boundary
    token = service.issue("interactive-a", SCOPE, DIGEST)
    with pytest.raises(ApprovalDenied):
        service.consume("interactive-a", SCOPE, DIGEST, "forged")
    owner = identities.pop("interactive-a")
    with pytest.raises(ApprovalDenied):
        service.consume("interactive-a", SCOPE, DIGEST, token)
    identities["interactive-a"] = owner
    service.consume("interactive-a", SCOPE, DIGEST, token)


def test_expiry_and_new_challenge(boundary):
    service, _, now = boundary
    expired = service.issue("interactive-a", SCOPE, DIGEST)
    now[0] += 300
    with pytest.raises(ApprovalDenied):
        service.consume("interactive-a", SCOPE, DIGEST, expired)
    fresh = service.issue("interactive-a", SCOPE, DIGEST)
    assert fresh != expired
    service.consume("interactive-a", SCOPE, DIGEST, fresh)


def test_concurrent_consumption_has_one_winner_in_one_process(boundary):
    service, _, _ = boundary
    token = service.issue("interactive-a", SCOPE, DIGEST)
    barrier = Barrier(2)

    def attempt():
        barrier.wait(timeout=5)
        try:
            service.consume("interactive-a", SCOPE, DIGEST, token)
        except ApprovalDenied:
            return False
        return True

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _: attempt(), range(2)))
    assert sorted(results) == [False, True]


def test_verifier_error_fails_closed():
    def unavailable(_):
        raise RuntimeError("synthetic verifier unavailable")

    service = HumanApprovalBoundary(verifier=unavailable)
    with pytest.raises(ApprovalDenied):
        service.issue("interactive-a", SCOPE, DIGEST)


def test_no_http_surface():
    from app.main import app

    assert not any("human-approval" in path or "human_approval" in path
                   for path in app.openapi()["paths"])


def test_challenge_scope_bound_even_for_principal_authorized_to_both(boundary):
    service, identities, _ = boundary
    other = ApprovalScope("project-a", "sequence-b")
    identities["interactive-a"] = replace(identities["interactive-a"], scopes=frozenset({SCOPE, other}))
    challenge = service.issue("interactive-a", SCOPE, DIGEST)
    with pytest.raises(ApprovalDenied):
        service.consume("interactive-a", other, DIGEST, challenge)
    service.consume("interactive-a", SCOPE, DIGEST, challenge)


def test_pending_limit_never_evicts_valid_challenges(boundary):
    service, _, now = boundary
    challenges = [service.issue("interactive-a", SCOPE, DIGEST) for _ in range(128)]
    assert len(set(challenges)) == 128
    with pytest.raises(ApprovalDenied):
        service.issue("interactive-a", SCOPE, DIGEST)
    service.consume("interactive-a", SCOPE, DIGEST, challenges[0])
    service.issue("interactive-a", SCOPE, DIGEST)
    now[0] += 300
    fresh = service.issue("interactive-a", SCOPE, DIGEST)
    service.consume("interactive-a", SCOPE, DIGEST, fresh)


def test_principal_object_is_not_a_credential(boundary):
    service, identities, _ = boundary
    with pytest.raises(ApprovalDenied):
        service.issue(identities["interactive-a"], SCOPE, DIGEST)
