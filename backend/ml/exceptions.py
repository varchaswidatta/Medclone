"""
Custom Typed Exceptions for MedViTV2 Inference Engine.
"""

class MLServiceException(Exception):
    """Base exception for all ML inference service errors."""
    pass


class ModelNotLoadedException(MLServiceException):
    """Raised when inference is attempted on an uninitialized model."""
    pass


class CheckpointNotFoundException(MLServiceException):
    """Raised when the specified checkpoint file does not exist on disk."""
    pass


class CheckpointHashMismatchException(MLServiceException):
    """Raised when checkpoint SHA-256 integrity verification fails."""
    pass


class IncompatibleCheckpointException(MLServiceException):
    """Raised when checkpoint weights do not match the expected model architecture."""
    pass


class InvalidInputShapeException(MLServiceException):
    """Raised when input tensor does not match expected shape [1, 3, 224, 224]."""
    pass


class InvalidDtypeException(MLServiceException):
    """Raised when input tensor dtype is not torch.float32."""
    pass


class InferenceExecutionException(MLServiceException):
    """Raised when forward pass or output extraction fails during execution."""
    pass
