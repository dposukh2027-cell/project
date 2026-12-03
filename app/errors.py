class ContractError(Exception):
    def __init__(self, code: str, message: str, next_step: str,
                 retryable: bool = False, retry_after: int | None = None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.next_step = next_step
        self.retryable = retryable
        self.retry_after = retry_after
