const API_URL = "http://127.0.0.1:8000";

const chat = document.getElementById("chat");
const input = document.getElementById("question");
const send = document.getElementById("send");
let tabId, videoId, history = [];

function clock(s) {
  const pad = (n) => String(n).padStart(2, "0");
  return `${Math.floor(s / 3600)}:${pad(Math.floor(s / 60) % 60)}:${pad(s % 60)}`;
}

function seek(seconds) {
  chrome.scripting.executeScript({
    target: { tabId },
    func: (t) => { const v = document.querySelector("video"); if (v) v.currentTime = t; },
    args: [seconds],
  });
}

function show({ who, text, sources = [] }) {
  const box = document.createElement("div");
  box.className = `msg ${who}`;
  box.textContent = text;
  if (sources.length) box.append(document.createElement("br"));
  for (const s of sources) {
    const button = document.createElement("button");
    button.className = "time";
    button.textContent = clock(s);
    button.onclick = () => seek(s);
    box.append(button);
  }
  chat.append(box);
  chat.scrollTop = chat.scrollHeight;
  return box;
}

function add(message) {
  history.push(message);
  chrome.storage.session.set({ [videoId]: history });
  return show(message);
}

async function ask() {
  const question = input.value.trim();
  if (!question || send.disabled) return;
  input.value = "";
  send.disabled = true;
  add({ who: "you", text: question });
  const waiting = show({ who: "bot", text: "Thinking... (first question on a video takes longer)" });

  try {
    const response = await fetch(`${API_URL}/ask`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ video_id: videoId, question }),
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(data.detail || `Server error ${response.status}`);
    add({ who: "bot", text: data.answer, sources: data.sources });
  } catch (error) {
    const offline = error instanceof TypeError;
    show({ who: "bot", text: offline ? "Cannot reach the server. Is it running?" : error.message });
  } finally {
    waiting.remove();
    send.disabled = false;
  }
}

async function start() {
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  const url = new URL(tab.url || "about:blank");
  if (url.hostname === "www.youtube.com" && url.pathname === "/watch") {
    videoId = url.searchParams.get("v");
  }
  if (!videoId) {
    send.disabled = input.disabled = true;
    show({ who: "bot", text: "Open a YouTube video, then click the extension again." });
    return;
  }
  tabId = tab.id;
  history = (await chrome.storage.session.get(videoId))[videoId] || [];
  history.forEach(show);
  input.focus();
}

send.onclick = ask;
input.onkeydown = (e) => { if (e.key === "Enter") ask(); };
send.disabled = true;
start().then(() => { if (videoId) send.disabled = false; });
