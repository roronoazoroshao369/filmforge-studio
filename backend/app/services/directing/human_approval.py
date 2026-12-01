"""Unbound, process-local challenge primitive for the private C1 approval boundary.

No production verifier, route, receipt or persistence is provided. Only a trusted
server composition root may supply a verifier; arbitrary Python code in this
process is not an adversary this primitive can isolate. The caller must resolve
the canonical snapshot digest server-side. Do not wire this into plan writes:
challenge consumption must eventually share their durable transaction.
"""

from dataclasses import dataclass
from collections.abc import Callable
import re
from secrets import token_urlsafe
from threading import Lock
from time import monotonic


class ApprovalDenied(Exception):
    """Uniform denial without exposing credential, challenge or scope details."""

    def __init__(self):
        super().__init__("Private human approval denied")


@dataclass(frozen=True, slots=True)
class ApprovalScope:
    """Exact project and sequence for plan confirmation only."""

    project_id: str
    sequence_id: str


@dataclass(frozen=True, slots=True)
class VerifiedPrincipal:
    """Verifier output, never a caller-supplied approval claim."""

    principal_id: str
    session_id: str
    kind: str
    scopes: frozenset[ApprovalScope]


@dataclass(frozen=True, slots=True)
class _Challenge:
    principal_id: str
    session_id: str
    scope: ApprovalScope
    digest: str
    expires_at: float


def _nonempty_text(value: object) -> bool:
    return isinstance(value, str) and bool(value)


class HumanApprovalBoundary:
    """Disabled without a trusted verifier; process-local validation only."""

    _TTL_SECONDS = 300
    _MAX_PENDING = 128

    def __init__(
        self,
        *,
        verifier: Callable[[str], VerifiedPrincipal | None] | None = None,
        clock: Callable[[], float] = monotonic,
    ):
        self._verifier = verifier
        self._clock = clock
        self._pending: dict[str, _Challenge] = {}
        self._lock = Lock()

    def _authorize(self, credential, scope, digest) -> VerifiedPrincipal:
        if self._verifier is None or not _nonempty_text(credential):
            raise ApprovalDenied()
        if not isinstance(scope, ApprovalScope):
            raise ApprovalDenied()
        if not _nonempty_text(scope.project_id) or not _nonempty_text(scope.sequence_id):
            raise ApprovalDenied()
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ApprovalDenied()
        try:
            principal = self._verifier(credential)
        except Exception:
            raise ApprovalDenied() from None
        if not isinstance(principal, VerifiedPrincipal) or principal.kind != "human-owner":
            raise ApprovalDenied()
        if not _nonempty_text(principal.principal_id) or not _nonempty_text(principal.session_id):
            raise ApprovalDenied()
        if not isinstance(principal.scopes, frozenset) or scope not in principal.scopes:
            raise ApprovalDenied()
        return principal

    def issue(self, credential: str, scope: ApprovalScope, digest: str) -> str:
        """Bind an opaque random challenge to verified session and exact digest."""
        with self._lock:
            principal = self._authorize(credential, scope, digest)
            now = self._clock()
            live = {key: value for key, value in self._pending.items() if now < value.expires_at}
            if len(live) >= self._MAX_PENDING:
                raise ApprovalDenied()
            token = token_urlsafe(32)
            while token in self._pending:
                token = token_urlsafe(32)
            live[token] = _Challenge(principal.principal_id, principal.session_id,
                                     scope, digest, now + self._TTL_SECONDS)
            self._pending = live
            return token

    def consume(self, credential: str, scope: ApprovalScope, digest: str, token: str) -> None:
        """Reauthorize; consume exactly once in this instance, not a DB receipt."""
        with self._lock:
            principal = self._authorize(credential, scope, digest)
            if not isinstance(token, str):
                raise ApprovalDenied()
            challenge = self._pending.get(token)
            if challenge is None or self._clock() >= challenge.expires_at:
                raise ApprovalDenied()
            if (challenge.principal_id != principal.principal_id
                    or challenge.session_id != principal.session_id):
                raise ApprovalDenied()
            if challenge.scope != scope or challenge.digest != digest:
                raise ApprovalDenied()
            del self._pending[token]
