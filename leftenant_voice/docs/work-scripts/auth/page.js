
const ui = {
  status: document.getElementById("service-status"),
  statusState: document.querySelector("#service-status .state"),
  statusFacts: document.querySelector("#service-status .facts"),
  statusError: document.querySelector("#service-status .status-error"),
  statusProgress: document.querySelector("#service-status .load-progress"),
  tokenForm: document.getElementById("token-form"),
  tokenClear: document.querySelector("#token-form .clear-token"),
  tokenInput: document.getElementById("token-input"),
  tokenState: document.getElementById("token-state"),
  engineSelect: document.getElementById("engine-select"),
  voiceSelect: document.getElementById("voice-select"),
  uploadForm: document.getElementById("upload-form"),
  uploadName: document.getElementById("upload-name"),
  uploadText: document.getElementById("upload-text"),
  uploadFile: document.getElementById("upload-file"),
  uploadedList: document.getElementById("uploaded-list"),
  speakForm: document.getElementById("speak-form"),
  speakText: document.getElementById("speak-text"),
  speakButton: document.getElementById("speak-button"),
  player: document.getElementById("player"),
  download: document.querySelector(".download"),
  loginSection: document.getElementById("login-section"),
  loginForm: document.getElementById("login-form"),
  loginPassword: document.getElementById("login-password"),
  loginButton: document.getElementById("login-button"),
  logoutButton: document.getElementById("logout-button"),
  appSection: document.getElementById("app-section"),
  apiTokenForm: document.getElementById("api-token-form"),
  apiTokenName: document.getElementById("api-token-name"),
  apiTokenCreate: document.getElementById("api-token-create"),
  apiTokenNew: document.getElementById("api-token-new"),
  apiTokenList: document.getElementById("api-token-list"),
  message: document.getElementById("message"),
};

let voices = {};
let uploaded = [];
let defaultEngine = null;
let serverBusy = false;
let speaking = false;
let audioUrl = null;
let healthTimer = null;

function setText(element, text) {
  if (element.textContent !== text) element.textContent = text;
}

function showMessage(text) {
  ui.message.textContent = text;
}

function clearMessage() {
  ui.message.textContent = "";
}

function stopPolling() {
  if (healthTimer !== null) {
    clearInterval(healthTimer);
    healthTimer = null;
  }
}

function showLogin() {
  stopPolling();
  ui.loginSection.hidden = false;
  ui.appSection.hidden = true;
  ui.logoutButton.hidden = true;
  ui.apiTokenNew.hidden = true;
  ui.apiTokenNew.querySelector("code").textContent = "";
}

function showApp() {
  ui.loginSection.hidden = true;
  ui.appSection.hidden = false;
  ui.logoutButton.hidden = false;
  loadSettings();
  loadVoices();
  loadTokens();
  pollHealth();
  if (healthTimer === null) healthTimer = setInterval(pollHealth, 2000);
}

async function checkSession() {
  try {
    const response = await fetch("/session");
    if (response.ok && (await response.json()).authenticated) {
      showApp();
      return;
    }
  } catch {
    // the service is not reachable; the login form is the screen to show
  }
  showLogin();
}

async function loadTokens() {
  try {
    const response = await fetch("/tokens");
    if (!response.ok) throw new Error(await errorDetail(response));
    fillTokens((await response.json()).tokens || []);
  } catch (error) {
    showMessage(error.message);
  }
}

function fillTokens(list) {
  ui.apiTokenList.replaceChildren();
  if (list.length === 0) {
    const item = document.createElement("li");
    item.className = "empty";
    item.textContent = "No API tokens yet.";
    ui.apiTokenList.append(item);
    return;
  }
  for (const token of list) {
    const item = document.createElement("li");
    const label = document.createElement("span");
    label.textContent = token.name + " · " + token.prefix + " · " + token.created;
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = "Revoke";
    button.addEventListener("click", () => revokeToken(token.name));
    item.append(label, button);
    ui.apiTokenList.append(item);
  }
}

async function revokeToken(name) {
  clearMessage();
  try {
    const response = await fetch("/tokens/" + encodeURIComponent(name), { method: "DELETE" });
    if (!response.ok) throw new Error(await errorDetail(response));
    await loadTokens();
  } catch (error) {
    showMessage(error.message);
  }
}

async function errorDetail(response) {
  let body = null;
  try {
    body = await response.json();
  } catch {
    // the body is not JSON; the status code is all there is
  }
  const detail = body && body.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail.map((item) => (item && item.msg ? item.msg : JSON.stringify(item))).join("; ");
  }
  return "the request failed with HTTP " + response.status;
}

function updateSpeakButton() {
  ui.speakButton.disabled = serverBusy || speaking || ui.speakText.value.trim() === "";
}

function fillVoices() {
  const names = voices[ui.engineSelect.value] || [];
  const previous = ui.voiceSelect.value;
  ui.voiceSelect.replaceChildren(...names.map((name) => new Option(name, name)));
  if (names.includes(previous)) ui.voiceSelect.value = previous;
}

function fillEngines() {
  const names = Object.keys(voices);
  const previous = ui.engineSelect.value;
  ui.engineSelect.replaceChildren(...names.map((name) => new Option(name, name)));
  if (names.includes(previous)) ui.engineSelect.value = previous;
  else if (defaultEngine && names.includes(defaultEngine)) ui.engineSelect.value = defaultEngine;
  fillVoices();
}

function fillUploaded() {
  ui.uploadedList.replaceChildren();
  if (uploaded.length === 0) {
    const item = document.createElement("li");
    item.className = "empty";
    item.textContent = "No cloned voices yet.";
    ui.uploadedList.append(item);
    return;
  }
  for (const name of uploaded) {
    const item = document.createElement("li");
    const label = document.createElement("span");
    label.textContent = name;
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = "Delete";
    button.addEventListener("click", () => deleteVoice(name));
    item.append(label, button);
    ui.uploadedList.append(item);
  }
}

