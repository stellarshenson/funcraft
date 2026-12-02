// a script of its own: the service badge of the day and the holy download button.
// One badge per day, from src/badges.py: the file resources/badges/<mm-dd>.avif. BADGES holds the width and the
// height of every badge in one row per month, so the text is laid out before the badge arrives. The browser gets
// the badge of the day only
const BADGES = [[[236,240],[240,238],[143,240],[179,240],[205,240],[240,240],[240,236],[178,240],[154,240],[240,239],[240,238],[179,240],[222,240],[210,240],[240,235],[143,240],[208,240],[178,240],[231,240],[240,239],[240,238],[149,240],[240,237],[236,240],[240,235],[181,240],[193,240],[147,240],[240,236],[240,239],[135,240]],[[240,237],[240,239],[135,240],[240,239],[181,240],[240,240],[238,240],[205,240],[237,240],[240,239],[237,240],[240,239],[181,240],[238,240],[170,240],[204,240],[204,240],[240,238],[178,240],[134,240],[240,236],[208,240],[240,238],[237,240],[127,240],[205,240],[182,240],[238,240],[206,240]],[[240,236],[240,236],[188,240],[142,240],[173,240],[240,240],[237,240],[240,239],[134,240],[203,240],[212,240],[181,240],[240,237],[240,238],[203,240],[238,240],[147,240],[240,239],[240,240],[180,240],[240,239],[238,240],[239,240],[240,240],[240,239],[237,240],[178,240],[209,240],[166,240],[240,237],[240,239]],[[203,240],[240,238],[238,240],[240,239],[177,240],[200,240],[240,236],[239,240],[240,240],[200,240],[232,240],[180,240],[239,240],[204,240],[135,240],[240,240],[239,240],[208,240],[177,240],[240,234],[141,240],[240,237],[208,240],[240,236],[158,240],[240,236],[186,240],[207,240],[240,237],[142,240]],[[240,234],[240,239],[205,240],[240,238],[240,240],[179,240],[238,240],[201,240],[240,238],[240,239],[206,240],[202,240],[179,240],[238,240],[240,239],[156,240],[202,240],[240,238],[240,239],[179,240],[194,240],[131,240],[240,234],[240,237],[202,240],[236,240],[240,235],[179,240],[239,240],[204,240],[240,233]],[[240,237],[238,240],[204,240],[160,240],[182,240],[240,238],[240,239],[203,240],[136,240],[238,240],[236,240],[179,240],[200,240],[239,240],[145,240],[239,240],[203,240],[240,239],[237,240],[239,240],[185,240],[180,240],[240,237],[240,240],[133,240],[200,240],[203,240],[238,240],[238,240],[206,240]],[[238,240],[240,235],[133,240],[205,240],[187,240],[240,238],[240,239],[240,240],[150,240],[240,236],[240,234],[179,240],[202,240],[145,240],[240,237],[207,240],[217,240],[156,240],[208,240],[179,240],[177,240],[237,240],[127,240],[240,239],[240,240],[140,240],[149,240],[182,240],[239,240],[240,238],[240,240]],[[238,240],[240,239],[135,240],[204,240],[179,240],[213,240],[240,238],[238,240],[139,240],[210,240],[237,240],[240,234],[184,240],[144,240],[201,240],[237,240],[239,240],[133,240],[208,240],[240,235],[185,240],[240,239],[138,240],[198,240],[240,237],[240,238],[208,240],[207,240],[182,240],[240,239],[240,240]],[[240,238],[166,240],[205,240],[126,240],[184,240],[239,240],[240,235],[203,240],[132,240],[239,240],[240,236],[205,240],[235,240],[185,240],[235,240],[167,240],[212,240],[237,240],[237,240],[238,240],[179,240],[151,240],[240,229],[238,240],[240,238],[154,240],[196,240],[178,240],[202,240],[238,240]],[[240,235],[239,240],[192,240],[137,240],[145,240],[240,240],[141,240],[209,240],[176,240],[240,240],[239,240],[214,240],[152,240],[240,239],[240,239],[183,240],[205,240],[148,240],[240,237],[240,238],[124,240],[181,240],[238,240],[240,237],[238,240],[240,239],[126,240],[240,236],[201,240],[180,240],[240,234]],[[237,240],[240,238],[240,239],[143,240],[176,240],[237,240],[240,240],[204,240],[202,240],[205,240],[240,240],[178,240],[207,240],[171,240],[239,240],[239,240],[191,240],[139,240],[179,240],[239,240],[239,240],[138,240],[240,237],[127,240],[240,238],[208,240],[176,240],[137,240],[240,239],[239,240]],[[240,238],[239,240],[209,240],[162,240],[184,240],[238,240],[239,240],[238,240],[240,236],[204,240],[237,240],[178,240],[240,237],[240,238],[239,240],[240,234],[240,236],[205,240],[186,240],[240,238],[240,238],[239,240],[240,237],[179,240],[240,239],[156,240],[239,240],[240,240],[144,240],[177,240],[239,240]]];
const patch = BADGES[month - 1]?.[date - 1];
const today = String(month).padStart(2, "0") + "-" + String(date).padStart(2, "0");
const badge = document.getElementById("badge");
if (patch) {
  [badge.width, badge.height] = patch;
  badge.src = `resources/badges/${today}.avif`;
  badge.hidden = false;
}

