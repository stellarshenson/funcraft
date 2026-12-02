# w40k-mechanicum

A looping 19:6 banner GIF of a machine cathedral in the style of the Warhammer 40k Adeptus Mechanicus: a gothic nave with stained glass, red banners, candles and incense, ending at a towering altar-machine that calculates, with the Sacred A5000 enshrined at its heart. It is rendered in Blender with Cycles on the GPU from downloaded models plus procedural geometry. `resources/assets/reference/` holds the images the look follows.

## Output

| File | Contents |
|---|---|
| `out/01-mechanicum.gif` | the first version: nave, shrines, altar-machine, standing adepts |
| `out/02-mechanicum.gif` | a praying congregation, Mechanicus priests leading the rite, servitors, embroidered banners and drapes, Latin frieze and purity seals |
| `out/03-mechanicum-altar.gif` | the altar close-up with two priests and the near servitor |
| `out/04-forge.avif` | plate scene: forge, with the sigils of the Mechanicum and of Stellars Tech as satin goldwork on its drape; 2432 × 768, 30 frames per second |
| `out/05-vault.avif` | plate scene: vault, with the gear on the arch standing still; 2432 × 768, 30 frames per second |
| `out/06-street.avif` | plate scene: street, with the sigils of the Mechanicum and of Stellars Tech on its two front banners; 2432 × 768, 30 frames per second |
| `out/07-saint.avif` | plate scene: saint, with the sigils of the Mechanicum and of Stellars Tech on its two side banners, an Imperial Knight and the normal distribution in its stained glass windows, a Warhound Titan in its open entrance and a red light in one eye socket of the saint; 2432 × 768, 30 frames per second |
| `out/08-hall.gif` | plate scene: hall |
| `out/09-reliquary.gif` … `out/13-voidshrine.gif` | plate scenes: reliquary, foundry, scriptorium, choir, voidshrine |
| `out/sermons-calendar.md` | the Cult Mechanicus calendar: 366 daily entries for the BEHEMOTH welcome page, one mock holy day per date, each teaching one point of machine learning, statistics or data science |
| `out/w40k-mechanicum-sermons/`, `out/w40k-mechanicum-sermons.zip` | the sermon of the day as a package, `index.html` with a `resources` folder: one of eight scene banners, drawn with the day of the year as the seed, over an embroidered cloth; a script shows the calendar entry of today's date with the service badge of the day, one music file plays once, three prayer buttons each play a tune, and a download button gives the sermon with its badge as one image. A reader whose total of prayers reaches a holy number receives a seal and a sermon of `rewards.md`. `make sermon` builds it; `SERMON.md` describes the rebuild and `design-sermons-html.md` the design |
| `out/16-muster.avif` | the muster on the ramparts, after a picture of the owner: a crowd of 149,000 single figures that walks along the left rampart and stands on the right terrace, banners as simulated cloth with gold sigils, simulated fires and dust |

The GIFs are 1140 × 360 at 50 ms per frame. GIFs 01 to 03 have 40 frames (2 s loop) and come from `src/mechanicum.py`; the first survives as its GIF only. GIFs 08 to 13 have 80 frames (4 s loop) and come from generated plates: every moving element is cut out and rigged, flames follow a model of the air and smoke is simulated (`src/build-scene.sh`, `src/scenes.py`). `out/04-forge.avif` to `out/06-street.avif` come from the same pipeline as animated AVIFs of 2432 × 768 at 30 frames per second, 120 frames (4 s loop); the forge's drape and the street's two front banners carry the sigils as a texture on the cloth (`src/goldwork.py`). `out/16-muster.avif` is an animated AVIF of 2432 × 768 at 30 frames per second, 360 frames (12 s loop), from `src/muster.py`, `src/fire.py`, `src/dust.py` and `src/heraldry.py`. `DESIGN.md` describes the pipelines; its section 5.12 holds the approaches for cloth, crowd, fire and dust. The loop is exact: each render also produces the frame at phase 1.0 as `seam-check.png` in its frames folder, which must match `f000.png`.

