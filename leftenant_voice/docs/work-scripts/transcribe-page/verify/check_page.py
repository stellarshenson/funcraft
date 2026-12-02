"""Compare the page's transcription and model controls with service/asr.py and service/app.py."""
import re
import sys

sys.path.insert(0, "/home/lab/workspace/private/funcraft/leftenant_voice/service")
import asr  # noqa: E402

PAGE = "/home/lab/workspace/private/funcraft/leftenant_voice/service/static/index.html"
page = open(PAGE, encoding="utf-8").read()

failures = []

def check(label, condition, detail=""):
    print(("PASS " if condition else "FAIL ") + label + ((" :: " + detail) if detail else ""))
    if not condition:
        failures.append(label + ((" :: " + detail) if detail else ""))

# 1. Language select values versus asr.LANGUAGES
select = page.split('id="transcribe-language"', 1)[1].split("</select>", 1)[0]
values = re.findall(r'<option value="([^"]*)">', select)
expected = ["as spoken", *asr.LANGUAGES]
check("language option count is 41", len(values) == 41, str(len(values)))
check("language values equal asr.LANGUAGES plus as spoken", values == expected,
      "" if values == expected else "page=%r expected=%r" % (values, expected))
check("as spoken is the first option", values[:1] == ["as spoken"], repr(values[:1]))
check("LANGUAGES has 40 entries", len(asr.LANGUAGES) == 40, str(len(asr.LANGUAGES)))

# 2. Wording select
wording = page.split('id="transcribe-wording"', 1)[1].split("</select>", 1)[0]
wording_values = re.findall(r'<option value="([^"]*)">', wording)
check("wording values are readable then verbatim", wording_values == ["readable", "verbatim"], repr(wording_values))
check("wording default is readable (first option)", wording_values[:1] == ["readable"])

# 3. File input formats
check("file input accepts the five formats", 'accept=".mp3,.m4a,.wav,.flac,.ogg"' in page)

# 4. FormData fields in the transcribe submit handler
handler = page.split('ui.transcribeForm.addEventListener("submit"', 1)[1].split("ui.loginForm", 1)[0]
appends = re.findall(r'body\.append\("([^"]+)"', handler)
check("FormData fields are file, language, wording, context", appends == ["file", "language", "wording", "context"], repr(appends))
check("transcribe posts to /transcribe", 'fetch("/transcribe"' in handler)
check("transcribe displays the returned text", "response.json()).text" in handler)
check("transcribe has a busy flag around the request", "transcribeBusy.hidden = false" in handler and "transcribeBusy.hidden = true" in handler)
check("transcribe has an error area", "showTranscribeError" in handler and 'id="transcribe-error"' in page)
check("busy note names the 67.5 GB first load", "67.5 GB" in page and "first use" in page)
check("busy note is hidden by default", '<p id="transcribe-busy" class="hint" role="status" hidden>' in page)

# 5. Models list
check("models list fetches GET /models", 'fetch("/models"' in page)
check("models loaded on app show", "loadModels();" in page.split("function showApp()", 1)[1].split("}", 1)[0])
check("models row shows name, HF id, size and loaded state",
      "model.name" in page and "model.model" in page and "formatBytes(model.bytes)" in page and "model.loaded" in page,
      "")
delete_body = page[page.index("async function deleteModel"):page.index("async function errorDetail")]
check("models refreshed after a delete", "await loadModels();" in delete_body and delete_body.index("await loadModels();") > delete_body.index("freed_bytes"))
check("delete calls DELETE /models/<name>", 'fetch("/models/" + encodeURIComponent(name), { method: "DELETE" })' in page)
check("delete reports the freed bytes", "result.freed_bytes" in page and "freed" in page)
check("delete reports the re-download consequence", "next use downloads the model again" in page)
check("delete confirms in two steps", 'button.textContent = "Confirm delete"' in page and 'button.dataset.armed = "yes"' in page)
check("models errors use the section error area", 'id="models-error"' in page and "showModelsError(error.message)" in page)

# 6. Endpoint signature cross-check from source text
app_py = open("/home/lab/workspace/private/funcraft/leftenant_voice/service/app.py", encoding="utf-8").read()
check("app.py declares POST /transcribe with file, language, wording, context",
      '@app.post("/transcribe")' in app_py and 'file: UploadFile = File(...)' in app_py
      and 'language: str = Form(asr.AUTO_LANGUAGE)' in app_py
      and 'wording: str = Form("readable")' in app_py and 'context: str = Form("")' in app_py)
check("app.py declares GET /models", '@app.get("/models")' in app_py)
check("app.py declares DELETE /models/{name}", '@app.delete("/models/{name}")' in app_py)
check("app.py returns deleted and freed_bytes", 'return {"deleted": name, "freed_bytes": freed}' in app_py)
check("describe() fields match the page's reads", '{"name": name, "model": MODELS[name], "path": str(path), "cached": path.is_dir(),' in
      open("/home/lab/workspace/private/funcraft/leftenant_voice/service/models.py", encoding="utf-8").read())

# 7. Existing page style reused
check("transcribe section uses form, label and actions like the page", '<form id="transcribe-form">' in page and '<div class="actions">' in page)
check("transcribe section follows Generate", page.index("<h2>Generate</h2>") < page.index("<h2>Transcribe</h2>"))
check("models subsection is inside Settings with h3", '<h3>Models</h3>' in page
      and page.index("<h2>Settings</h2>") < page.index("<h3>Models</h3>") < page.index("<h2>Voice</h2>"))

print()
print("FAILURES:", len(failures))
for item in failures:
    print(" -", item)
sys.exit(1 if failures else 0)