// the keepsake: a sermon with its badge as one PNG image, 1000 pixels wide, drawn on a canvas in the colours of the
// cloth. picture is the address of the badge, head a line above the title, note a line in italics below it, text
// the sermon and foot the closing lines
async function keepsake(picture, head, title, note, text, foot) {
  const image = new Image();
  image.src = picture;
  await image.decode();
  const canvas = document.createElement("canvas");
  const pen = canvas.getContext("2d");
  const serif = 'Georgia, "Times New Roman", serif';
  const width = 1000, margin = 96, gold = "#c2923a", bone = "#e6d3a8";
  const tall = Math.min(image.naturalHeight, 300), wide = image.naturalWidth * tall / image.naturalHeight;
  // every row: text, font, colour, height of a line, room below the row, space between its letters
  const rows = [[head.toUpperCase(), `21px ${serif}`, gold, 32, 6, "3px"], [title, `46px ${serif}`, gold, 56, 30, "1px"],
                [note, `italic 25px ${serif}`, bone, 36, 16, "0px"], [text, `29px ${serif}`, bone, 45, 22, "0px"],
                ...foot.map(line => [line.toUpperCase(), `21px ${serif}`, gold, 34, 0, "3px"])];
  // breaks every row into lines that fit between the margins
  for (const row of rows) {
    pen.font = row[1];
    pen.letterSpacing = row[5];
    const lines = [""];
    for (const word of row[0].split(" ")) {
      const longer = (lines.at(-1) + " " + word).trim();
      if (pen.measureText(longer).width > width - 2 * margin && lines.at(-1)) lines.push(word); else lines[lines.length - 1] = longer;
    }
    row[0] = lines;
  }
  canvas.width = width;
  canvas.height = margin + tall + 34 + rows.reduce((sum, row) => sum + row[0].length * row[3] + row[4], 0) + margin - 20;

  // the cloth, its edge, its seam and its four corner cogs
  const glow = pen.createRadialGradient(width / 2, 0, 0, width / 2, 0, canvas.height);
  for (const [stop, colour] of [[0, "#71201c"], [.55, "#581613"], [1, "#2e0b09"]]) glow.addColorStop(stop, colour);
  pen.fillStyle = glow;
  pen.fillRect(0, 0, width, canvas.height);
  pen.strokeStyle = "#7a5a22";
  pen.lineWidth = 6;
  pen.strokeRect(12, 12, width - 24, canvas.height - 24);
  pen.strokeStyle = gold;
  pen.lineWidth = 3;
  pen.setLineDash([20, 11]);
  pen.strokeRect(30, 30, width - 60, canvas.height - 60);
  for (const [x, y] of [[66, 66], [width - 66, 66], [66, canvas.height - 66], [width - 66, canvas.height - 66]]) {
    const ring = (radius, line, dash, fill) => {
      pen.beginPath();
      pen.arc(x, y, radius, 0, 2 * Math.PI);
      pen.lineWidth = line;
      pen.setLineDash(dash);
      pen.fillStyle = fill;
      pen.fill();
      if (line) pen.stroke();
    };
    ring(17, 9, [6.68, 6.68], "#2e0b09");      // the teeth: eight dashes around the ring
    ring(11, 2, [], "#2e0b09");
    ring(3.6, 0, [], gold);
  }
  pen.setLineDash([]);

  // the badge with its shadow, then the rows, each line centred
  pen.shadowColor = "rgba(0, 0, 0, .6)";
  pen.shadowBlur = 16;
  pen.shadowOffsetY = 8;
  pen.drawImage(image, (width - wide) / 2, margin - 20, wide, tall);
  pen.shadowColor = "transparent";
  pen.textAlign = "center";
  let y = margin - 20 + tall + 34;
  for (const [lines, font, colour, step, room, spacing] of rows) {
    pen.font = font;
    pen.letterSpacing = spacing;
    pen.fillStyle = colour;
    for (const line of lines) pen.fillText(line, width / 2, (y += step) - step * .28);
    if (font.startsWith("46px")) {            // the dashed rule below the title, as on the page
      pen.strokeStyle = "#7a5a22";
      pen.lineWidth = 3;
      pen.setLineDash([12, 8]);
      pen.beginPath();
      pen.moveTo(margin, y + 10);
      pen.lineTo(width - margin, y + 10);
      pen.stroke();
    }
    y += room;
  }
  return new Promise(done => canvas.toBlob(done, "image/png"));
}

