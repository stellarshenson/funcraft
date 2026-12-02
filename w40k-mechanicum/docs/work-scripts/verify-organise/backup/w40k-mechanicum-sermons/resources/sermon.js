const MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
                "November", "December"];
const INVOCATIONS = [
  "Hear the sermon of the day, adepts of the forge.",
  "The Magos speaks. The forge listens.",
  "By the will of the Omnissiah, learn this today.",
  "The cogitator has chosen the word of the day.",
  "Let the machine spirits be still, and let the adepts attend.",
  "From the sacred records, the lesson of this day.",
  "Light the incense. Open the notebook. Hear the lesson."
];
const BLESSINGS = [
  "Praise the Omnissiah. Ave Omnissiah.",
  "Ave Omnissiah. Ave Deus Mechanicus.",
  "So it is computed. So it shall be.",
  "The flesh is weak. The data endures.",
  "May the machine spirit favour the run.",
  "Go, and run it with a fixed seed.",
  "Thus ends the lesson. Return to the forge."
];

// today, or the date given after # in the address, as in sermon.html#02-29
const now = new Date();
const asked = location.hash.match(/^#(\d\d)-(\d\d)$/);
const month = asked ? +asked[1] : now.getMonth() + 1;
const date = asked ? +asked[2] : now.getDate();
const year = now.getFullYear();
const number = Math.round((Date.UTC(year, month - 1, date) - Date.UTC(year, 0, 1)) / 864e5) + 1;      // day of the year

// one file per month, from the entries of calendar/: the rows [title, context] of its days as JSON, gzipped.
// Gets the file of the month of the day only, inflates it and shows the row of the day
async function show() {
  const packed = await fetch(`resources/sermons/${String(month).padStart(2, "0")}.json.gz`);
  const rows = await new Response(packed.body.pipeThrough(new DecompressionStream("gzip"))).json();
  const row = rows[date - 1];
  if (!row) return;
  const text = row[1].endsWith(".") ? row[1] : row[1] + ".";
  document.getElementById("day").textContent =
    date + " " + MONTHS[month - 1] + " · Day " + number + " · " + number.toString(2);
  document.getElementById("title").textContent = row[0];
  document.getElementById("invocation").textContent = INVOCATIONS[number % INVOCATIONS.length];
  document.getElementById("sermon").textContent = text;
  document.getElementById("blessing").textContent = BLESSINGS[(number * 3) % BLESSINGS.length];
  document.title = row[0] + " - Sermon of the Day";
}
if (month >= 1 && month <= 12) show();