The calendar is written in `calendar/`, one Markdown file per month. `references/calendar-plan.md` holds the title and the fact of every day, `references/calendar-brief.md` the writing rules. `python3 src/liturgy.py` checks all months and writes `out/sermons-calendar.md`.

## Running it

```
make assets     # medallion render → resources/assets/emblem.png, then banner, plaque and screen textures
make banner     # render wip/frames, then assemble the GIF
make previews   # front, side and top views of every downloaded model → wip/preview/models/
make mrproper   # move wip/, tmp/, logs/ and the generated caches and graphs to the trash; keeps src/, resources/, out/ and every tracked file
```

`make install-moge` rebuilds `.venv-moge`, the image-generation environment (diffusers `ZImagePipeline` and MoGe-2), from `requirements/moge.txt`.

Blender lives at `~/.local/opt/blender-4.5.9-linux-x64/blender`; the Makefile sets `CUDA_VISIBLE_DEVICES=1`. A frame takes about 13 s.

## Scene

- **Nave** - gothic sci-fi wall pieces in two storeys, stained glass behind their windows, sunlight shining through it as coloured shafts in the haze. Ribbed pillars carry gold priest statues and red banners with the cog-and-skull medallion and Latin mottos
- **Shrines** - four altars in the aisle, each holding an A5000 under a turning gear halo, with candelabra and candles
- **Altar-machine** - candle-lined steps, the "CALCULATING" screen, the Sacred A5000 in a gold tracery window lit by a beam, racks of cards with blinking green compute lights, the "OMNISSIAH COMPUTAT OMNIA" plaque, a skull in a turning sunburst, red drapes, cables and organ pipes rising out of frame
- **Figures** - everyone prays. A congregation of fourteen red-robed figures kneels in rows before the altar, a worshipper kneels beside each shrine, and hooded figures stand with hands pressed together. The Magus and a shock priest lead the rite from the top step with raised arms; the Dominus and a Magos bless the congregation; servitors bow at the steps and hang racked at the sides. Hooded praying priests stand as gold statues on the pillars
- **Decor** - servo-skulls with red lenses, cherubs carrying burning braziers, banner-bearing cherubs on the altar, guardian reliefs, reliquaries, swinging thuribles with rising incense
- **Embroidery and Latin** - banners embroidered in gold thread (lozenge borders, corner cogs, the medallion in a sunburst, a motto and a Latin verse), damask drapes, a carved frieze between the storeys (OMNISSIAH VULT, DEUS IN MACHINA, SPIRITUS MACHINAE LAUDETUR ...), purity seals with hand-lettered Latin prayers

## Layout

```
docs/                  design documents and trackers
references/            reference briefs and sources
resources/             inputs: assets/, models/
docs/model-sources/originals/   the SOURCE.txt record of every received model download; the downloads were removed to free space and are re-fetched from these sources
resources/assets/      received files (music, voice, reference pictures, owner pictures) and generated textures in use
resources/assets/reference/  the look to follow: reference images and links
src/                   generators and scripts
src/mechanicum.py      the scene and render loop
src/kit.py             bmesh primitives, shader-graph helper, animated materials
src/models.py          loads the downloads: joins, turns to face +Y, scales, origin at the base
src/emblem.py          renders the medallion for the banners
src/textures.py        banners, plaque and screen images
src/preview_models.py  model previews
src/assemble.py        frames → GIF
src/liturgy.py         checks the calendar, joins the months
src/seals.py           designs the seals of the reward sermons with the image model
src/badges.py          draws the service badge of every day with the image model
src/counter.py         prints a report of the prayers that the prayer counter has counted
calendar/              the Cult Mechanicus calendar, one file per month
rewards.md             the reward sermons of the sermon page, one entry per holy number
badges.md              what the service badge of every day shows, one line per day
wip/                   intermediate files, not deliverables (not in git): drafts (gen/), plates and depth (scene3d/), frames, previews, logs
out/                   finished deliverables: GIFs and AVIFs
logs/                  run logs
tmp/                   scratch and checkpoints
```

