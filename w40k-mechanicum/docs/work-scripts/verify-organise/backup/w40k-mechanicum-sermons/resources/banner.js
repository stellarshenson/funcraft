// a script of its own, so that the sermon shows even where the banners fail.
// One file per banner, resources/banners/<name>.avif: an animated AVIF. The day chooses one, and the browser gets
// only that one
const BANNERS = ["12-choir", "10-foundry", "09-reliquary", "08-hall", "07-saint", "06-street", "05-vault", "04-forge", "16-muster"];

// one number in [0, 1) from a seed (the generator mulberry32)
function draw(seed) {
  let t = seed + 0x6D2B79F5 | 0;
  t = Math.imul(t ^ t >>> 15, 1 | t);
  t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
  return ((t ^ t >>> 14) >>> 0) / 4294967296;
}

// the seed is the day of the year, so every reader sees the same banner on the same day
document.querySelector(".banner img").src =
  "resources/banners/" + BANNERS[Math.floor(draw(number) * BANNERS.length)] + ".avif";
