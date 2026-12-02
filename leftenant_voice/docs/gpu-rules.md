## GPUs

Changed by the Star Colonel on 2026-11-06 at 23:12: Fish runs on GPU 2, and every GPU job queues and waits as long as it takes ("just queue jobs; don't give up"). This replaces any earlier GPU rule, deadline or `blocked` stop for a busy GPU. Always set `CUDA_DEVICE_ORDER=PCI_BUS_ID`; read memory with `timeout -s KILL 60 nvidia-smi --query-gpu=index,memory.used --format=csv,noheader,nounits > file`, never a plain call.

- GPU 2 (RTX PRO 5000, 72 GB, also drives the display): Fish (about 42 GB) and Nemotron 3.5 Transcribe (about 62 GB). Run every Fish or Nemotron job through `P/src/queues/gpu2-queue.sh <command>`: it runs one GPU 2 job at a time across all workflows, waits until GPU 2 shows under 2000 MiB, sets `CUDA_VISIBLE_DEVICES=2` and never gives up. Fish: `P/src/queues/gpu2-queue.sh make -f fish.mk speak … FGPU=2 LOG=…`; Nemotron: `P/src/queues/gpu2-queue.sh .venv-tools/bin/python src/score_words.py 2 <out.json> <wav>`. Do not use `durin-voice/pick_gpu.sh`
- GPU 0 (RTX PRO 4000, 24 GB): Ming, Demucs and the ECAPA speaker model, while it shows under 12 GB used; wait without a deadline
- Run every GPU step detached (`setsid nohup … > P/wip/logs/<workflow>-<step>.log 2>&1 &`) and wait on its log or output file, with no time limit, so a lost agent loses no compute. Never stop or kill a waiting job of another workflow

