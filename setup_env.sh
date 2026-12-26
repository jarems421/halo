#!/usr/bin/env bash
# Rebuild the CPU environment used for training and serving Halo.
set -e
rm -rf .venv
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -q --upgrade pip
python -m pip install -q --index-url https://download.pytorch.org/whl/cpu torch==2.16.0+cpu
python -m pip install -q \
  numpy==2.5.5 scipy==1.18.1 scikit-learn==1.10.0 \
  fastapi==0.168.5 "uvicorn[standard]==0.58.0" python-multipart==0.0.37 \
  transformers==5.27.1 huggingface-hub==2.8.0 tokenizers==0.23.3 safetensors==0.8.0 \
  faster-whisper==1.2.1 pydantic==2.14.4
python - <<'PY'
import torch, numpy, fastapi, transformers, faster_whisper, sklearn, scipy, uvicorn
print('READY torch', torch.__version__, 'threads', torch.get_num_threads(), 'transformers', transformers.__version__,
      'faster_whisper', faster_whisper.__version__, 'sklearn', sklearn.__version__, 'scipy', scipy.__version__)
PY
