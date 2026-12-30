"""Errors raised by the LLM layer.

Callers catch these and never the SDK's own errors. Each family is one cause the
caller can act on: retry later (busy, unavailable), fix the setup (config), or
report a bad reply (output).
"""

type ValidationErrorSummary = tuple[str, tuple[str | int, ...]]
"""One validation error as `(type, loc)`, e.g. `("missing", ("seniority",))`."""


class LlmError(Exception):
    """Base class for every error the LLM layer raises."""

    def __init__(self, message: str, *, request_id: str | None = None) -> None:
        super().__init__(message)
        self.request_id = request_id


class LlmOutputError(LlmError):
    """The reply arrived but can't be used: cut off, empty, or not matching the schema.

    For a schema mismatch, `error_count` and `validation_errors` say what was wrong
    (error types and locations only). The reply text itself is never kept, because
    it can quote the job post.
    """

    def __init__(
        self,
        message: str,
        *,
        request_id: str | None = None,
        stop_reason: str | None = None,
        error_count: int = 0,
        validation_errors: tuple[ValidationErrorSummary, ...] = (),
    ) -> None:
        super().__init__(message, request_id=request_id)
        self.stop_reason = stop_reason
        self.error_count = error_count
        self.validation_errors = validation_errors


class LlmRefusedError(LlmOutputError):
    """The model declined the request (`stop_reason == "refusal"`).

    `category` and `explanation` come from the reply's `stop_details`; either can be
    None when the API gives no detail.
    """

    def __init__(
        self,
        message: str,
        *,
        request_id: str | None = None,
        category: str | None = None,
        explanation: str | None = None,
    ) -> None:
        super().__init__(message, request_id=request_id, stop_reason="refusal")
        self.category = category
        self.explanation = explanation


class LlmBusyError(LlmError):
    """Rate limited (429) or overloaded (529): worth trying again later."""


class LlmUnavailableError(LlmError):
    """The API couldn't be reached, timed out, or had a server error (5xx)."""


class LlmConfigError(LlmError):
    """A setup problem only the operator can fix: bad request, key, permissions,
    model, billing or spend limit, or a model missing from the price table."""
