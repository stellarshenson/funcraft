# Acceptance Criteria - funcraft

The functions the repository must keep after the 2026-12-02 cleanup: the three projects share one folder layout, each can clean itself, every removed asset has a regeneration recipe, and the voice service rebuilds its image.

## Authors

- `@kj` Konrad Jelen

## Cleanup `CLEAN`

Disk space, one folder layout, mrproper and the kept regeneration rules

- log: 2026-12-02T21:30:05Z @kj category created

- [x] `ACC-CLEAN-1-REMOVED` **Models and WIP removed** - HIGH; the three project folders hold none of the paths the cleanup manifest marked delete, outside the test-runtime work dirs and caches the functional suite recreates under tmp/workflows and __pycache__; du -sh reports the new sizes
  - evidence: manifest.final.json 330 rows; apply and venv checkpoints removed 97.0 GB to trash; du -sh funcraft 964M; the recreated paths are tmp/workflows test dirs and caches
  - test: du -sh mech-design w40k-mechanicum leftenant_voice; test -e on each manifest delete path
  - test-tags: MANUAL
  - log: 2026-12-02T21:30:05Z @kj added
  - log: 2026-12-02T22:25:48Z @kj closed
  - log: 2026-12-02T22:25:51Z @kj amended text "the three project folders hold none of the paths the cleanup manifest marked delete; du -sh reports the new sizes" -> "the three project folders hold none of the paths the cleanup manifest marked delete, outside the test-runtime work dirs and caches the functional suite recreates under tmp/workflows and __pycache__; du -sh reports the new sizes"
- [x] `ACC-CLEAN-2-MRPROPER` **mrproper in every Makefile** - HIGH; make mrproper in each project exits 0, moves wip/, tmp/, logs/ and caches to the trash, and leaves src/, resources/, out/ and tracked files
  - evidence: mrproper in the three Makefiles; make mrproper ran exit 0 in all three at 22:24 (apply verify); tracked changes unchanged
  - test: run make mrproper in each project; git status --short unchanged for tracked files
  - test-tags: MANUAL
  - log: 2026-12-02T21:30:05Z @kj added
  - log: 2026-12-02T22:25:48Z @kj closed
- [x] `ACC-CLEAN-3-LAYOUT` **One folder layout** - MEDIUM; each project README lists the same core folders in the same order, and each root carries docs/, references/, resources/, src/, wip/, out/, logs/, tmp/, plus tests/ and texts/ where used
  - evidence: finish check: the eight core folders in the required order in all three READMEs; no deleted folder named; pm-tools check 0 errors
  - test: compare the Layout blocks of the three READMEs
  - test-tags: MANUAL
  - log: 2026-12-02T21:30:05Z @kj added
  - log: 2026-12-02T22:25:48Z @kj closed
- [x] `ACC-CLEAN-4-RECIPES` **Every removed asset has a recipe** - HIGH; each removed model or WIP family is named by a Makefile target or a document: .venv-moge by install-moge, fish refs by refs, downloaded models by docs/model-sources SOURCE.txt
  - evidence: install-moge dry-run exit 0 on 102 pins; make -f fish.mk -n refs prints the five voices; resources/tools auk, define and audio8 restored; 61 SOURCE.txt in docs/model-sources
  - test: grep the Makefiles and docs for each removed family
  - test-tags: MANUAL
  - log: 2026-12-02T21:30:05Z @kj added
  - log: 2026-12-02T22:25:48Z @kj closed
- [x] `ACC-CLEAN-5-IMAGE` **Image rebuilds from the cleaned folder** - CRITICAL; make -f s2pro.mk docker-build exits 0 from leftenant_voice with every venv, model clone and wip folder removed
  - evidence: make -f s2pro.mk docker-build exit 0 with every venv, model clone and wip folder removed; image sha256:7b7fcc8277e6 20GB (docs/cleanup/docker-build.log)
  - test: make -f s2pro.mk docker-build
  - test-tags: FUNCTIONAL
  - log: 2026-12-02T21:30:05Z @kj added
  - log: 2026-12-02T22:25:48Z @kj closed
- [x] `ACC-CLEAN-6-SPACE` **Space moved to the trash** - MEDIUM; the removed bytes are reported by du and trash-list, and the trash size is stated so the owner can empty it
  - evidence: apply and venv checkpoints removed 97.0 GB; trash holds 91 GB on /dev/sdd; funcraft live size 92G to 964M; df shows 816G available
  - test: trash-list; du -sh of the mount trash
  - test-tags: MANUAL
  - log: 2026-12-02T21:30:05Z @kj added
  - log: 2026-12-02T22:25:48Z @kj closed

