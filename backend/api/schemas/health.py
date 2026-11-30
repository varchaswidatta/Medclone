"""
Health, Liveness, and Readiness Schemas for MedViTV2 System Probes.
"""

from typing import Optional, Dict, Any
from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str = Field("online", description="Overall system health status")
    model: str = Field("MedViTV2-Adaptive", description="Core ML model architecture name")
    version: str = Field("2.1.0", description="API version")
    timestamp: str = Field(..., description="Current UTC timestamp")


class LivenessResponse(BaseModel):
    status: str = Field("alive", description="Process liveness indicator")
    timestamp: str = Field(..., description="Current UTC timestamp")


class ReadinessResponse(BaseModel):
    status: str = Field("ready", description="System readiness for inference traffic")
    database_connected: bool = Field(True, description="Database connection health")
    storage_operational: bool = Field(True, description="Physical storage subsystem health")
    flagship_checkpoint_verified: bool = Field(True, description="PneumoniaMNIST flagship checkpoint integrity verified")
    default_benchmark: str = Field("pneumoniamnist", description="Default application benchmark")
    timestamp: str = Field(..., description="Current UTC timestamp")
