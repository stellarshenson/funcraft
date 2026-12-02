# funcraft

[![Blender 4.5](https://img.shields.io/badge/Blender-4.5-orange.svg)](https://www.blender.org/)
[![Python 3](https://img.shields.io/badge/Python-3-blue.svg)](https://www.python.org/)

Hobby animation projects: looping 19:6 banner animations rendered in Blender with Cycles on the GPU, and small self-contained web pages built from them. Scripts generate every scene, and every loop is exact: the frame after the last frame equals the first.

![A procession of red-robed priests with candles in a gothic cathedral](.images_readme/w40k-choir.webp)

## Projects

The repository holds two scene projects and one speech project with the same folder structure. Each has its own `README.md` (what it is and how to run it) and `Makefile`; the scene projects also have a `DESIGN.md` (how it is built).

| Project | Contents | Output |
|---|---|---|
| [`mech-design/`](mech-design/) | walking-machine banners, from hand-drawn 2D silhouettes to rigged high-poly meshes; the BEHEMOTH welcome page | GIF and AVIF banners, 1 HTML page |
| [`w40k-mechanicum/`](w40k-mechanicum/) | a machine cathedral built in 3D, generated scenes with rigged figures, flames and smoke; a calendar of 366 daily entries; the sermon of the day page | GIF and AVIF banners, 1 calendar, 1 HTML package |
| [`leftenant_voice/`](leftenant_voice/) | speaks a given text in a voice cloned from a recording, with the Ming-3.0-tts model on the GPU | WAV audio |

### mech-design

Three walking machines cross a city in a 1140 × 360 banner. The project builds the same banner several times, from a flat 2D drawing to rendered 3D models.

![Three walking machines drawn as 2D silhouettes](.images_readme/mech-2d.webp)

![The same three machines built from boxes in a 3D engine](.images_readme/mech-procedural.webp)

- **2D** - silhouettes with a rim light, moved by two-bone inverse kinematics, drawn with Pillow only
- **Procedural 3D** - boxes, a perspective camera and a z-buffered software rasteriser, written without a 3D library
- **Models** - supplied meshes painted on the mesh, rigged with an armature and walked through a gait cycle in Blender; the camera jolts at each footfall
- **Loop check** - each generator renders one frame past the end and compares it with the first frame; the 2D banner and the procedural banner are pixel-identical, and the model banners differ by at most 8/255 in any pixel
- **Welcome page** - `make welcome` builds one HTML file of 1.20 MB with a full-width animated AVIF banner and the title font embedded, without JavaScript

### w40k-mechanicum

A machine cathedral in the style of the Adeptus Mechanicus, made with two pipelines that share textures, loop rules and GIF assembly.

![Molten metal pours into a channel in a foundry hall hung with red banners, watched by robed figures](.images_readme/w40k-foundry.webp)

- **Cathedral pipeline** - `src/mechanicum.py` builds a nave, shrines and an altar-machine in Blender from downloaded models, procedural geometry and generated textures
- **Plate pipeline** - one generated image gets depth from MoGe-2; every element that moves is cut out with SAM 2.1 and becomes its own mesh with bones; flames follow a model of the air and smoke is simulated as a gas
- **Textures** - embroidery, iron reliefs and stained glass come from Z-Image-Turbo; Latin text is written flat and draped on the surface that carries it
- **Calendar** - `calendar/` holds 366 short entries, one mock holy day per date, each teaching one point of machine learning, statistics or data science
- **Sermon page** - `make sermon` builds `index.html` with a `resources` folder and the same files as a zip. It shows today's calendar entry and service badge under a scene banner, plays background music and has three prayer buttons with a tune each. A download button gives the sermon with its badge as one image. A reader whose prayer total reaches a holy number receives a seal and one of the 13 reward sermons of `rewards.md`; `SERMON.md` describes the rebuild and `design-sermons-html.md` the design

## Project structure

Every subproject uses the same folders, and work moves through them in one direction: received material in `resources/` feeds the scripts in `src/`, the scripts write to `wip/`, and a finished animation is assembled into `out/`.

```
<project>/
├─ README.md             what the project is and how to run it
├─ DESIGN.md             how the scenes are built
├─ Makefile              the build targets
├─ docs/                 design documents and trackers
├─ references/           reference briefs and sources
├─ resources/            inputs: assets/, models/, voices/ (leftenant_voice only)
│  ├─ assets/            received media and chosen textures: pictures, fonts, music, voice recordings
│  ├─ models/            received 3D models; where downloads were removed, their SOURCE.txt is kept in docs/model-sources/
│  └─ voices/            cloned reference voices (leftenant_voice only)
├─ src/                  generators and scripts: generate, build, render, assemble
│  ├─ <area>/            scripts of one area, named after the matching wip/ folder
│  └─ queues/            shell scripts that run a batch of renders in sequence
├─ tests/                unit and functional tests (leftenant_voice only)
├─ wip/                  intermediate files, not deliverables: drafts, frames, simulations, previews, saved Blender scenes
├─ out/                  finished deliverables: GIFs, AVIFs, pages, audio
├─ logs/                 run logs
├─ tmp/                  scratch and checkpoints; tmp/workflows/ holds workflow scripts
└─ .venv-*               Python environments of the project
```

| Project | Adds | Leaves out |
|---|---|---|
| `mech-design/` | `PROCESSION.md` for the walking procession; `src/procession/`; `resources/models/rigged/` with the rigged Blender files; `graphify-out/` with the code graph written by `graphify update` | `.venv-*` |
| `w40k-mechanicum/` | `calendar/` with the 366 entries; `docs/` defects register; `SERMON.md`, `design-sermons-html.md`, `rewards.md`, `badges.md`; `references/` calendar brief and plan; `resources/assets/reference/` with target pictures; `src/` areas `calendar/`, `calendar-logic/`, `calendar-review/`, `muster/`, `sermon/`, `warhound/`; `.venv-moge` | - |
| `leftenant_voice/` | `texts/` with the text to speak; `references/` model notes; `resources/voices/` with the cloned voices; `.venv-ming`, `.venv-tools` | `DESIGN.md` |

Git tracks `src/`, the Makefiles, the Markdown documents, `calendar/`, `docs/`, `texts/`, `.claude/`, and the text and Markdown files in `references/`. The folders `resources/`, `wip/`, `out/`, `logs/`, `tmp/` and `.venv-*` stay on the workstation, as does every sound file, because together they hold several gigabytes of meshes, images and frames.

## Running a project

Install Blender 4.5 and the Python packages listed in the chosen project's README. Place its required models in `resources/models/` and its assets in `resources/assets/`, then run a target from that project's Makefile. For example, `make -C mech-design banner` renders and assembles the model banner. The project READMEs list the other targets and their inputs.

## What a clone contains

Git tracks source and documents only. Inputs, resources, work in progress and outputs stay on the workstation, because together they hold several gigabytes of meshes, images and frames.

- **In the repository** - `src/`, the Makefiles, the Markdown documents, the calendar, `.claude/`, and the text files in `references/`
- **Not in the repository** - the downloaded models, the generated textures and plates, the rendered frames and the finished GIFs
- **To render a scene** - Blender 4.5 with a GPU for Cycles, Python with the packages named in the project README, and the models placed in `resources/models/`

## Agent skills

`.claude/skills/` holds the rules an AI coding agent follows in this repository. Each rule comes from a result that was rejected and corrected.

| Skill | Covers |
|---|---|
| `design-blender` | building, painting, rigging and rendering scenes in headless Blender 4.5 |
| `design-gif` | exact loops, seam checks and GIF assembly |
| `design-w40k` | the grade, materials, embroidery and iconography of the cathedral scenes |
| `design-html` | self-contained pages: animated AVIF, embedded fonts, packed data, pages that work without scripts |

`.claude/JOURNAL.md` is the work log.

## Third-party material

This is an unofficial fan project. It is not affiliated with Games Workshop or Catalyst Game Labs, and their names and designs belong to them.

- **Models** - the downloaded models are not in the repository. `w40k-mechanicum/README.md` lists every model with its author and licence; most carry non-commercial Creative Commons licences
- **Mech meshes** - the three supplied meshes are fan-made models of existing chassis designs and are not in the repository. The 2D and procedural banners shown above use original geometry
- **Music** - the sermon page embeds four audio files of `resources/assets/`; the files and the built page are not in the repository
- **Fonts** - the welcome page embeds Orbitron under the SIL Open Font License 1.1; the font file is not in the repository
