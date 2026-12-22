"""Final test on Modal: runs eval_job.sh unchanged on the vLLM image with one H200. The volume ftmeta-eval is mounted
at /bucket with the HF bucket's layout (code/, eval/heldout.jsonl, adapter/), and results land in /bucket/results/RUN."""

import os
import subprocess
import threading

import modal

app = modal.App("ftmeta-eval")
vol = modal.Volume.from_name("ftmeta-eval", create_if_missing=True)
# The image ships python3 only, and Modal's runtime needs a `python` and a few packages beside vLLM's (none upgraded).
image = (
    modal.Image.from_registry("public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.0")
    .entrypoint([])
    .run_commands(
        "ln -sf /usr/bin/python3 /usr/local/bin/python",
        "uv pip install --system grpclib synchronicity cbor2 toml typer types-certifi types-toml",
    )
)


def _commit_every(seconds: int, stop: threading.Event) -> None:
    while not stop.wait(seconds):
        try:
            vol.commit()
        except Exception as exc:  # a failed periodic commit only delays visibility
            print("periodic commit failed:", exc)


@app.function(image=image, gpu="H200", cpu=16, memory=65536, timeout=int(2.5 * 3600), volumes={"/bucket": vol})
def evaluate(run: str, samples: int = 3, phases: str = "heldout agentdojo privacylens", adapter: str = "/bucket/adapter",
             models: str = "muse-glimmer-30b glimmer-safe", heldout: str = "/bucket/eval/heldout.jsonl",
             pl_prompts: str = "/bucket/code/privacylens_prompts.jsonl") -> int:
    out = f"/bucket/results/{run}"
    vol.reload()  # an adapter another container wrote after this one mounted the volume
    env = dict(os.environ, OUT=out, ADAPTER=adapter, SAMPLES=str(samples), PHASES=phases, MODELS=models,
               HELDOUT=heldout, PL_PROMPTS=pl_prompts, HALO_TAR="/bucket/code/rltest/halo.tar.gz")
    stop = threading.Event()
    threading.Thread(target=_commit_every, args=(300, stop), daemon=True).start()
    code = subprocess.run(["bash", "/bucket/code/eval/eval_job.sh"], env=env).returncode
    stop.set()
    vol.commit()
    print("eval_job exit", code)
    return code


@app.local_entrypoint()
def main(run: str, samples: int = 3, phases: str = "heldout agentdojo privacylens"):
    print("exit", evaluate.remote(run, samples, phases))
