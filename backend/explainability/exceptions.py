"""
Domain Exception Hierarchy for Multi-Branch Grad-CAM & Explainability.
"""


class ExplainabilityException(Exception):
    """Base exception for all explainability and Grad-CAM errors."""
    pass


class TargetClassInvalidException(ExplainabilityException):
    """Raised when the requested target class index is invalid or out of bounds."""
    pass


class GradCAMExecutionException(ExplainabilityException):
    """Raised when gradient backpropagation or feature map extraction fails."""
    pass


class ArtifactGenerationException(ExplainabilityException):
    """Raised when rendering or saving Quad-CAM composite visualizations fails."""
    pass