## Loop

Everything that moves is a function of `phase` in [0, 1) and completes whole cycles per loop: fans one full turn, shrine halos one tooth, the sunburst two rays (its rings are cut into 5-degree segments so they repeat too), censers, banners and servo-skulls one swing. The compute lights and the screen change state every 4 frames, 10 states per loop. The incense is two copies of one rising noise, a loop apart, cross-faded by phase, so phase 1.0 equals phase 0.0.

## Model licences

| Model | Author | Licence | Used as |
|---|---|---|---|
| Gothic scifi ruin | Terrain4Print | **CC BY-NC-SA 4.0** | nave walls |
| Servo_Skull | Plasmastorm | **CC BY-NC-SA 4.0** | servo-skulls |
| Mechanicus Magus | Wholan | **CC BY-NC-SA 4.0** | the Magus |
| Machine Cult Shock Priest | DakkaDakkaStore | **CC BY-NC-SA 4.0** | the shock priest |
| dominus | Mangaratiba | CC BY 4.0, remix of NC parts | the Dominus |
| Martian Magos | BloodyLeech | CC BY 4.0, remix of NC parts | the Magos |
| Servitor | JohntheMaker2020 | CC BY-SA 4.0 | bowing servitors |
| Cyborg / Servitor - In Storage | BigMrTong | **CC BY-NC-SA 4.0** | racked servitors |
| the praying monk | TreeZii | CC0 | congregation |
| Kneeling Figure Religious Statue | José Pedro | **CC BY-NC-SA 4.0** | congregation |
| Praying Saint | the_white_jackal | **CC BY-NC-SA 4.0** | congregation |
| Space cult Body guard praying/kneeling | Bootlegfiledealer | CC BY 4.0 | congregation |
| Praying Cultist | Yasashii | **CC BY-NC 4.0** | standing worshippers |
| Praying Jesus Christ Statue | MAY3D | **CC BY-NC 4.0** | standing worshippers |
| Priest statue | Terrain4Print | **CC BY-NC-SA 4.0** | pillar statues |
| WH40K Cherub and brazier | Helforged_Miniatures | CC BY 4.0 | cherub braziers |
| Banner Cherub Buddies | Ellie_Valkyrie | **CC BY-NC-SA 4.0** | altar cherubs |
| Guardians of Omnissiah | Vontragg | **CC BY-NC-SA 4.0** | wall reliefs |
| Gothic monstrance/reliquary | AveSavaria | CC0 | reliquaries |
| Human skull | Peter from Belgium | CC0 | altar skull |
| Geforce RTX 3060/3070 (fan only) | printiks | CC BY 4.0 | A5000 fan |
| Thurible/Censer Prop | MickyBMan | CC BY-SA 4.0 | thuribles |
| Brass Candleholders | Tina (Poly Haven) | CC0 | candelabra |
| Gothic Window | skimbal | CC BY 4.0 | altar tracery window |
| Adeptus Mechanicus Symbol | con-f-use | CC BY-SA 4.0 | medallion, banner emblem |

> [!WARNING]
> Most of the figures carry non-commercial licences, and the priests, servitors, servo-skulls, cherubs and medallion are fan-made Games Workshop designs. The GIF is fine for personal use; check before using it anywhere commercial. The A5000 card is modelled here; "RTX A5000" is an NVIDIA product name.

The other received downloads are not used yet; `docs/model-sources/originals/` keeps the `SOURCE.txt` of each, with author and licence, and the downloads were removed to free space. `make assets`, `make previews` and `make banner` need them re-fetched into `resources/models/originals/` first.
