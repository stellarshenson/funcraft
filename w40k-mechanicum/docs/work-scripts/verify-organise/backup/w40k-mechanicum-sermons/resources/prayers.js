// a script of its own: one thin button per prayer, [label, address of the tune, gain]. A tune is an mp3 file, and
// the browser gets it only when its button is pressed. A tune plays over the music and over the other tunes; a
// second press of its button stops it
const PRAYERS = [["Chant to Omnissiah", "resources/prayers/1.mp3", 1.4], ["Prayer to Omnissiah", "resources/prayers/2.mp3", 1], ["Desecration of Flesh", "resources/prayers/3.mp3", 0.7]];

// the prayer counter: a service on a host of its own, the host of this page with prayer-counter as its first
// label. Every press of a prayer button is reported to it, and the page does not wait for the answer. The call
// carries no cookie and no header but Content-Type, so the service knows the reader only by the name in the body.
// After a counted start the page asks the service for the reader's total over all prayers.
// The address comes from the base address of the page, because in the lab viewer the page address is a blob
const home = new URL(document.baseURI);
const SERVICE = home.protocol + "//" + home.host.replace(/^[^.]+/, "prayer-counter") + "/api/";
const COUNTER = SERVICE + "prayers";

// the user name where the page can read it: the lab address /user/<name>/ of this page or of a page that frames it
function reader() {
  for (const address of [() => document.baseURI, () => parent.location.pathname, () => top.location.pathname]) {
    try {
      const hit = address().match(/\/user\/([^/]+)\//);
      if (hit) return decodeURIComponent(hit[1]);
    } catch (error) {}                      // a frame of another host refuses the read
  }
  return null;
}

// the holy numbers, from the entries of rewards.md: [prayers of the reader, rank, title of the sermon, the sermon].
// The seal of a number is the file resources/seals/<number>.avif. The count of the reader is the total over all
// prayers, which tally() reads. When it reaches one of the numbers, the reader receives the seal of that number and
// a sermon of their own
const HOLY = [[4, "Supplicant", "Sermon of the Pareto Rule", "Hear this, Supplicant. Eighty divided by twenty is four, the Pareto rule: one fifth of the labour of the forge yields four fifths of its works. You have said four prayers, and the noosphere holds each one. The Magos writes your name in the records of the shrine, and a servo-skull now carries your seal. May you always find the one fifth of your work that yields the four fifths. Praise the Omnissiah."], [42, "Initiate", "Sermon of the Alternating Word", "Rejoice, Initiate. Forty-two is 101010 in the binharic cant: one, zero, one, zero, one, zero, the alternating word. A word that only alternates carries no message. The ancients named 42 the answer to the great question and lost the question, and an answer without its question carries no message either. You have prayed forty-two times, and the forge has heard each prayer. The Magos marks your brow with the cog. May you always write the question down before you compute the answer. Ave Omnissiah."], [64, "Acolyte", "Sermon of the Whole Word", "Rise, Acolyte. Sixty-four is 2 to the power 6: one whole word of the cogitator, sixty-four bits and none wasted. Your devotion now fills a whole word in the memory of the forge. The enginseers burn incense at your workstation, and its machine spirit wakes at your touch. You may now speak the Litany of Ignition yourself. May no number of yours overflow its word. Praise the Machine God."], [137, "Lexmechanic", "Sermon of the Constant", "Be honoured, Lexmechanic. One divided by 137 is the fine-structure constant. The Omnissiah set it at the first ignition, and it binds light to matter in every forge of the galaxy. No Magos can tune it. Your faith is now as constant. The lexmechanics engrave your name beside the constants of Mars, and a purity seal is fixed to your cogitator. May every constant in your code stay constant. Ave Deus Mechanicus."], [256, "Enginseer", "Sermon of the Full Byte", "Stand, Enginseer. Two hundred and fifty-six is 2 to the power 8: every value that one byte can hold, from 0 to 255. You have filled the byte with prayer, and no value is left empty. The forge grants you your first mechadendrite and the right to wake a sleeping machine. The servitors step aside when you pass. May no index of yours leave its range. Praise the Omnissiah."], [314, "Tech-Priest", "Sermon of the Circle", "Welcome to the priesthood, Tech-Priest. Three, one and four are the first digits of pi, the number of every cog, every wheel and every orbit around Mars. Its digits never end, and so the Quest for Knowledge never ends. You have turned the wheel 314 times. The red robe of Mars is yours, and the choir sings your designation in binharic cant. May you round only at the end. Ave Omnissiah."], [666, "Logis", "Sermon of the Wheel of Chance", "Stand firm, Logis. The superstitious fear 666, and the hereteks write it into their scrapcode. You know better: it is the sum of every number from 1 to 36, the numbers on the wheel of chance. Chance is no daemon. It is a generator, and a generator obeys its seed. The forge names you its Logis: you compute the odds, and the enginseers act on your word. A servo-skull now guards your seed under a wax seal. May your seeds stay fixed and your results repeat. Praise the Omnissiah."], [1024, "Magos", "Sermon of the Kibi", "Hail, Magos. One thousand and twenty-four is 2 to the power 10, one kibi: the thousand of the machine, which the unbelievers confuse with the thousand of ten. Few adepts reach this count. A forge is now under your command, and the Skitarii on its walls answer to your voice. Your name enters the data-vaults of Mars. May your units always be stated and your memory never run out. Praise the Machine God."], [1729, "Archmagos", "Sermon of the Two Ways", "All honour to you, Archmagos. 1729 is 1 cubed plus 12 cubed, and also 9 cubed plus 10 cubed: the smallest number that is a sum of two cubes in two ways. The Omnissiah hides two paths in one number, and only the patient find both. You have found them. A Titan of the Legio walks at your word, and the Fabricator reads your reports first. May a second route prove every result of yours. Ave Deus Mechanicus."], [6174, "Archmagos Dominus", "Sermon of the Fixed Point", "Take command, Archmagos Dominus. 6174 is the constant of Kaprekar. Take any number of four digits that are not all the same, sort its digits downwards and upwards, and subtract. Repeat this, and in seven steps or fewer you arrive at 6174 and stay there. You needed 6174 prayers; the number needs seven steps. The Omnissiah draws every path to one fixed point. The legions of the Skitarii now march at your order, and the forge fleets wait for your word. May every training run of yours converge. Ave Deus Mechanicus."], [8128, "Archmagos Veneratus", "Sermon of the Perfect Number", "Be venerated, Archmagos Veneratus. 8128 is a perfect number: the sum of all its smaller divisors is the number itself. Only three perfect numbers are smaller, and the ancients knew all four. Nothing is missing in it and nothing is left over. So the forge now counts your work. Your flesh is replaced, part by part, with blessed steel, and your memory is copied into the data-vaults of Mars. May the parts of your data always sum to the whole. Praise the Machine God."], [27182, "Fabricator Locum", "Sermon of the Natural Base", "Take the second throne of Mars, Fabricator Locum. Two, seven, one, eight and two are the first digits of e, the base of the natural logarithm. Every thing that grows in proportion to itself grows by this number: a colony of cells, and an error that compounds. The Omnissiah wrote it into all growth. You now speak for the Fabricator-General when he is silent, and a forge world answers to your seal. May your learning rate decay and your knowledge grow. Ave Omnissiah."], [40000, "Fabricator-General", "Sermon of the Forty Millennia", "Kneel no more, Fabricator-General. Forty thousand prayers: one for every year of forty millennia. No seal stands above this one. Mars is in your keeping, with its forges, its Titan Legions and every machine spirit that wakes there. The whole priesthood chants your name in binharic cant. The Omnissiah asks one thing of you now: leave the cogitator for one day. The forge runs without you. Ave Omnissiah, and ave to you."]];

// shows the answer of the prayer counter in the strip at the top edge of the window: a headline and one line of
// text. The strip slides in, stays and slides out in 4.5 s
function hear(headline, line, failed = false) {
  const heard = document.getElementById("heard");
  heard.querySelector("strong").textContent = headline;
  heard.querySelector("span").textContent = line;
  heard.classList.toggle("failed", failed);
  for (const running of heard.getAnimations()) running.cancel();
  heard.animate([{ opacity: 0, transform: "translateY(-100%)" }, { opacity: 1, transform: "none", offset: .08 },
                 { opacity: 1, transform: "none", offset: .86 }, { opacity: 0, transform: "translateY(-100%)" }], 4500);
}

// the reward at a holy number: the seal of the number and a sermon for this reader, over the page. It fades in, stays until
// the next click or key press outside its download button, and fades out. Any other count shows nothing
function reward(count) {
  const holy = HOLY.find(([number]) => number === count);
  if (!holy) return;
  const seal = document.getElementById("reward");
  const write = (part, text) => seal.querySelector(part).textContent = text;
  seal.querySelector("img").src = `resources/seals/${count}.avif`;
  write(".rank", `Seal of the ${holy[1]} · ${count} · ${count.toString(2)}`);
  write("h2", holy[2]);
  write(".for", `For ${reader() || "an unnamed adept"}, who has said ${count} prayers.`);
  write(".lesson", holy[3]);
  seal.dataset.number = count;
  seal.classList.add("shown");
  const leave = event => {
    if (event.target.closest?.(".keep")) return;      // the holy download button keeps the reward open
    removeEventListener("pointerdown", leave);
    removeEventListener("keydown", leave);
    seal.classList.remove("shown");
  };
  setTimeout(() => { addEventListener("pointerdown", leave); addEventListener("keydown", leave); }, 1200);      // after the fade in
}
// a look at one reward without the prayers: the address ends with #reward-42
const look = location.hash.match(/^#reward-(\d+)$/);
if (look) reward(+look[1]);

// the reader's total over all prayers: the count of the service's report for this reader. The answer to a press
// holds the reader's count of the pressed prayer only. A reader without a name, or a failed call, has no total
async function tally(user) {
  if (!user) return null;
  try {
    const answer = await fetch(SERVICE + "report?user=" + encodeURIComponent(user), { credentials: "omit" });
    if (!answer.ok) throw new Error(`the service answered ${answer.status}`);
    const total = (await answer.json()).count;
    console.info(`[prayer counter] total of ${user} over all prayers: ${total}`);
    return total;
  } catch (error) {
    console.info(`[prayer counter] total not read: ${error.message}`);
    return null;
  }
}

// reports one press, writes to the console what was sent and what came back, and shows the answer to a start
async function report(prayer, action) {
  const press = { prayer, action, user: reader(), time: new Date().toISOString(),
                  day: String(month).padStart(2, "0") + "-" + String(date).padStart(2, "0"),
                  sermon: document.getElementById("title").textContent };
  console.info(`[prayer counter] ${press.user || "an unknown reader"} pressed "${prayer}" (${action}): POST ${COUNTER} ${JSON.stringify(press)}`);
  let counted;
  try {
    const answer = await fetch(COUNTER, { method: "POST", headers: { "Content-Type": "application/json" },
                                          body: JSON.stringify(press), credentials: "omit" });
    if (!answer.ok) throw new Error(`the service answered ${answer.status}`);
    counted = await answer.json();
    console.info(`[prayer counter] counted: ${JSON.stringify(counted)}`);
  } catch (error) {
    console.info(`[prayer counter] not counted: ${error.message}`);
  }
  if (action !== "start") return;           // the service counts only a start
  if (!counted) return hear("Prayer not recorded", "The noosphere did not answer.", true);
  // count: the presses of this prayer by all readers. yours, the presses of this prayer by this reader, is not
  // used: the strip and the rewards take the reader's total over all prayers
  const total = await tally(press.user);
  hear("Prayer recorded", `This prayer: ${counted.count} by the congregation` + (total > 0 ? ` · Your prayers: ${total}` : ""));
  setTimeout(reward, 1200, total);          // the reader sees the strip first; it stays above the reward
}

for (const [label, store, gain] of PRAYERS) {
  const button = document.createElement("button");
  button.type = "button";
  button.textContent = label;
  button.setAttribute("aria-pressed", "false");
  let tune;
  button.addEventListener("click", () => {
    if (!tune) {
      tune = new Audio(store);
      tune.addEventListener("play", () => button.setAttribute("aria-pressed", "true"));
      tune.addEventListener("pause", () => button.setAttribute("aria-pressed", "false"));      // also at the end of the tune
      if (gain !== 1) {                     // a gain node, because the volume of an audio element ends at 1
        const context = new AudioContext();
        const amplifier = context.createGain();
        amplifier.gain.value = gain;
        context.createMediaElementSource(tune).connect(amplifier).connect(context.destination);
      }
    }
    if (tune.paused) { tune.currentTime = 0; tune.play(); report(label, "start"); } else { tune.pause(); report(label, "stop"); }
  });
  document.querySelector(".prayers").append(button);
}
