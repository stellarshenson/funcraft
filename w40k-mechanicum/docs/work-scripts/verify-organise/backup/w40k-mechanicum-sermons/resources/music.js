// a script of its own. A browser blocks sound before the first action of the reader on the page:
// then the first click or key press starts the music
const music = document.getElementById("music");
// starts the music, except while a radio plays: the radio script keeps the player of that radio in the radio row
const sound = () => { if (!document.querySelector(".radios iframe")) music.play(); };
music.play().catch(error => {
  if (error.name !== "NotAllowedError") return;      // the reader stopped the music before it began: nothing was blocked
  const start = event => {
    removeEventListener("pointerdown", start);
    removeEventListener("keydown", start);
    // a press of a radio button starts the radio, not the music; a press on the banner reaches the handler below
    if (!event.target.closest?.(".radios, .banner")) sound();
  };
  addEventListener("pointerdown", start);
  addEventListener("keydown", start);
});
// a click on the banner stops the music while it plays, and the next click on the banner plays it on. While a radio
// plays, the click stops the radio, as a press of its lit button does, and the music plays on. A click that closes
// a reward is not such a click: the reward lets clicks through to the page below it
document.querySelector(".banner").addEventListener("click", () => {
  if (getComputedStyle(document.getElementById("reward")).visibility === "visible") return;
  document.querySelector('.radios [aria-pressed="true"]')?.click();
  if (music.paused) sound(); else music.pause();
});
// a click on the sermon starts the music when it has ended or was stopped, and changes nothing while it plays or
// while a radio plays
document.querySelector(".cloth").addEventListener("click", () => {
  if (music.paused) sound();
});
