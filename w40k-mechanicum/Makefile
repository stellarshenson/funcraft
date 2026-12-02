BLENDER ?= $(HOME)/.local/opt/blender-4.5.9-linux-x64/blender
PYTHON ?= python3
export CUDA_VISIBLE_DEVICES ?= 1
MOGENV := .venv-moge
MTORCH := https://download.pytorch.org/whl/cu132

.PHONY: banner frames gif assets previews install-moge sermon clean mrproper

banner: frames gif

frames:
	rm -rf wip/frames && mkdir -p wip/frames
	$(BLENDER) -b -P src/mechanicum.py

gif:
	$(PYTHON) src/assemble.py

assets:
	$(BLENDER) -b -P src/emblem.py
	$(PYTHON) src/textures.py

previews:
	$(BLENDER) -b -P src/preview_models.py

# Python 3.12 with the CUDA 13.2 torch wheels: the image-generation and depth environment of src/badges.py,
# src/seals.py, src/repaint.py and src/img2geometry.py (diffusers ZImagePipeline, MoGe-2), pinned in requirements/moge.txt
install-moge:
	test -d $(MOGENV) || uv venv --python 3.12 $(MOGENV)
	uv pip install --python $(MOGENV)/bin/python --extra-index-url $(MTORCH) --no-deps --index-strategy unsafe-best-match -r requirements/moge.txt

# the sermon of the day: a banner and the calendar entry of today's date from calendar/, as a package of index.html, a
# resources folder and a zip (SERMON.md, design-sermons-html.md)
sermon:
	$(PYTHON) src/sermon.py

clean:
	rm -rf wip/frames

# Removes the temporary and in-progress files: wip/, tmp/, logs/, caches and generated graphs.
# Keeps src/, resources/, out/ and every git-tracked file; deletions go to the trash.
mrproper:
	@for d in wip tmp logs graphify-out; do \
	  if [ -d "$$d" ]; then trash-put "$$d"/* "$$d"/.[!.]* 2>/dev/null || true; fi; \
	done
	@find . -name '.venv-*' -prune -o \( -name __pycache__ -o -name .pytest_cache -o -name .ruff_cache -o -name .ipynb_checkpoints \) -prune -exec trash-put {} + 2>/dev/null || true
	@echo "mrproper: temporary and in-progress files moved to the trash"
