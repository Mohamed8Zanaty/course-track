// Background script: forwards playback to ct serve, queues it if the server is down

async function getQueue() {
  const data = await browser.storage.local.get("queue");
  return data.queue || [];
}

async function setQueue(queue) {
  await browser.storage.local.set({ queue });
}

async function sendToServer(event) {
  const res = await fetch("http://127.0.0.1:8765/api/playback", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(event),
  });
  const data = await res.json();
  console.log("[coursetrack] server:", data);
  return data;
}

async function flushQueue() {
  const queue = await getQueue();
  if (queue.length === 0) return;
  console.log(`[coursetrack] flushing ${queue.length} queued events`);
  const remaining = [];
  for (const event of queue) {
    try {
      await sendToServer(event);
    } catch (err) {
      // Server went down again, keep the rest for later
      remaining.push(event);
    }
  }
  await setQueue(remaining);
  console.log(`[coursetrack] queue after flush: ${remaining.length} left`);
}

browser.runtime.onMessage.addListener(async (msg) => {
  if (msg.type !== "playback") return;
  // First, try to send anything we queued earlier
  await flushQueue();
  try {
    await sendToServer(msg.event);
  } catch (err) {
    console.log("[coursetrack] server not reachable, queuing playback:", err.message);
    const queue = await getQueue();
    queue.push(msg.event);
    await setQueue(queue);
  }
});