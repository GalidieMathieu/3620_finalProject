class ImportRejected(Exception):
    """A bounded, safe diagnostic code, never an upstream exception/secret dump."""

    def __init__(self, code, message, row=None):
        self.code = code
        self.message = message
        self.row = row
        super().__init__(message)
