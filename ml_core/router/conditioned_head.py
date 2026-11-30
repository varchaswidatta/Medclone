"""
Species-Conditioned Classification Head with KAN Output Projection
Supports Human and Veterinary diagnostic label spaces with a shared backbone.
"""

import torch
import torch.nn as nn
import torch.nn.functional as F
from ml_core.backbone.kan import KANLinear


class SpeciesConditionedHead(nn.Module):
    """
    Classification head supporting domain conditioning (Human vs. Veterinary).
    Utilizes KANLinear classification layers for non-linear decision boundaries.
    """
    def __init__(self, in_features, num_human_classes=10, num_vet_classes=5, use_kan=True):
        super().__init__()
        self.in_features = in_features
        self.num_human_classes = num_human_classes
        self.num_vet_classes = num_vet_classes
        self.use_kan = use_kan

        self.norm = nn.LayerNorm(in_features)

        if use_kan:
            self.human_head = KANLinear(in_features, num_human_classes, grid_size=3, spline_order=2)
            self.vet_head = KANLinear(in_features, num_vet_classes, grid_size=3, spline_order=2)
        else:
            self.human_head = nn.Linear(in_features, num_human_classes)
            self.vet_head = nn.Linear(in_features, num_vet_classes)

        # Species embedding for joint routing
        self.species_embed = nn.Embedding(2, 32)  # 0: Human, 1: Veterinary

    def forward(self, x, species="human"):
        """
        x: Global feature pooled [B, C]
        species: 'human' | 'veterinary' or Tensor of species IDs [B] (0: human, 1: vet)
        """
        x = self.norm(x)

        if isinstance(species, str):
            if species.lower() in ("veterinary", "animal", "vet"):
                logits = self.vet_head(x)
            else:
                logits = self.human_head(x)
        elif torch.is_tensor(species):
            # Batch with mixed species
            # If all human
            if (species == 0).all():
                logits = self.human_head(x)
            elif (species == 1).all():
                logits = self.vet_head(x)
            else:
                # Dispatch per item
                h_out = self.human_head(x)
                v_out = self.vet_head(x)
                # Pad to max classes for unified tensor
                max_classes = max(self.num_human_classes, self.num_vet_classes)
                if self.num_human_classes < max_classes:
                    h_out = F.pad(h_out, (0, max_classes - self.num_human_classes))
                if self.num_vet_classes < max_classes:
                    v_out = F.pad(v_out, (0, max_classes - self.num_vet_classes))
                mask = (species == 1).unsqueeze(-1)
                logits = torch.where(mask, v_out, h_out)
        else:
            logits = self.human_head(x)

        return logits
