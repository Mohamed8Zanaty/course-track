const runtime = globalThis.browser ?? globalThis.chrome;

let sessionId = crypto.randomUUID();
let currentVideoId = null;
let currentPlaylistId = null;
let watchedSeconds = 0;
let lastTime = 0;
let lastSample = performance.now();
let lastEvent = null;
let savedResume = null;
let resumeUnlocked = false;
let hasPlayed = false;

function getVideoId() {
  return new URLSearchParams(location.search).get("v");
}

function getPlaylistId() {
  return new URLSearchParams(location.search).get("list");
}

function isAdPlaying() {
  return document.querySelector(".ad-showing") !== null;
}

function emit(event) {
  runtime.runtime.sendMessage({
    type: "playback",
    event,
  }).catch(console.error);
}

function finishSession() {
  if (lastEvent) {
    emit({ ...lastEvent, is_playing: false });
  }
  lastEvent = null;
}

function syncSession(video) {
  const videoId = getVideoId();
  const playlistId = getPlaylistId();

  if (
    videoId === currentVideoId &&
    playlistId === currentPlaylistId
  ) return;

  finishSession();

  sessionId = crypto.randomUUID();
  currentVideoId = videoId;
  currentPlaylistId = playlistId;
  watchedSeconds = 0;
  lastTime = video.currentTime;
  lastSample = performance.now();
  savedResume = null;
  resumeUnlocked = false;
  hasPlayed = false;

  const requestedSession = sessionId;

  runtime.runtime.sendMessage({
    type: "status",
    video_id: videoId,
    playlist_id: playlistId,
  }).then(status => {
    if (requestedSession !== sessionId) return;
    if (!status?.tracked) return;

    savedResume = status.resume_seconds || 0;
    resumeUnlocked =
      savedResume === 0 ||
      video.currentTime >= savedResume;
  }).catch(console.error);
}

function sendPlayback(forceFinished = false) {
  const video = document.querySelector("video");

  if (!video || isAdPlaying()) return;

  syncSession(video);

  if (!currentVideoId) return;

  const duration = video.duration;

  if (!Number.isFinite(duration) || duration <= 0) return;

  lastEvent = {
    session_id: sessionId,
    source: "browser",
    is_playing: !video.paused && !video.ended,
    video_id: currentVideoId,
    playlist_id: currentPlaylistId,
    title: document.title.replace(" - YouTube", ""),
    current_time: Math.round(video.currentTime),
    duration: Math.round(duration),
    watched_seconds: Math.round(watchedSeconds),
    preserve_resume: !resumeUnlocked,
    is_finished: forceFinished ||
      video.currentTime / duration >= 0.9 ||
      watchedSeconds / duration >= 0.9,
  };

  emit(lastEvent);
}

function watchVideoElement() {
  const video = document.querySelector("video");

  if (!video || video.dataset.ctWatched) return;

  video.dataset.ctWatched = "1";

  syncSession(video);

  video.addEventListener("timeupdate", () => {
    if (video !== document.querySelector("video")) return;

    syncSession(video);

    const now = performance.now();
    const elapsed = (now - lastSample) / 1000;
    const delta = video.currentTime - lastTime;
    const limit = elapsed * 2.1 + 0.5;

    if (!video.paused && !video.seeking && !isAdPlaying()) {
      if (delta > 0 && delta <= limit) {
        watchedSeconds += delta;
        hasPlayed = true;
      }

      if (
        savedResume !== null &&
        hasPlayed &&
        video.currentTime >= savedResume
      ) {
        resumeUnlocked = true;
      }
    }

    lastTime = video.currentTime;
    lastSample = now;
  });

  video.addEventListener("seeking", () => {
    if (hasPlayed && !isAdPlaying()) {
      resumeUnlocked = true;
    }

    lastTime = video.currentTime;
    lastSample = performance.now();
  });

  video.addEventListener("seeked", () => {
    lastTime = video.currentTime;
    lastSample = performance.now();
    sendPlayback();
  });

  video.addEventListener("playing", () => {
    lastTime = video.currentTime;
    lastSample = performance.now();
    sendPlayback();
  });

  video.addEventListener("pause", () => sendPlayback());
  video.addEventListener("ended", () => sendPlayback(true));
}

setInterval(watchVideoElement, 2000);
setInterval(sendPlayback, 10000);

window.addEventListener("yt-navigate-finish", () => {
  watchVideoElement();
  sendPlayback();
});

window.addEventListener("pagehide", finishSession);

watchVideoElement();
sendPlayback();
