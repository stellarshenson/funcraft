# s2pro-fade - S2 Pro level drift and Scottish accent

The fade comes from rendering a whole paragraph as one request. One request per sentence holds the level. No documented accent tag makes the grimaldus clone Scottish by the classifier; three variants are delivered for judgement by ear.

## Cause

- `speak_s2pro.py` sends each paragraph (300-400 bytes, 18-24 s of audio) as one request. The fish-speech code splits text only at `<|speaker:N|>` tags (`split_text_by_speaker`), so a plain paragraph is one batch whatever `chunk_length` says (log line: "Split into 0 turns, grouped into 1 batches")
- The plain and the Scottish trial render used the same script, settings and seed 42; the only difference was the `[Scottish accent]` prefix. The prefix did not remove the fade: the same paragraphs rendered fresh with it still drift (see the test). The trial's Scottish file held its level by chance of the random path
- Test (`wip/s2pro-fade/cause/`, voiced level in dBFS per 5 s of one request):

| Request | Levels per 5 s |
|---|---|
| paragraph 2 whole, seed 42 | -28.2, -25.1, -29.8, -28.9 |
| paragraph 2 whole, seed 7 | -25.7, -27.9, -28.8, -29.8 |
| paragraph 2 whole with `[Scottish accent]` | -28.8, -25.8, -26.2, -26.7 |
| paragraph 3 whole, seed 42 | -21.8, -25.6, -24.0, -24.2 |
| paragraph 3 whole with `[Scottish accent]` | -23.3, -24.6, -28.0, -27.2 |
| paragraph 2 sentence by sentence | -22.2, -21.9, -23.4, -22.0, -20.8 (one level per sentence) |
| paragraph 3 sentence by sentence | -21.6, -21.8, -22.7, -24.0 |

- A long request drifts down 3 to 8 dB and sits below the level of short requests; short requests hold -21 to -24 dB. Documentation checked: the model card and `docs/en/inference.md` give sampling defaults (temperature 0.7, top-p 0.7, top-k 30) and no level guidance; the technical report claims stable long-form synthesis and names no drift setting. Sampling settings were therefore left at the defaults for the plain render

## Fix

- One request per sentence (`split_sentences` of `src/speak_text.py`), same model revision, reference, defaults and seed 42 per request, joined with 0.4 s digital-silence pauses (`render_jobs.py`, `join_pieces.py`)
- What the native fix leaves (sentence spread 4.6 dB plain, 7.5 to 9.2 dB with tags): gain per sentence piece to the file's median voiced level (`level_pieces.py`, gains -4.5 to +6.9 dB). Pauses between sentences stay digital silence; the 5th and 10th percentile frame level inside pieces moved by at most 0.7 dB

## Accent

Documented forms found: free-form `[tag]` text anywhere in the text (model card: "[with strong accent]" among the common tags); `docs.fish.audio` emotion guide: sentence-level cues work best at the start of a sentence, tags can be combined, natural-language descriptions are allowed. No accent-specific page exists. Eleven variants were rendered sentence by sentence (19 sentences each) and scored with `Jzuluaga/accent-id-commonaccent_ecapa` (raw scores, not probabilities; real Scottish sample from its repository: Scotland 0.503, margin +0.328; the Doctor reference by Capaldi: top England, margin -0.42):

| Variant | Control written before each sentence | Sampling | Mean Scotland score | Mean margin to best other class |
|---|---|---|---|---|
| plain | none | default | 0.099 | -0.530 |
| a4 | `[speaking with a thick Glaswegian Scottish brogue]` | default | 0.150 | -0.473 |
| b3 | `[speaking with a thick Glaswegian Scottish brogue]` | temperature 1.0, top-p 0.9 | 0.149 | -0.477 |
| a3 | `[thick Scottish accent]` | default | 0.137 | -0.472 |
| a1 | `[Scottish accent]` | default | 0.137 | -0.484 |
| a2 | `[with strong Scottish accent]` | default | 0.133 | -0.482 |
| a5 | `[strong Scottish accent, rolling r sounds]` | default | 0.124 | -0.479 |
| b1 | `[Scottish accent][with strong accent][Scottish English]` | default | 0.133 | -0.487 |
| b2 | `[Scottish accent]` | temperature 1.0, top-p 0.9 | 0.140 | -0.492 |
| b4 | `[with strong accent][Scottish accent]` | default | 0.125 | -0.486 |
| b5 | `[Scottish accent][strong Scottish accent][thick Scottish brogue]` | temperature 0.9, top-p 0.85 | 0.128 | -0.482 |

