# Queue pairing probe: which GPU this job sees, and fp16 matmul throughput on it for ~60 s.
import json, os, time, torch
dev = torch.cuda.get_device_name(0) if torch.cuda.is_available() else None
r = {"visible": os.environ.get("CUDA_VISIBLE_DEVICES"), "n_visible": torch.cuda.device_count(), "device": dev}
if dev:
    a = torch.randn(4096, 4096, device="cuda", dtype=torch.float16); torch.cuda.synchronize()
    n, t = 0, time.time()
    while time.time() - t < 60:
        a @ a; n += 1
    torch.cuda.synchronize()
    r["tflops"] = round(n * 2 * 4096 ** 3 / (time.time() - t) / 1e12, 2)
print("SUMMARY_JSON: " + json.dumps(r))
