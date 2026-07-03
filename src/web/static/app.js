const recordButton = document.querySelector("#recordButton");
const textModeButton = document.querySelector("#textModeButton");
const replayLastButton = document.querySelector("#replayLastButton");
const logoutButton = document.querySelector("#logoutButton");
const accountInfo = document.querySelector("#accountInfo");
const statusText = document.querySelector("#status");
const chatForm = document.querySelector("#chatForm");
const chatInput = document.querySelector("#chatInput");
const chatLog = document.querySelector("#chatLog");
const newChatButton = document.querySelector("#newChatButton");
const conversationSelect = document.querySelector("#conversationSelect");
const pickupValue = document.querySelector("#pickupValue");
const destinationValue = document.querySelector("#destinationValue");
const vehicleValue = document.querySelector("#vehicleValue");
const confirmedValue = document.querySelector("#confirmedValue");
const bookingState = document.querySelector("#bookingState");

let mediaRecorder;
let recordedChunks = [];
let conversationContext;
let activeAudio;
let latestAudioUrl;
let csrfToken = sessionStorage.getItem("vvr_csrf_token");
let activeSessionId = crypto.randomUUID();
let conversationSessions = [];

function setStatus(message) {
  statusText.textContent = message;
}

function setRecordButtonState({ recording = false, disabled = false, label = "Ghi âm" }) {
  recordButton.disabled = disabled;
  recordButton.classList.toggle("recording", recording);
  recordButton.setAttribute("aria-pressed", String(recording));
  recordButton.querySelector(".mic-text").textContent = label;
}

function setTextMode(open) {
  chatForm.hidden = !open;
  textModeButton.classList.toggle("active", open);
  textModeButton.setAttribute("aria-expanded", String(open));
  if (open) {
    chatInput.focus();
  }
}

async function ensureUserSession() {
  const response = await fetch("/auth/me");
  if (response.status === 401 || response.status === 403) {
    window.location.href = "/";
    return;
  }

  const user = await response.json();
  if (user.role !== "user") {
    window.location.href = "/admin";
    return;
  }

  accountInfo.textContent = `${user.display_name} · ${user.email}`;
  await ensureCsrfToken();
  await loadConversationSessions();
}

async function ensureCsrfToken() {
  if (csrfToken) {
    return csrfToken;
  }

  const response = await fetch("/auth/csrf");
  if (!response.ok) {
    window.location.href = "/";
    return "";
  }

  const data = await response.json();
  csrfToken = data.csrf_token;
  sessionStorage.setItem("vvr_csrf_token", csrfToken);
  return csrfToken;
}

async function postJson(url, body) {
  const token = await ensureCsrfToken();
  const response = await fetch(url, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      "X-CSRF-Token": token,
    },
    body: JSON.stringify(body),
  });
  const data = await response.json().catch(() => ({}));

  if (response.status === 401 || response.status === 403) {
    window.location.href = "/";
    return data;
  }
  if (!response.ok) {
    throw new Error(data.detail || "Yêu cầu thất bại.");
  }
  return data;
}

async function getJson(url) {
  const response = await fetch(url);
  const data = await response.json().catch(() => ({}));

  if (response.status === 401 || response.status === 403) {
    window.location.href = "/";
    return data;
  }
  if (!response.ok) {
    throw new Error(data.detail || "Yêu cầu thất bại.");
  }
  return data;
}

function slotDisplay(value) {
  if (!value) {
    return "Chưa có";
  }
  if (typeof value === "string") {
    return value;
  }
  return value.display || value.name || "Chưa có";
}

function renderTripState(context) {
  const slots = context?.slots || {};
  pickupValue.textContent = slotDisplay(slots.pickup);
  destinationValue.textContent = slotDisplay(slots.destination);
  vehicleValue.textContent = slotDisplay(slots.vehicle_type);
  confirmedValue.textContent = context?.confirmed ? "Đã xác nhận" : "Chưa xác nhận";
  confirmedValue.className = context?.confirmed ? "state-confirmed" : "";
}

function renderBooking(context) {
  const booking = context?.booking;
  if (!booking) {
    bookingState.className = "empty-state";
    bookingState.replaceChildren();
    bookingState.textContent =
      "Chưa tạo booking. Booking chỉ được tạo sau khi bạn xác nhận rõ ràng.";
    return;
  }

  bookingState.className = "booking-details";
  const bookingId = document.createElement("div");
  bookingId.className = "booking-id";
  bookingId.textContent = `Mã booking: ${booking.booking_id}`;

  const details = document.createElement("dl");
  [
    ["Điểm đón", slotDisplay(booking.pickup)],
    ["Điểm đến", slotDisplay(booking.destination)],
    ["Loại xe", booking.vehicle_type || "Chưa có"],
    ["Trạng thái", booking.status || "confirmed"],
  ].forEach(([label, value]) => {
    const row = document.createElement("div");
    const term = document.createElement("dt");
    const description = document.createElement("dd");
    term.textContent = label;
    description.textContent = value;
    row.append(term, description);
    details.append(row);
  });

  bookingState.replaceChildren(bookingId, details);
}

