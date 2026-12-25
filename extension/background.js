const runtime = globalThis.browser ?? globalThis.chrome;
const SERVER = "http://127.0.0.1:8765";

let pipeline = Promise.resolve();

async function getQueue() {
  const data = await runtime.storage.local.get("queue");
  return data.queue || [];
}

async function setQueue(queue) {
  await runtime.storage.local.set({ queue });
}

async function sendToServer(event) {
  const res = await fetch(`${SERVER}/api/playback`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(event),
  });

  if (!res.ok) {
    throw new Error(`HTTP ${res.status}`);
  }

  const data = await res.json();
  console.log("[coursetrack]", data);
  return data;
}

async function flushQueue() {
  const queue = await getQueue();

  while (queue.length) {
    try {
      await sendToServer(queue[0]);
      queue.shift();
      await setQueue(queue);
    } catch {
      break;
    }
  }
}

async function handlePlayback(event) {
  const queue = await getQueue();

  queue.push(event);
  await setQueue(queue);
  await flushQueue();
}

async function getStatus(msg) {
  const params = new URLSearchParams({
    video_id: msg.video_id,
  });

  if (msg.playlist_id) {
    params.set("playlist_id", msg.playlist_id);
  }

  try {
    const res = await fetch(
      `${SERVER}/api/status?${params}`
    );

    if (!res.ok) return null;

    return await res.json();
  } catch {
    return null;
  }
}

runtime.runtime.onMessage.addListener(
  (msg, sender, sendResponse) => {
    if (msg.type === "status") {
      getStatus(msg).then(sendResponse);
      return true;
    }

    if (msg.type === "playback") {
      pipeline = pipeline
        .catch(console.error)
        .then(() => handlePlayback(msg.event));

      pipeline.then(
        () => sendResponse({ ok: true }),
        () => sendResponse({ ok: false })
      );

      return true;
    }
  }
);
