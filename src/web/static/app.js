const recordButton = document.querySelector("#recordButton");
const logoutButton = document.querySelector("#logoutButton");
const accountInfo = document.querySelector("#accountInfo");
const statusText = document.querySelector("#status");
const latestTranscript = document.querySelector("#latestTranscript");
const chatForm = document.querySelector("#chatForm");
const chatInput = document.querySelector("#chatInput");
const chatLog = document.querySelector("#chatLog");
const formState = document.querySelector("#formState");
const pickupValue = document.querySelector("#pickupValue");
const destinationValue = document.querySelector("#destinationValue");
const vehicleValue = document.querySelector("#vehicleValue");
const confirmedValue = document.querySelector("#confirmedValue");
const bookingState = document.querySelector("#bookingState");

let mediaRecorder;
let recordedChunks = [];
let conversationContext;
let csrfToken = sessionStorage.getItem("vvr_csrf_token");
const sessionStorageKey = "vvr_active_conversation";
const currentSessionId = sessionStorage.getItem(sessionStorageKey) || crypto.randomUUID();
sessionStorage.setItem(sessionStorageKey, currentSessionId);

function setStatus(message) {
  statusText.textContent = message;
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
    throw new Error(data.detail || "Request thất bại.");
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

function renderTranscript(text) {
  latestTranscript.textContent = text || "Chưa có transcript.";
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
      "Chưa tạo booking. Booking chỉ được tạo sau khi người dùng xác nhận rõ ràng.";
    return;
  }

  bookingState.className = "booking-details";
  const bookingId = document.createElement("div");
  bookingId.className = "booking-id";
  bookingId.textContent = booking.booking_id;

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

function renderDebugState(context) {
  formState.textContent = JSON.stringify(
    {
      pickup: context?.slots?.pickup ?? null,
      destination: context?.slots?.destination ?? null,
      vehicle_type: context?.slots?.vehicle_type ?? null,
      confirmed: context?.confirmed ?? false,
      booking: context?.booking ?? null,
    },
    null,
    2,
  );
}

function renderContext(context) {
  renderTripState(context);
  renderBooking(context);
  renderDebugState(context);
}

function getSupportedAudioMimeType() {
  if (!window.MediaRecorder) {
    throw new Error("Trình duyệt chưa hỗ trợ MediaRecorder.");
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
  const audio = new Audio(audioUrl);
  await audio.play();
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

  const replayButton = document.createElement("button");
  replayButton.type = "button";
  replayButton.className = "replay-button";
  replayButton.textContent = "Nghe lại";
  replayButton.addEventListener("click", async () => {
    try {
      await playAudioUrl(audioUrl);
    } catch (error) {
      setStatus(`Không phát được audio TTS: ${error.message}`);
    }
  });
  messageElement.append(replayButton);

  playAudioUrl(audioUrl).catch(() => {
    setStatus("Trình duyệt đã chặn tự động phát audio. Bấm Nghe lại để nghe câu trả lời.");
  });
}

async function startRecording() {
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
  recordButton.textContent = "Dừng ghi âm";
  recordButton.classList.add("recording");
  setStatus("Đang ghi âm...");
}

async function stopRecording() {
  mediaRecorder.stop();
  recordButton.disabled = true;
  recordButton.classList.remove("recording");
  recordButton.textContent = "Đang xử lý...";
  setStatus("Đang chuyển giọng nói thành văn bản và gửi vào chatbot...");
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
      session_id: currentSessionId,
      audio_base64: audioBase64,
      mime_type: audioMimeType,
      language: "vi",
    });
    const speechText = result.speech_text;
    const conversationReply = result.conversation_reply;
    if (speechText.text) {
      renderTranscript(speechText.text);
      appendChatMessage("user", speechText.text);
      conversationContext = conversationReply.context;
      appendConversationReply(conversationReply);
      renderContext(conversationContext);

      const provider = speechText.provider ? ` bằng ${speechText.provider}` : "";
      const latency = speechText.latency_ms != null ? ` trong ${speechText.latency_ms}ms` : "";
      setStatus(`Đã tạo transcript${provider}${latency} và gửi vào chatbot.`);
    } else {
      setStatus("Không nhận được transcript từ backend.");
    }
  } catch (error) {
    setStatus(error.message);
  } finally {
    recordButton.disabled = false;
    recordButton.classList.remove("recording");
    recordButton.textContent = "Bắt đầu ghi âm";
    mediaRecorder = undefined;
  }
}

function appendChatMessage(role, text) {
  const message = document.createElement("div");
  message.className = `chat-message ${role}`;

  const label = document.createElement("span");
  label.className = "chat-label";
  label.textContent = role === "user" ? "Bạn" : "Bot";

  const content = document.createElement("p");
  content.textContent = text;

  message.append(label, content);
  chatLog.append(message);
  chatLog.scrollTop = chatLog.scrollHeight;
  return message;
}

function appendConversationReply(reply) {
  const messageElement = appendChatMessage("assistant", reply.assistant_message);
  attachReplayButton(messageElement, reply);
  if (reply.audio_key) {
    appendChatMessage("assistant", `Audio thu sẵn: ${reply.audio_key}`);
  }
}

async function sendChatMessage(message) {
  appendChatMessage("user", message);
  const result = await postJson("/conversation/chat", {
    session_id: currentSessionId,
    message,
  });

  conversationContext = result.context;
  appendConversationReply(result);
  renderContext(conversationContext);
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
  }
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
  } catch (error) {
    appendChatMessage("assistant", error.message);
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
    sessionStorage.removeItem(sessionStorageKey);
    window.location.href = "/";
  }
});

renderTranscript("");
renderContext(null);
ensureUserSession();