async function loadVoices() {
  try {
    const response = await fetch("/voices");
    if (!response.ok) throw new Error(await errorDetail(response));
    const data = await response.json();
    voices = data.voices || {};
    uploaded = data.uploaded || [];
    fillEngines();
    fillUploaded();
  } catch (error) {
    showMessage(error.message);
  }
}

async function loadSettings() {
  try {
    const response = await fetch("/settings");
    if (!response.ok) throw new Error(await errorDetail(response));
    const settings = await response.json();
    defaultEngine = settings.default_engine || null;
    ui.tokenState.textContent = settings.hf_token_set ? "token is set" : "no token";
    if (settings.max_text_chars) ui.speakText.maxLength = settings.max_text_chars;
    if (defaultEngine && voices[defaultEngine]) {
      ui.engineSelect.value = defaultEngine;
      fillVoices();
    }
  } catch (error) {
    showMessage(error.message);
  }
}

async function setToken(token) {
  try {
    const response = await fetch("/settings/hf-token", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ token }),
    });
    if (!response.ok) throw new Error(await errorDetail(response));
    const result = await response.json();
    ui.tokenState.textContent = result.hf_token_set ? "token is set" : "no token";
    ui.tokenInput.value = "";
  } catch (error) {
    showMessage(error.message);
  }
}

async function deleteVoice(name) {
  clearMessage();
  try {
    const response = await fetch("/voices/" + encodeURIComponent(name), { method: "DELETE" });
    if (!response.ok) throw new Error(await errorDetail(response));
    await loadVoices();
  } catch (error) {
    showMessage(error.message);
  }
}

function renderHealth(data) {
  const state = data.state || "unknown";
  ui.status.dataset.state = state;
  setText(ui.statusState, "state: " + state);
  const facts = ["engine: " + (data.engine || "none"), "busy: " + (data.busy ? "yes" : "no")];
  if (data.seconds_until_unload !== null && data.seconds_until_unload !== undefined) {
    facts.push("unload in " + data.seconds_until_unload + " s");
  }
  setText(ui.statusFacts, facts.join(" · "));
  ui.statusError.hidden = !data.error;
  setText(ui.statusError, data.error || "");
  ui.statusProgress.hidden = !(state === "downloading" || state === "loading");
  serverBusy = Boolean(data.busy);
  updateSpeakButton();
}

async function pollHealth() {
  try {
    const response = await fetch("/health", { cache: "no-store" });
    if (!response.ok) throw new Error("health request failed");
    renderHealth(await response.json());
  } catch {
    ui.status.dataset.state = "unreachable";
    setText(ui.statusState, "service not reachable");
    setText(ui.statusFacts, "");
    ui.statusError.hidden = true;
    ui.statusProgress.hidden = true;
  }
}

ui.tokenForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  clearMessage();
  await setToken(ui.tokenInput.value);
});

ui.tokenClear.addEventListener("click", async () => {
  clearMessage();
  await setToken("");
});

ui.engineSelect.addEventListener("change", fillVoices);

ui.uploadForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  clearMessage();
  const body = new FormData();
  body.append("name", ui.uploadName.value.trim());
  body.append("text", ui.uploadText.value.trim());
  if (ui.uploadFile.files[0]) body.append("file", ui.uploadFile.files[0]);
  try {
    const response = await fetch("/voices", { method: "POST", body });
    if (!response.ok) throw new Error(await errorDetail(response));
    ui.uploadForm.reset();
    await loadVoices();
  } catch (error) {
    showMessage(error.message);
  }
});

ui.speakForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  clearMessage();
  const text = ui.speakText.value.trim();
  if (!text) return;
  speaking = true;
  updateSpeakButton();
  try {
    const response = await fetch("/speak", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, voice: ui.voiceSelect.value, engine: ui.engineSelect.value }),
    });
    if (!response.ok) throw new Error(await errorDetail(response));
    const blob = new Blob([await response.arrayBuffer()], { type: "audio/mpeg" });
    if (audioUrl) URL.revokeObjectURL(audioUrl);
    audioUrl = URL.createObjectURL(blob);
    ui.player.src = audioUrl;
    ui.player.hidden = false;
    ui.download.href = audioUrl;
    ui.download.hidden = false;
    ui.player.play().catch(() => {});
  } catch (error) {
    showMessage(error.message);
  } finally {
    speaking = false;
    updateSpeakButton();
  }
});

ui.loginForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  clearMessage();
  try {
    const response = await fetch("/login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ password: ui.loginPassword.value }),
    });
    if (!response.ok) throw new Error(await errorDetail(response));
    ui.loginPassword.value = "";
    showApp();
  } catch (error) {
    showMessage(error.message);
  }
});

ui.logoutButton.addEventListener("click", async () => {
  clearMessage();
  try {
    await fetch("/logout", { method: "POST" });
  } catch {
    // the cookie is gone with the service; the login form is still the screen to show
  }
  showLogin();
});

ui.apiTokenForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  clearMessage();
  ui.apiTokenNew.hidden = true;
  try {
    const response = await fetch("/tokens", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name: ui.apiTokenName.value.trim() }),
    });
    if (!response.ok) throw new Error(await errorDetail(response));
    const created = await response.json();
    ui.apiTokenNew.querySelector("code").textContent = created.token;
    ui.apiTokenNew.hidden = false;
    ui.apiTokenForm.reset();
    await loadTokens();
  } catch (error) {
    showMessage(error.message);
  }
});

ui.speakText.addEventListener("input", updateSpeakButton);

updateSpeakButton();
checkSession();
