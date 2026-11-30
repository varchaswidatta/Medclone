"""
Generic Classification Head for Research Benchmarking
Maps pooled feature vectors [B, in_features] to class logits [B, num_classes].
Supports both KANLinear non-linear basis splines and standard Linear projection.
Does NOT receive any species, human/veterinary, or domain IDs.
"""

import torch
import torch.nn as nn
from ml_core.backbone.kan import KANLinear


class GenericClassificationHead(nn.Module):
    """
    Standard domain-agnostic classification head.
    [B, in_features] -> [B, num_classes]
    """
    def __init__(self, in_features, num_classes=2, use_kan=True, grid_size=3, spline_order=2, dropout=0.0):
        super().__init__()
        self.in_features = in_features
        self.num_classes = num_classes
        self.use_kan = use_kan

        self.norm = nn.LayerNorm(in_features)
        self.drop = nn.Dropout(dropout) if dropout > 0.0 else nn.Identity()

        if use_kan:
            self.head = KANLinear(in_features, num_classes, grid_size=grid_size, spline_order=spline_order)
        else:
            self.head = nn.Linear(in_features, num_classes)

    def forward(self, x):
        """
        x: Global feature pooled [B, in_features]
        returns logits: [B, num_classes]
        """
        x = self.norm(x)
        x = self.drop(x)
        logits = self.head(x)
        return logits
