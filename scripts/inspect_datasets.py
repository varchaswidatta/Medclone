import medmnist
from medmnist import INFO

for d in ["pneumoniamnist", "dermamnist", "chestmnist", "retinamnist", "pathmnist"]:
    info = INFO[d]
    print(f"=== {d} ===")
    print(f"  python_class: {info['python_class']}")
    print(f"  task: {info['task']}")
    print(f"  label count: {len(info['label'])}")
    print(f"  labels: {info['label']}")
    print(f"  n_channels: {info['n_channels']}")
    print(f"  n_samples: {info['n_samples']}")
