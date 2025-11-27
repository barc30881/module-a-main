"""
Vertex AI Service Exceptions
Custom exception hierarchy for Vertex AI integration.
"""


class VertexAIError(Exception):
    """Base exception for Vertex AI errors."""
    pass


class VertexAITransientError(VertexAIError):
    """
    Transient error that can be retried.
    Examples: service unavailable, rate limits, timeouts.
    """
    pass


class VertexAIClientError(VertexAIError):
    """
    Client error that should NOT be retried.
    Examples: invalid endpoint, permission denied, invalid input.
    """
    pass


class TooManyRequestsError(VertexAITransientError):
    """Rate limit exceeded error."""
    pass
