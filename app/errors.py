"""Exceptions raised by the service layer.

The router maps each type to an HTTP status, so the exception type is part
of the contract. Never match on the message text.
"""


class ParserError(Exception):
    """Base class for everything the parser can fail with."""


class EmptyTextError(ParserError):
    """The user's text was empty or only whitespace."""


class ModelNotLoadedError(ParserError):
    """No model is loaded in LM Studio."""


class ModelUnreachableError(ParserError):
    """LM Studio refused the connection (server not running)."""


class ModelTimeoutError(ParserError):
    """LM Studio did not answer in time."""


class ModelResponseError(ParserError):
    """LM Studio answered, but with an HTTP error or an unexpected envelope."""


class InvalidReplyError(ParserError):
    """The model's reply did not match the TaskList schema."""
