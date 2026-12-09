async function getCurrentTabUrl() {
  const [tab] = await browser.tabs.query({ active: true, currentWindow: true });
  return tab.url;
}

function showMessage(text) {
  document.getElementById("message").textContent = text;
}

async function loadStatus() {
  const statusEl = document.getElementById("status");
  try {
    const url = new URL(await getCurrentTabUrl());
    const videoId = url.searchParams.get("v");

    if (!videoId) {
      statusEl.textContent = "Open a YouTube video to see its status.";
      return;
    }

    const res = await fetch(`http://127.0.0.1:8765/api/status?video_id=${videoId}`);
    const data = await res.json();

    if (!data.tracked) {
      statusEl.textContent = "This video is not tracked yet.";
      return;
    }

    statusEl.innerHTML =
      `<strong>${data.video_title}</strong><br>` +
      `Playlist: ${data.playlist_title}<br>` +
      `Watched: ${data.watched_seconds}s / ${data.duration_seconds}s<br>` +
      `Progress: ${data.watched_count}/${data.total_count} videos (${data.count_percent}%)<br>` +
      `Status: <span class="${data.is_watched ? "done" : "not-done"}">${data.is_watched ? "✓ Done" : "Not done yet"}</span>`;
  } catch (err) {
    statusEl.textContent = "Could not reach ct serve. Is it running? (ct serve)";
  }
}

document.getElementById("add-playlist").addEventListener("click", async () => {
  try {
    const url = await getCurrentTabUrl();
    const res = await fetch("http://127.0.0.1:8765/api/playlists", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url }),
    });
    const data = await res.json();
    showMessage(data.status === "added" ? `Added playlist: ${data.title}` : `Could not add: ${JSON.stringify(data)}`);
    loadStatus();
  } catch (err) {
    showMessage("Could not reach ct serve. Is it running? (ct serve)");
  }
});

document.getElementById("add-video").addEventListener("click", async () => {
  try {
    const url = await getCurrentTabUrl();
    const res = await fetch("http://127.0.0.1:8765/api/videos", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url }),
    });
    const data = await res.json();
    showMessage(data.status === "added" ? `Added video: ${data.title}` : `Could not add: ${JSON.stringify(data)}`);
    loadStatus();
  } catch (err) {
    showMessage("Could not reach ct serve. Is it running? (ct serve)");
  }
});

loadStatus();