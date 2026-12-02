// a script of its own: one thin button per radio, [label, YouTube video, earliest second of a start, length of the
// video in seconds]. A radio is the sound of a YouTube video. A press of its button puts the YouTube player into the
// page, in a frame that the reader does not see; the player starts the video at a second drawn at random between
// the earliest second and the end, and repeats the video without end. One radio plays at a time, and the music of
// the page stops when a radio starts. A second press of the button removes the player
const RADIOS = [["Holy Mars Radio", "VMs_p5EWri4", 34, 10825], ["Holy Terra Radio", "k5xDyG72wHE", 0, 10839],
                ["Forge Radio", "M3D9TYNRXwY", 0, 4633], ["Cogitator Radio", "M3D9TYNRXwY", 319, 4633]];
const radios = document.querySelector(".radios");
const player = document.createElement("iframe");
player.title = "Radio";
player.allow = "autoplay";                  // the player may start with sound after the press of a button in this page
player.referrerPolicy = "strict-origin-when-cross-origin";      // YouTube refuses a player that does not name the host of its page
let stopped;                                // whether the last press of a radio button stopped the music of the page

// plays the radio of one button and no other; without a button no radio plays
function listen(button, video, earliest, length) {
  for (const other of radios.querySelectorAll("button")) other.setAttribute("aria-pressed", other === button);
  player.remove();
  if (!button) return;
  const music = document.getElementById("music");
  stopped = !music.paused;
  music.pause();
  const start = Math.floor(earliest + Math.random() * (length - earliest));
  player.src = `https://www.youtube-nocookie.com/embed/${video}?autoplay=1&loop=1&playlist=${video}&start=${start}`;
  radios.append(player);
}
// a host whose content policy forbids the frame of the player, as the lab viewer does, leaves the radio silent: the
// button then goes out, and the music that the press stopped plays on
document.addEventListener("securitypolicyviolation", event => {
  if (event.effectiveDirective !== "frame-src") return;
  listen();
  if (stopped) document.getElementById("music").play();
});

for (const [label, video, earliest, length] of RADIOS) {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = label;
  button.setAttribute("aria-pressed", "false");
  button.addEventListener("click", () => button.getAttribute("aria-pressed") === "true" ? listen() : listen(button, video, earliest, length));
  radios.append(button);
}