function renderContext(context) {
  renderTripState(context);
  renderBooking(context);
}

function resetActiveConversation() {
  activeSessionId = crypto.randomUUID();
  conversationContext = undefined;
  latestAudioUrl = undefined;
  replayLastButton.disabled = true;
  stopActiveAudio();
  chatLog.replaceChildren();
  renderContext(null);
  conversationSelect.value = "";
  setStatus("Đang ở đoạn chat mới. Bạn có thể ghi âm hoặc nhập tin nhắn.");
}

function renderConversationOptions() {
  conversationSelect.replaceChildren();

  const newOption = document.createElement("option");
  newOption.value = "";
  newOption.textContent = "Chat mới";
  conversationSelect.append(newOption);

  if (conversationSessions.length === 0) {
    const emptyOption = document.createElement("option");
    emptyOption.disabled = true;
    emptyOption.textContent = "Chưa có đoạn chat cũ";
    conversationSelect.append(emptyOption);
    return;
  }

  conversationSessions.forEach((session) => {
    const option = document.createElement("option");
    option.value = session.session_id;
    option.textContent = `${session.title} · ${formatConversationTime(session.updated_at)}`;
    conversationSelect.append(option);
  });
}

function formatConversationTime(value) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) {
    return "không rõ thời gian";
  }
  return new Intl.DateTimeFormat("vi-VN", {
    day: "2-digit",
    month: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  }).format(date);
}

async function loadConversationSessions() {
  try {
    const data = await getJson("/conversation/sessions");
    conversationSessions = data.sessions || [];
    renderConversationOptions();
  } catch (error) {
    setStatus(error.message);
  }
}

function selectConversation(sessionId) {
  if (!sessionId) {
    resetActiveConversation();
    return;
  }

  const session = conversationSessions.find((item) => item.session_id === sessionId);
  if (!session) {
    resetActiveConversation();
    return;
  }

  activeSessionId = session.session_id;
  conversationContext = session.context;
  latestAudioUrl = undefined;
  replayLastButton.disabled = true;
  stopActiveAudio();
  chatLog.replaceChildren();
  session.messages.forEach((message) => {
    appendChatMessage(message.role, message.text);
  });
  renderContext(conversationContext);
  conversationSelect.value = session.session_id;
  setStatus("Đã mở đoạn chat cũ. Tin nhắn tiếp theo sẽ tiếp tục đoạn chat này.");
}

function getSupportedAudioMimeType() {
  if (!window.MediaRecorder) {
    throw new Error("Trình duyệt chưa hỗ trợ ghi âm.");
  }
  if (MediaRecorder.isTypeSupported("audio/webm")) {
    return "audio/webm";
  }
  if (MediaRecorder.isTypeSupported("audio/mp4")) {
    return "audio/mp4";
  }
  return "";
}

function blobToBase64(blob) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onloadend = () => resolve(reader.result.split(",")[1]);
    reader.onerror = reject;
    reader.readAsDataURL(blob);
  });
}

function audioUrlFromBase64(audioBase64, mimeType) {
  const binary = atob(audioBase64);
  const bytes = new Uint8Array(binary.length);
  for (let index = 0; index < binary.length; index += 1) {
    bytes[index] = binary.charCodeAt(index);
  }
  return URL.createObjectURL(new Blob([bytes], { type: mimeType || "audio/mpeg" }));
}

async function playAudioUrl(audioUrl) {
  stopActiveAudio();
  const audio = new Audio(audioUrl);
  activeAudio = audio;
  audio.addEventListener("ended", () => {
    if (activeAudio === audio) {
      activeAudio = undefined;
    }
  });
  await audio.play();
}

function stopActiveAudio() {
  if (!activeAudio) {
    return;
  }
  activeAudio.pause();
  activeAudio.currentTime = 0;
  activeAudio = undefined;
}

function setLatestAudioUrl(audioUrl) {
  latestAudioUrl = audioUrl;
  replayLastButton.disabled = false;
}

function attachReplayButton(messageElement, reply) {
  const ttsAudio = reply.tts_audio;
  if (!ttsAudio?.audio_base64) {
    return;
  }

  let audioUrl;
  try {
    audioUrl = audioUrlFromBase64(ttsAudio.audio_base64, ttsAudio.mime_type);
  } catch (error) {
    setStatus(`Không đọc được audio TTS: ${error.message}`);
    return;
  }

  setLatestAudioUrl(audioUrl);

  playAudioUrl(audioUrl).catch(() => {
    setStatus("Trình duyệt đã chặn tự động phát audio. Bấm Nghe lại để nghe câu trả lời.");
  });
}

