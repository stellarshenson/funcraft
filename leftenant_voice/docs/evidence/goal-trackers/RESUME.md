# goal-trackers workflow

- Launched 2026-11-09 02:00, run id `wf_3ae17b68-f20`, task `wi51gz5ut`; script, brief and checkpoints in this folder
- Phases: Engines (plug-in layer, S2 Pro + AuK-Flash), Criteria (pm-tools trackers), Tests (make test, make test-functional), Fixes, Verify with one repair round
- Checkpoints: `engines.json`, `criteria.json` + `criteria.txt`, `tests.json`, `fixes.json`, `goal-trackers.json`, `verify-r<n>.json`
- Resume after a restart: `Workflow({scriptPath: "/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/goal-trackers/workflow.js"})` - a stage whose checkpoint says ok returns it unchanged and every finished file is reused
- State carried in from the service workflow `wf_f8501564-f28` (verdict pass): the image `registry.nas.stellars-tech.eu:8443/konrad.jelen/leftenant-voice/s2pro-tts:0.1.0` exists locally (18.7 GB, classic builder), compose served on GPU 0, native load 52 s and container load 267 s, the health start period is 300 s, `service/README.md` exists, no push was made and the GitLab project `konrad.jelen/leftenant-voice` does not exist yet
- Not to do here: any version bump or registry push, and any fix to the S2 Pro hiss defect - both wait for the Star Colonel
- 2026-11-09 02:03: launched as run `wf_3ae17b68-f20`, task `wi51gz5ut`. Resume: `Workflow({scriptPath: "/home/lab/workspace/private/funcraft/leftenant_voice/tmp/workflows/goal-trackers/workflow.js", resumeFromRunId: "wf_3ae17b68-f20"})`