Every tag raises the Scotland score a little (0.10 to 0.15) and no sentence of any variant is classed Scotland: the classifier still hears England (a few Canada or US). By this classifier no documented form gives a Scottish accent to the clone; the reference recording's accent dominates. Delivered, best first by mean margin and score:

1. `out/trial/status-grimaldus-s2pro-scottish-1.mp3` - variant a4
2. `out/trial/status-grimaldus-s2pro-scottish-2.mp3` - variant b3
3. `out/trial/status-grimaldus-s2pro-scottish-3.mp3` - variant a3

## Measures before and after

Level in voiced-frame dBFS per sentence (Nemotron word times); bars: paragraph range at most 3 dB, file range at most 4 dB, WER at most 10 %, own centroid highest, peak below 0.999, longest pause in a paragraph at most 1.5 s.

| Measure | Trial plain (mp3) | Trial Scottish (mp3) | Fixed plain | Scottish 1 (a4) | Scottish 2 (b3) | Scottish 3 (a3) |
|---|---|---|---|---|---|---|
| Duration s | 90.1 | 94.2 | 95.6 | 100.3 | 99.7 | 101.3 |
| Worst paragraph range dB | 9.3 | 5.3 | 0.4 | 0.4 | 0.5 | 0.4 |
| File range dB | 12.0 | 5.9 | 0.5 | 0.6 | 0.5 | 0.4 |
| Overall words/s | 2.55 | 2.44 | 2.41 | 2.29 | 2.31 | 2.27 |
| Articulation words/s | 2.80 | 2.65 | 2.80 | 2.59 | 2.62 | 2.63 |
| WER | 0.0 | 0.0 | 0.004 (grimaldus heard as grimaldi) | 0.0 | 0.0 | 0.0 |
| Similarity to grimaldus centroid | 0.654 | 0.684 | 0.779 | 0.779 | 0.811 | 0.785 |
| Next centroid (dijkstra) | 0.294 | 0.279 | 0.352 | 0.433 | 0.413 | 0.410 |
| Peak | 0.760 | 0.850 | 0.755 | 0.895 | 0.980 | 0.795 |
| Longest pause in a paragraph s | 0.81 | 0.61 | 1.29 | 0.74 | 0.85 | 1.26 |
| Scotland score (whole file) / margin | 0.101 / -0.613 | 0.132 / -0.584 | 0.107 / -0.594 | 0.158 / -0.549 | 0.157 / -0.554 | 0.148 / -0.559 |

All bars are met by the four new files. The trial's Scottish file did not meet the paragraph bar either (5.3 dB). The trial's own measure for the accent is not in `tts-trial/s2pro.json` (it does not exist yet); the classifier above is the measure used here.

## Pictures and files

- Level curves: `wip/preview/s2pro-fade/` (`status-grimaldus-s2pro.png` before, `plain-fixed.png`, `a4-fixed.png`, `b3-fixed.png`, `a3-fixed.png`, `status-grimaldus-s2pro-scottish.png`)
- Scripts: `render_jobs.py`, `make_render_jobs.py`, `join_pieces.py`, `level_pieces.py`, `piece_levels.py`, `fade_stat.py`, `accent_id.py`, `accent_score.py`, `accent_pieces.py`, `measure_cpu.py` (the ming-status measure on the CPU), `level.py` in this folder
- Work files: `wip/s2pro-fade/` (pieces, joined WAVs, ASR and measure JSON, accent scores); logs `wip/logs/s2pro-fade-*.log`
- Not run: other documented settings (chunking by speaker tags with iterative prompting) and a text re-spelling for the accent, which is a text change rather than the accent control
