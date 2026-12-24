class AgentError(Exception):
    """An expected failure with a stable code. The message is safe to show to the user."""

    def __init__(self, code: str, message: str, retryable: bool = False):
        super().__init__(message)
        self.code, self.message, self.retryable = code, message, retryable
