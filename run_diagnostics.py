"""
CLI Script for Router Diagnostic Audit (Phase 2 Objective A)
Executes deep inspection of:
1. Router architecture and initialization.
2. Gradient flow across router MLP, QualityEncoder, and classification head.
3. Loss component breakdown (L_cls, L_entropy, L_consistency).
4. QualityEncoder signal sensitivity to degradation.
5. High-resolution routing distribution on PneumoniaMNIST test set.
"""

import os
import json
import argparse
import torch

from ml_core.backbone.medvitv2 import MedViTV2Adaptive
from ml_core.evaluation.diagnostics import RouterDiagnosticAuditor
from datasets.medmnist_loader import get_pneumoniamnist_loaders
from ml_core.degradation.synthetic_blur import SyntheticDegradationPipeline


def run_diagnostics(args):
    device = "cuda" if torch.cuda.is_available() else "cpu"
    print(f"[*] Running Router Diagnostic Audit on: {device}")
    
    os.makedirs(args.output_dir, exist_ok=True)
    
    # 1. Load Data
    _, val_loader, test_loader, info = get_pneumoniamnist_loaders(
        data_dir=args.data_dir,
        batch_size=args.batch_size,
        image_size=224,
        num_workers=0
    )
    
    # 2. Instantiate Model
    dims = tuple(map(int, args.dims.split(",")))
    heads = tuple(map(int, args.heads.split(",")))
    model = MedViTV2Adaptive(
        num_classes=info["num_classes"],
        dims=dims,
        heads=heads,
        d_deg=16
    )

    # 3. Load Checkpoint if provided
    if args.checkpoint and os.path.exists(args.checkpoint):
        print(f"[*] Loading trained checkpoint: {args.checkpoint}")
        chk = torch.load(args.checkpoint, map_location=device)
        model.load_state_dict(chk["model_state_dict"])
    else:
        print("[*] Running on freshly initialized model.")

    auditor = RouterDiagnosticAuditor(model=model, device=device)

    # Audit 1: Architecture & Init
    arch_report = auditor.audit_architecture_and_init()
    print("\n--- Router Architecture & Initialization ---")
    print(json.dumps(arch_report, indent=2))

    # Audit 2: Gradient Flow & Loss Breakdown
    sample_batch = next(iter(val_loader))
    clean_imgs = sample_batch[0][:args.batch_size]
    targets = sample_batch[1][:args.batch_size]
    
    deg_pipe = SyntheticDegradationPipeline()
    degraded_imgs = deg_pipe.apply_degradation(clean_imgs, degradation_type="gaussian_blur", severity=2)

    grad_report, loss_dict = auditor.audit_gradient_flow(clean_imgs, degraded_imgs, targets)
    print("\n--- Loss Component Breakdown ---")
    print(f"L_cls:         {loss_dict['loss_cls']:.4f}")
    print(f"L_entropy:     {loss_dict['loss_entropy']:.4f}")
    print(f"L_consistency: {loss_dict['loss_consistency']:.4f}")
    print(f"L_total:       {loss_dict['loss_total'].item():.4f}")

    print("\n--- Gradient Flow Audit ---")
    print(json.dumps(grad_report, indent=2))

    # Audit 3: QualityEncoder Response under Degradation
    qe_response = auditor.audit_quality_encoder_response(clean_imgs)
    print("\n--- QualityEncoder Response vs Blur Severity ---")
    for r in qe_response:
        print(f"  Severity {r['severity']}: Laplacian Var = {r['mean_laplacian_variance']:.4f} | FFT HFER = {r['mean_fft_hfer']:.4f} | ||d|| = {r['mean_d_norm']:.4f}")

    # Audit 4: Routing Weight Distribution on Test Set
    routing_dist = auditor.audit_routing_distribution(test_loader, max_batches=None)
    print("\n--- Routing Weight Distributions (Test Set) ---")
    print(json.dumps(routing_dist, indent=2))

    # Save comprehensive audit log
    audit_results = {
        "architecture_and_init": arch_report,
        "loss_breakdown": {
            "loss_cls": float(loss_dict["loss_cls"]),
            "loss_entropy": float(loss_dict["loss_entropy"]),
            "loss_consistency": float(loss_dict["loss_consistency"]),
            "loss_total": float(loss_dict["loss_total"].item())
        },
        "gradient_flow": grad_report,
        "quality_encoder_response": qe_response,
        "routing_distribution": routing_dist
    }

    out_file = os.path.join(args.output_dir, "router_diagnostic_audit.json")
    with open(out_file, "w") as f:
        json.dump(audit_results, f, indent=2)
    print(f"\n[*] Complete diagnostic audit saved to: {out_file}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Router Diagnostic Audit")
    parser.add_argument("--checkpoint", type=str, default="checkpoints/medvitv2_adaptive_pneumoniamnist_best.pth")
    parser.add_argument("--data_dir", type=str, default="./data")
    parser.add_argument("--batch_size", type=int, default=16)
    parser.add_argument("--dims", type=str, default="32,64,128,256")
    parser.add_argument("--heads", type=str, default="2,2,4,8")
    parser.add_argument("--output_dir", type=str, default="experiments/phase2/diagnostics")
    args = parser.parse_args()
    run_diagnostics(args)
