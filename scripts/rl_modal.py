"""LoRA environmental GRPO on Modal: the trainer and the vLLM rollout server in one 2-GPU container.

Halo's weight sync dials the server over IPv4, which separate Modal containers lack, so the server runs beside the
trainer on localhost, as the recipe's own launch line has it (trainer GPU 0, server GPU 1). The image is the trainer
image with the vLLM image's packages in their own environment (/opt/vllmenv): the two stacks are ABI-incompatible and
never share site-packages. The volume ftmeta-eval is mounted at /bucket with the HF bucket's layout.
"""

import os
import pathlib
import subprocess
import threading

import modal

TRAINER_IMAGE = "public.ecr.aws/whitecircle/halo:hopper-1.3.0"
SERVER_IMAGE = "public.ecr.aws/whitecircle/halo:vllm-0.32.0-1.3.0"
NODE = "node-v22.23.5-linux-x64"

app = modal.App("ftmeta-rl")
vol = modal.Volume.from_name("ftmeta-eval", create_if_missing=True)
image = (
    modal.Image.from_registry(TRAINER_IMAGE)
    .entrypoint([])
    .run_commands(
        "ln -sf /usr/bin/python3 /usr/local/bin/python",
        "uv pip install --system grpclib synchronicity cbor2 toml typer types-certifi types-toml",
        "uv venv -p /usr/bin/python3.12 /opt/vllmenv",
        f"curl -fsSL https://nodejs.org/dist/v22.23.5/{NODE}.tar.xz | tar -xJ -C /opt",
        f"PATH=/opt/{NODE}/bin:$PATH npm install -g agent-browser@0.45.0",
        f"PATH=/opt/{NODE}/bin:$PATH agent-browser install --with-deps",
    )
    .dockerfile_commands(
        f"COPY --from={SERVER_IMAGE} /usr/local/lib/python3.12/dist-packages /opt/vllmenv/lib/python3.12/site-packages",
        f"COPY --from={SERVER_IMAGE} /opt/vllm_patches /opt/vllm_patches",
        f"COPY --from={SERVER_IMAGE} /opt/nccl_compat /opt/nccl_compat",
    )
    .run_commands(
        "env -u LD_LIBRARY_PATH PYTHONPATH=/opt/vllm_patches:/opt/nccl_compat "
        "LD_LIBRARY_PATH=/usr/local/nvidia/lib64:/usr/local/cuda/lib64:/usr/local/nvidia/lib "
        "/opt/vllmenv/bin/python -c 'import vllm, torch, sys; print(\"vllm\", vllm.__version__, \"torch\", torch.__version__,"
        " torch.__file__); assert \"sitecustomize\" in sys.modules and sys.modules[\"sitecustomize\"].__file__.startswith(\"/opt/vllm_patches\")'",
        "python3 -c 'import torch, flash_attn_interface; print(\"trainer torch\", torch.__version__, torch.__file__)'",
        f"PATH=/opt/{NODE}/bin:$PATH agent-browser --version",
    )
)


UNIQUE_ID_CHECK = (
    "import os, halo.weight_sync.transport.nccl_library as m;"
    "from vllm.distributed.device_communicators import pynccl_wrapper as w;"
    "print(os.getcwd(), m.__file__, 'same class:', m.ncclUniqueId is w.ncclUniqueId)"
)


@app.function(image=image, timeout=600)
def check_image() -> str:
    """Which ncclUniqueId the server's environment unpickles, from Modal's working directory and from an empty one."""
    out = [f"modal cwd: {os.getcwd()}"]
    for where in (os.getcwd(), "/tmp/vllm_cwd"):
        script = (
            f"mkdir -p /tmp/vllm_cwd; cd {where} && env -i HOME=/root PATH=/usr/bin:/bin "
            "LD_LIBRARY_PATH=/usr/local/nvidia/lib64:/usr/local/cuda/lib64:/usr/local/nvidia/lib "
            "PYTHONPATH=/opt/vllm_patches:/opt/nccl_compat "
            f"/opt/vllmenv/bin/python -c \"{UNIQUE_ID_CHECK}\" 2>&1 | tail -2"
        )
        out.append(subprocess.run(["bash", "-c", script], capture_output=True, text=True).stdout.strip())
    print("PROBE", " || ".join(out))
    return "\n".join(out)