// opens the new tab for the image where the frame of the page forbids downloads, as the hub's Welcome frame does.
// A click handler calls this before the image is drawn: Safari lets a page open a tab only while it handles the
// click, and drawing the image takes longer than that
function tab() {
  const rules = frameElement?.sandbox;            // the frame of a page of another host cannot be read
  return rules?.length && !rules.contains("allow-downloads") ? open("", "_blank") : null;
}

// gives the image to the reader: in the tab that tab() opened, or else as a download
function hand(image, name, place) {
  const address = URL.createObjectURL(image);
  if (place) return void place.location.replace(address);
  const link = document.createElement("a");
  link.href = address;
  link.download = name;
  link.click();
}

// the button on a reward: the reward sermon with its seal
const sealed = document.getElementById("reward");
sealed.querySelector(".keep").addEventListener("click", async event => {
  event.currentTarget.blur();                     // the next key press then leaves the reward
  const part = name => sealed.querySelector(name).textContent;
  const place = tab();
  hand(await keepsake(sealed.querySelector("img").src, part(".rank"), part("h2"), part(".for"), part(".lesson"),
                      [`Granted on ${now.getDate()} ${MONTHS[now.getMonth()]} ${year}`]), `reward-${sealed.dataset.number}.png`, place);
});

// the button below the cloth: the sermon of the day with its badge
if (patch) {
  const keep = sealed.querySelector(".keep").cloneNode(true);
  keep.addEventListener("click", async () => {
    const part = id => document.getElementById(id).textContent;
    const place = tab();
    hand(await keepsake(badge.src, `${date} ${MONTHS[month - 1]} ${year} · Day ${number}`, part("title"), part("invocation"),
                        part("sermon"), [part("blessing")]), `sermon-${today}.png`, place);
  });
  document.querySelector(".prayers").append(keep);
}
