// PulseWise: Future You sliders + Health Buddy chat (Risk Check page).

// Django puts the user's data into the page as JSON (json_script). We read it here,
// because a .js file can't use Django's {{ }} tags.
const pageData = JSON.parse(document.getElementById("page-data").textContent);
const inputs = pageData.inputs;
const todayRisk = pageData.risk_percent;

// Django's security token, read from the "csrftoken" cookie.
function getCookie(name) {
  const match = document.cookie.match("(^|;)\\s*" + name + "=([^;]+)");
  return match ? decodeURIComponent(match[2]) : "";
}
const csrfToken = getCookie("csrftoken");

// Fill the risk bars: each bar has its % in a data-width="..." attribute.
document.querySelectorAll("[data-width]").forEach(bar => {
  bar.style.width = bar.dataset.width + "%";
});

let timer = null;

function ageText(age) {
  return age === null ? "65+" : age;
}

async function updateFuture() {
  const body = {
    age: inputs.age,
    gender: inputs.gender,
    height_cm: inputs.height_cm,
    weight_kg: Number(document.getElementById("weight").value),
    smoke: document.getElementById("smoke").checked ? 1 : 0,
    alco: document.getElementById("alco").checked ? 1 : 0,
    active: document.getElementById("active").checked ? 1 : 0,
  };

  const msg = document.getElementById("future-msg");
  let r;
  try {
    const response = await fetch("/api/predict/", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken },
      body: JSON.stringify(body),
    });
    r = await response.json();
    if (!response.ok) throw new Error("bad response");
  } catch (e) {
    msg.textContent = "Could not update right now. Please try again.";
    msg.className = "msg bad";
    return;
  }

  document.getElementById("future-risk").textContent = r.risk_percent + "%";
  document.getElementById("future-age").textContent = ageText(r.body_age);

  const bar = document.getElementById("future-bar");
  bar.style.width = r.risk_percent + "%";
  bar.className = r.high_risk ? "red" : "green";

  const diff = Math.round((todayRisk - r.risk_percent) * 10) / 10;
  if (diff > 0) {
    msg.textContent = "These changes could lower your risk by " + diff + "%";
    msg.className = "msg good";
  } else if (diff < 0) {
    msg.textContent = "These changes could raise your risk by " + (-diff) + "%";
    msg.className = "msg bad";
  } else {
    msg.textContent = "No change in your risk.";
    msg.className = "msg";
  }

  document.getElementById("future-reasons").innerHTML = r.reasons.map(x =>
    '<li class="' + (x.increases ? "up" : "down") + '">' + x.name +
    (x.increases ? " increases" : " lowers") + " your risk</li>"
  ).join("");
}

// Don't let the slider go below a healthy BMI of 18.5.
const heightM = inputs.height_cm / 100;
const weightSlider = document.getElementById("weight");
weightSlider.min = Math.min(Math.ceil(18.5 * heightM * heightM), Math.floor(inputs.weight_kg));

function scheduleUpdate() {
  const w = weightSlider.value;
  document.getElementById("weight-val").textContent = w;
  document.getElementById("bmi-val").textContent = (w / (heightM * heightM)).toFixed(1);
  clearTimeout(timer);
  timer = setTimeout(updateFuture, 300);
}

weightSlider.addEventListener("input", scheduleUpdate);
["active", "smoke", "alco"].forEach(id =>
  document.getElementById(id).addEventListener("change", scheduleUpdate)
);

// ---------- Health Buddy chat ----------
// The chat is saved in the database on the server, so we only send the new message
// and the id of this risk check. The server already knows the earlier messages.
const checkId = pageData.check_id;
const chatBox = document.getElementById("chat-box");
const chatInput = document.getElementById("chat-input");
const chatSend = document.getElementById("chat-send");

function addBubble(text, who) {
  const div = document.createElement("div");
  div.className = "bubble " + who;
  div.textContent = text;
  chatBox.appendChild(div);
  chatBox.scrollTop = chatBox.scrollHeight;
  return div;
}

document.getElementById("chat-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = chatInput.value.trim();
  if (!message) return;

  addBubble(message, "user");
  chatInput.value = "";
  chatSend.disabled = true;
  const thinking = addBubble("Thinking...", "bot");

  try {
    const response = await fetch("/api/chat/", {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-CSRFToken": csrfToken },
      body: JSON.stringify({ message: message, check_id: checkId }),
    });
    const r = await response.json();
    thinking.textContent = r.reply || r.error || "Something went wrong.";
  } catch (e) {
    thinking.textContent = "Could not reach the server. Please try again.";
  }
  chatSend.disabled = false;
  chatInput.focus();
});
