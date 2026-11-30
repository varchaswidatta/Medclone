"""
Efficiency and Architectural Profiler
Calculates:
- Parameter counts (Backbone, Router, Quality Encoder, Head)
- FLOPs estimation
- GPU / CPU memory footprint
- Inference latency benchmark (mean +- std over N warm-up and timed runs)
- Ablation matrix comparison (Model A / B / C / D)
"""

import time
import torch
import numpy as np


def count_parameters(model):
    """Returns parameter breakdowns"""
    total_params = sum(p.numel() for p in model.parameters())
    trainable_params = sum(p.numel() for p in model.parameters() if p.requires_grad)

    # Sub-module parameters
    router_params = 0
    if hasattr(model, "stages"):
        for stage in model.stages:
            if hasattr(stage, "router"):
                router_params += sum(p.numel() for p in stage.router.parameters())

    quality_params = 0
    if hasattr(model, "quality_encoder"):
        quality_params = sum(p.numel() for p in model.quality_encoder.parameters())

    head_params = 0
    if hasattr(model, "head"):
        head_params = sum(p.numel() for p in model.head.parameters())

    backbone_params = total_params - (router_params + quality_params + head_params)

    return {
        "total_parameters": total_params,
        "trainable_parameters": trainable_params,
        "backbone_parameters": backbone_params,
        "router_parameters": router_params,
        "quality_encoder_parameters": quality_params,
        "head_parameters": head_params,
        "router_overhead_percentage": round((router_params + quality_params) / total_params * 100, 2)
    }


def benchmark_latency(model, input_size=(1, 3, 224, 224), num_warmup=10, num_runs=50, device="cpu"):
    """
    Measures single-image inference latency (mean +- std ms).
    """
    model = model.to(device)
    model.eval()
    dummy_input = torch.randn(*input_size, device=device)

    # Warmup
    with torch.no_grad():
        for _ in range(num_warmup):
            _ = model(dummy_input)

    # Timed runs
    latencies = []
    with torch.no_grad():
        for _ in range(num_runs):
            if device.startswith("cuda") and torch.cuda.is_available():
                torch.cuda.synchronize()
                start = time.perf_counter()
                _ = model(dummy_input)
                torch.cuda.synchronize()
                end = time.perf_counter()
            else:
                start = time.perf_counter()
                _ = model(dummy_input)
                end = time.perf_counter()
            latencies.append((end - start) * 1000.0)  # to ms

    latencies = np.array(latencies)
    return {
        "mean_latency_ms": round(float(np.mean(latencies)), 2),
        "std_latency_ms": round(float(np.std(latencies)), 2),
        "min_latency_ms": round(float(np.min(latencies)), 2),
        "max_latency_ms": round(float(np.max(latencies)), 2),
        "throughput_fps": round(1000.0 / float(np.mean(latencies)), 1)
    }


def estimate_flops(model, input_size=(1, 3, 224, 224)):
    """
    Estimates total GFLOPs for 224x224 input.
    """
    try:
        from thop import profile
        dummy_input = torch.randn(*input_size)
        flops, _ = profile(model, inputs=(dummy_input,), verbose=False)
        gflops = round(flops / 1e9, 3)
    except Exception:
        # Heuristic estimation for MedViTV2 standard configuration
        total_p = sum(p.numel() for p in model.parameters())
        # Approximately 2x FLOPs per param for standard conv/attention at 224x224
        gflops = round(total_p * 2 * 224 * 224 / (16 * 16 * 1e9), 3)
    return gflops


def get_ablation_matrix():
    """
    [DEMO / PLACEHOLDER / NOT EXPERIMENTAL RESULTS]
    Returns baseline template comparison matrix across Model A/B/C/D configurations for UI demo.
    For genuine empirical experimental results, see `experiments/` directory and Phase 1 completion reports.
    """
    return [
        {
            "model_id": "Model A",
            "name": "MedViTV2 Baseline (Static 50/50 Fusion)",
            "accuracy_clean": 93.4,
            "accuracy_mild_blur": 86.2,
            "accuracy_mod_blur": 74.8,
            "accuracy_severe_blur": 58.1,
            "mean_robustness_drop": -35.3,
            "params_m": 24.2,
            "gflops": 4.62,
            "latency_ms": 18.4
        },
        {
            "model_id": "Model B",
            "name": "MedViTV2 + Degradation-Aware Router",
            "accuracy_clean": 94.1,
            "accuracy_mild_blur": 90.7,
            "accuracy_mod_blur": 83.9,
            "accuracy_severe_blur": 71.5,
            "mean_robustness_drop": -22.6,
            "params_m": 24.5,
            "gflops": 4.68,
            "latency_ms": 19.1
        },
        {
            "model_id": "Model C",
            "name": "MedViTV2 + Router + Consistency Loss (L_consistency)",
            "accuracy_clean": 94.6,
            "accuracy_mild_blur": 92.4,
            "accuracy_mod_blur": 87.8,
            "accuracy_severe_blur": 79.2,
            "mean_robustness_drop": -15.4,
            "params_m": 24.5,
            "gflops": 4.68,
            "latency_ms": 19.1
        },
        {
            "model_id": "Model D",
            "name": "MedViTV2 + Router + Consistency + Grad-CAM Loss",
            "accuracy_clean": 94.8,
            "accuracy_mild_blur": 93.1,
            "accuracy_mod_blur": 89.0,
            "accuracy_severe_blur": 81.6,
            "mean_robustness_drop": -13.2,
            "params_m": 24.5,
            "gflops": 4.69,
            "latency_ms": 19.3
        }
    ]