async function startRecording() {
  stopActiveAudio();
  const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
  const mimeType = getSupportedAudioMimeType();
  recordedChunks = [];
  mediaRecorder = mimeType ? new MediaRecorder(stream, { mimeType }) : new MediaRecorder(stream);

  mediaRecorder.addEventListener("dataavailable", (event) => {
    if (event.data.size > 0) {
      recordedChunks.push(event.data);
    }
  });

  mediaRecorder.addEventListener("stop", async () => {
    stream.getTracks().forEach((track) => track.stop());
    await transcribeRecording();
  });

  mediaRecorder.start();
  setRecordButtonState({ recording: true, label: "Dừng" });
  setStatus("Đang nghe. Hãy nói chậm và rõ.");
}

async function stopRecording() {
  mediaRecorder.stop();
  setRecordButtonState({ disabled: true, label: "Đang xử lý..." });
  setStatus("Đang chuyển giọng nói thành văn bản và gửi vào chatbot.");
}

async function transcribeRecording() {
  try {
    if (recordedChunks.length === 0) {
      throw new Error("Chưa thu được audio. Hãy thử ghi âm lâu hơn một chút.");
    }

    const audioMimeType = mediaRecorder.mimeType || "audio/webm";
    const audioBlob = new Blob(recordedChunks, { type: audioMimeType });
    const audioBase64 = await blobToBase64(audioBlob);
    const result = await postJson("/conversation/voice", {
      session_id: activeSessionId,
      audio_base64: audioBase64,
      mime_type: audioMimeType,
      language: "vi",
    });
    const speechText = result.speech_text;
    const conversationReply = result.conversation_reply;
    if (speechText.text) {
      appendChatMessage("user", speechText.text);
      conversationContext = conversationReply.context;
      appendConversationReply(conversationReply);
      renderContext(conversationContext);
      await loadConversationSessions();
      conversationSelect.value = activeSessionId;

      const provider = speechText.provider ? ` bằng ${speechText.provider}` : "";
      const latency = speechText.latency_ms != null ? ` trong ${speechText.latency_ms}ms` : "";
      setStatus(`Đã tạo transcript${provider}${latency}. Hãy kiểm tra tóm tắt chuyến đi.`);
    } else {
      setStatus("Không nhận được transcript từ backend.");
    }
  } catch (error) {
    setStatus(error.message);
  } finally {
    setRecordButtonState({ label: "Ghi âm" });
    mediaRecorder = undefined;
  }
}

function appendChatMessage(role, text) {
  const message = document.createElement("div");
  message.className = `chat-message ${role}`;

  const label = document.createElement("span");
  label.className = "chat-label";
  label.textContent = role === "user" ? "Bạn" : "Trợ lý";

  const content = document.createElement("p");
  content.textContent = text;

  message.append(label, content);
  chatLog.append(message);
  scrollChatToLatest();
  return message;
}

function scrollChatToLatest() {
  requestAnimationFrame(() => {
    chatLog.scrollTo({
      top: chatLog.scrollHeight,
      behavior: "smooth",
    });
  });
}

function appendConversationReply(reply) {
  const messageElement = appendChatMessage("assistant", reply.assistant_message);
  attachReplayButton(messageElement, reply);
  scrollChatToLatest();
  if (reply.audio_key) {
    appendChatMessage("assistant", `Audio thu sẵn: ${reply.audio_key}`);
  }
}

async function sendChatMessage(message) {
  appendChatMessage("user", message);
  const result = await postJson("/conversation/chat", {
    session_id: activeSessionId,
    message,
  });

  conversationContext = result.context;
  appendConversationReply(result);
  renderContext(conversationContext);
  setStatus("Đã cập nhật thông tin chuyến đi. Hãy kiểm tra tóm tắt bên dưới.");
  await loadConversationSessions();
  conversationSelect.value = activeSessionId;
}

recordButton.addEventListener("click", async () => {
  if (mediaRecorder && mediaRecorder.state === "recording") {
    await stopRecording();
    return;
  }

  try {
    await startRecording();
  } catch (error) {
    setStatus(error.message);
    setRecordButtonState({ label: "Ghi âm" });
  }
});

textModeButton.addEventListener("click", () => {
  setTextMode(chatForm.hidden);
});

replayLastButton.addEventListener("click", async () => {
  if (!latestAudioUrl) {
    setStatus("Chưa có câu trả lời audio để nghe lại.");
    return;
  }

  try {
    await playAudioUrl(latestAudioUrl);
  } catch (error) {
    setStatus(`Không phát được audio TTS: ${error.message}`);
  }
});

newChatButton.addEventListener("click", () => {
  resetActiveConversation();
});

conversationSelect.addEventListener("change", () => {
  selectConversation(conversationSelect.value);
});

chatForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const message = chatInput.value.trim();
  if (!message) {
    return;
  }

  chatInput.value = "";
  chatInput.disabled = true;
  try {
    await sendChatMessage(message);
    setTextMode(false);
  } catch (error) {
    appendChatMessage("assistant", error.message);
    setStatus(error.message);
  } finally {
    chatInput.disabled = false;
    chatInput.focus();
  }
});

logoutButton.addEventListener("click", async () => {
  try {
    await postJson("/auth/logout", {});
  } finally {
    sessionStorage.removeItem("vvr_csrf_token");
    window.location.href = "/";
  }
});

renderContext(null);
ensureUserSession();
