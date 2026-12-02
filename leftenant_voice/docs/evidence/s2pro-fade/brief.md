# s2pro-fade - the S2 Pro grimaldus renders fade out toward each paragraph end

The Star Colonel said on 2026-11-07 at about 15:00: "`out/trial/status-grimaldus-s2pro.wav` - by the end of each paragraph the volume is lower and lower and lower until barely audible". Measured on that file (RMS per 0.5 s): each paragraph starts near -17 to -23 dB and falls to -37 to -51 dB before its end, then the next paragraph starts loud again. Find the cause and make S2 Pro renders that keep their level, for the plain render and the Scottish render.

- `P` = `/home/lab/workspace/private/funcraft/leftenant_voice`; `W` = `P/tmp/workflows/s2pro-fade`; `T` = `P/tmp/workflows/tts-trial` (its `brief.md` rules apply; its S2 Pro agent wrote `P/wip/tts-trial/s2pro/speak_s2pro.py`, `run.sh`, `T/s2pro.md`, `T/s2pro.json`)
- Inputs: `P/out/trial/status-grimaldus-s2pro.wav`, and `P/out/trial/status-grimaldus-s2pro-scottish.wav` once the trial writes it
- Outputs: `P/out/trial/status-grimaldus-s2pro-fixed.mp3` and up to three `P/out/trial/status-grimaldus-s2pro-scottish-<n>.mp3` (see the verdict below); work files `P/wip/s2pro-fade/`; documents `W/`

## The Star Colonel's verdict at 15:14

"`out/trial/status-grimaldus-s2pro-scottish.wav` - this is generally good, but no scottish accent, despite asked; but defect from `out/trial/status-grimaldus-s2pro.mp3` was eliminated (the lowering volume until barely audible)". So:

- The Scottish render does not fade. Compare how the trial made it with how it made the plain render (script, request size, the accent instruction, settings, logs in `P/wip/logs/tts-trial-s2pro-*`): the difference is the first suspect for the cause of the fade, and the first fix to test
- The Scottish render has no Scottish accent by ear. Make the accent heard: read the S2 Pro documentation for every documented form of accent control (inline tags, instruction or description text, its position, strength words, examples) and try them; measure each try with an English accent classifier, for example the SpeechBrain model `Jzuluaga/accent-id-commonaccent_ecapa` (its classes include Scotland; SpeechBrain is in `.venv-tools`; download allowed), on the whole render and per paragraph, against the plain render as the baseline. Deliver up to three accent variants, best first, as `P/out/trial/status-grimaldus-s2pro-scottish-<n>.mp3`, each with its control written out, so the Star Colonel can judge them by ear. Keep the grimaldus voice (ECAPA own highest) and no fade (the level bars below). If no documented form gives a Scottish accent by the classifier, say so with the scores
- The trial's own `status-grimaldus-s2pro-scottish` files stay as they are; the fixed plain render is `status-grimaldus-s2pro-fixed`

## Conduct

- Skip every session-start step: no journal, no memory files, no personality, no task tools
- Wait, without a deadline, until `T/s2pro.json` exists (the trial's S2 Pro agent has finished); check in calls of at most 10 minutes. The trial's files, including `speak_s2pro.py` and the two input renders, are read-only for you; your scripts go under `W/`
- `T/brief.md` sections Conduct and GPUs apply (GPU 2 only through `P/tmp/workflows/gpu2-queue.sh`, no deadline; installs only through make files; no NAS archive). The only control is the Scottish accent of the Scottish render, exactly as the trial set it
- No commit. Delete only with `trash-put`. Never kill a process that is not yours

## Steps

1. **Find the cause** - per paragraph: the level curve (RMS per 0.5 s and per sentence) and the generated length; read `speak_s2pro.py` (request size, sampling settings, chunk length, iterative prompting, reference, any normalisation or fade in the join) and the S2 Pro documentation and model card (Hugging Face `fishaudio/s2-pro`, the fish-speech repository; web access allowed) for known level drift over long generations and the settings it recommends. Test the cause: one paragraph rendered as one request against the same paragraph rendered sentence by sentence, and with the documented settings
2. **Fix, native first** - choose by the cause: shorter requests (one sentence or a few per request, joined with 0.4 s pauses as `src/speak.py` does), the settings the documentation recommends, or iterative prompting with the previous chunk. A level correction after synthesis (gain per sentence to a common loudness, BS.1770 or RMS of voiced frames) is allowed only for what the native fix leaves, and must not raise noise in pauses. Render both outputs with the chosen fix
3. **Measure** both outputs and both inputs: level per sentence (RMS of voiced frames, dB) and its range inside each paragraph (bar: at most 3 dB) and over the whole file (bar: at most 4 dB); duration; overall and articulation rate as `P/tmp/workflows/ming-status/measure.py`; word error rate of a fresh Nemotron transcript against `P/tmp/workflows/ming-status/status-plain.txt` (at most 10 %); ECAPA similarity to the grimaldus centroid and every other centroid in `P/wip/voices/*/centroid.npy` (own the highest); peak below 0.999; longest silence inside a paragraph (at most 1.5 s); for the Scottish output, whether the accent is still there by the trial's own measure

## Write

`W/s2pro-fade.md` (the cause with the test that shows it, the fix, a before-and-after table of every measure, the level curves as pictures in `P/wip/preview/s2pro-fade/`) and `W/s2pro-fade.json` (`status` `ok` or `failed`, `checkpoint`, `summary` with the numbers, `artifacts`, `error`). At start: if `W/s2pro-fade.json` says `ok` and its artifacts exist, return it unchanged; otherwise reuse every finished file. Stop rule: five different fixes for one error, then `failed` with the last error


**Rule of 2026-11-07 15:06 (the Star Colonel: "keep only mp3s", "i mean out files", "those that are final").** Every final render in `P/out/` is kept as MP3 only: the WAVs that were there are in the trash, and each has an `.mp3` of the same name (`soundfile` reads MP3 in `.venv-tools` and `.venv-fish`). Read the MP3 where this brief names an `out/` WAV. Write your own outputs as WAV for measuring; when your checks are done, convert each to `<name>.mp3` (`ffmpeg -codec:a libmp3lame -q:a 2`), confirm the lengths agree within 0.2 s, and move the WAV to the trash with `trash-put`. Work files under `P/wip/` stay WAV.

A first run of this brief was stopped at 15:15 for the verdict above; reuse its scripts in `W/`.