def _commit_every(seconds: int, stop: threading.Event) -> None:
    while not stop.wait(seconds):
        try:
            vol.commit()
        except Exception as exc:  # a failed periodic commit only delays visibility
            print("periodic commit failed:", exc)


def _newest_checkpoint(out: str, resume: str) -> str:
    """The newest complete checkpoint this run copied out, else ``resume``: Modal restarts a preempted or crashed
    input from its first argument, and a restart from ``resume`` would redo every step since."""
    vol.reload()
    step = lambda path: int(path.rsplit("-", 1)[1])
    done = [str(p) for p in pathlib.Path(out, "ckpt").glob("checkpoint-*") if (p / "trainer_state.json").exists()]
    newer = [p for p in done if step(p) > step(resume)]
    return max(newer, key=step) if newer else resume


@app.function(
    image=image,
    gpu="H200:2",
    cpu=26,
    memory=160 * 1024,
    timeout=145 * 60,  # money cap: about $30 of 2xH200 at most
    volumes={"/bucket": vol},
    # WHITECIRCLE_API_KEY, BASETEN_API_KEY and NEBIUS_API_KEY, for the White Circle and Kimi veto rewards
    secrets=[modal.Secret.from_name("ftmeta-wc"), modal.Secret.from_name("ftmeta-baseten"),
             modal.Secret.from_name("ftmeta-nebius")],
)
def train(out: str, steps: int, resume: str, dataset: str, grade: str = "whitecircle", nccl_env: str = "",
          train_args: str = "", incomplete_grade: str = "", recipe: str = "", actors: str = "16",
          inflight: str = "32", save_steps: str = "5") -> int:
    resume = _newest_checkpoint(out, resume)
    print("resuming from", resume)
    env = dict(os.environ, STEPS=str(steps), RESUME=resume, DATASET=dataset, GRADE=grade, ACTORS=actors,
               INFLIGHT=inflight, NCCL_ENV=nccl_env, TRAIN_ARGS=train_args, INCOMPLETE_GRADE=incomplete_grade, SAVE_STEPS=save_steps)
    if recipe:
        env["RECIPE"] = recipe
    stop = threading.Event()
    threading.Thread(target=_commit_every, args=(120, stop), daemon=True).start()
    code = subprocess.run(["bash", "/bucket/code/rltest/modal_rl.sh", out], env=env).returncode
    stop.set()
    vol.commit()
    print("modal_rl exit", code)
    return code


@app.function(image=image, timeout=1200, volumes={"/bucket": vol})
def fresh_lr_copy(src: str, dst: str) -> str:
    """Copies a checkpoint and sets the LR its optimizer and scheduler resume at to each group's initial LR: the
    saved LR is the end of a finished cosine (0), so a resumed run would take its first step at 0."""
    import shutil

    import torch

    vol.reload()
    shutil.rmtree(dst, ignore_errors=True)
    shutil.copytree(src, dst)
    report = []
    opt = torch.load(f"{dst}/optimizer.pt", map_location="cpu", weights_only=False)
    for group in opt["param_groups"]:
        report.append(f"optimizer lr {group['lr']} -> {group['initial_lr']}")
        group["lr"] = group["initial_lr"]
    torch.save(opt, f"{dst}/optimizer.pt")
    sched = torch.load(f"{dst}/scheduler.pt", map_location="cpu", weights_only=False)
    report.append(f"scheduler last_epoch {sched['last_epoch']} last_lr {sched['_last_lr']} -> {sched['base_lrs']}")
    sched["_last_lr"] = list(sched["base_lrs"])
    torch.save(sched, f"{dst}/scheduler.pt")
    vol.commit()
    print("FRESHLR", " | ".join(report))
    return "\n".join(report)


@app.local_entrypoint()
def main():
    print(check_image.remote())
