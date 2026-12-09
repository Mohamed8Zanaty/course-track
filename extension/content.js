let watchedSeconds = 0;
let lastTime = 0;
let currentVideoId = null;

function getVideoId() {
  const params = new URLSearchParams(location.search);
  return params.get("v");
}

function isAdPlaying() {
  return document.querySelector(".ad-showing") !== null;
}

function logCurrentVideo() {
  const videoId = getVideoId();
  // New video? Reset the counter right away, don't wait for timeupdate
  if (videoId !== currentVideoId) {
    currentVideoId = videoId;
    watchedSeconds = 0;
    const v = document.querySelector("video");
    lastTime = v ? v.currentTime : 0;
  }
  const video = document.querySelector("video");
  console.log("[coursetrack] video:", videoId,
    "| ad:", isAdPlaying(),
    "| duration:", video ? video.duration : "no video yet",
    "| currentTime:", video ? video.currentTime : "-",
    "| watched:", Math.round(watchedSeconds), "s");
}

function sendPlayback(forceFinished = false) {
  const video = document.querySelector("video");
  if (!video || isAdPlaying()) return;
  const videoId = getVideoId();
  const duration = video.duration || 0;
  const isFinished = forceFinished || (duration > 0 &&
    (video.currentTime / duration >= 0.9 || watchedSeconds / duration >= 0.9));

  browser.runtime.sendMessage({
    type: "playback",
    event: {
      video_id: videoId,
      playlist_id: new URLSearchParams(location.search).get("list") || null,
      title: document.title.replace(" - YouTube", ""),
      current_time: Math.round(video.currentTime),
      duration: Math.round(duration),
      watched_seconds: Math.round(watchedSeconds),
      is_finished: isFinished,
    },
  });
}

function watchVideoElement() {
  const video = document.querySelector("video");
  if (!video) return;
  if (video.dataset.ctWatched) return;
  video.dataset.ctWatched = "1";

  video.addEventListener("loadedmetadata", logCurrentVideo);
  video.addEventListener("durationchange", logCurrentVideo);

  video.addEventListener("timeupdate", () => {
    // Read the current element fresh, not the one from when we attached
    const v = document.querySelector("video");
    if (!v) return;
    const videoId = getVideoId();
    if (videoId !== currentVideoId) {
      currentVideoId = videoId;
      watchedSeconds = 0;
      lastTime = v.currentTime;
      return;
    }
    if (!v.paused && !isAdPlaying()) {
      const delta = v.currentTime - lastTime;
      if (delta > 0 && delta < 2) {
        watchedSeconds += delta;
      }
    }
    lastTime = v.currentTime;
  });

  video.addEventListener("ended", () => {
    console.log("[coursetrack] video ended, sending final playback");
    sendPlayback(true);
  });

  video.addEventListener("pause", () => {
    console.log("[coursetrack] paused, sending playback");
    sendPlayback();
  });
}

// Re-attach every 2 seconds, in case YouTube swapped the <video> element
setInterval(watchVideoElement, 2000);

// Send progress every 10 seconds
setInterval(() => {
  const video = document.querySelector("video");
  if (!video) return;
  console.log("[coursetrack] progress:",
    "video:", getVideoId(),
    "| watched:", Math.round(watchedSeconds), "s",
    "| currentTime:", Math.round(video.currentTime),
    "| duration:", Math.round(video.duration),
    "| paused:", video.paused,
    "| ad:", isAdPlaying());
  sendPlayback();
}, 10000);

logCurrentVideo();
watchVideoElement();

window.addEventListener("yt-navigate-finish", () => {
  console.log("[coursetrack] yt-navigate-finish, new URL:", location.href);
  setTimeout(() => {
    logCurrentVideo();
    watchVideoElement();
  }, 1000);
});