const recordButton = document.querySelector("#recordButton");
const statusText = document.querySelector("#status");
const chatForm = document.querySelector("#chatForm");
const chatInput = document.querySelector("#chatInput");
const chatLog = document.querySelector("#chatLog");
const formState = document.querySelector("#formState");

let mediaRecorder;
let recordedChunks = [];
let conversationContext;
const currentSessionId = crypto.randomUUID();

function setStatus(message) {
  statusText.textContent = message;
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

async function postJson(url, body) {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await response.json();
  if (!response.ok) {
    throw new Error(data.detail || "Request thất bại.");
  }
  return data;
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
  setStatus("Đang ghi âm...");
}

async function stopRecording() {
  mediaRecorder.stop();
  recordButton.disabled = true;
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
      context: conversationContext,
    });
    const speechText = result.speech_text;
    const conversationReply = result.conversation_reply;
    if (speechText.text) {
      appendChatMessage("user", speechText.text);
      conversationContext = conversationReply.context;
      appendChatMessage("assistant", conversationReply.assistant_message);
      if (conversationReply.audio_key) {
        appendChatMessage("assistant", `Audio thu sẵn: ${conversationReply.audio_key}`);
      }
      renderFormState(conversationContext);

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
    recordButton.textContent = "Bắt đầu ghi âm";
    mediaRecorder = undefined;
  }
}

function appendChatMessage(role, text) {
  const message = document.createElement("p");
  message.className = `chat-message ${role}`;
  message.textContent = `${role === "user" ? "Bạn" : "Bot"}: ${text}`;
  chatLog.append(message);
  chatLog.scrollTop = chatLog.scrollHeight;
}

function renderFormState(context) {
  formState.textContent = JSON.stringify(
    {
      pickup: context.slots.pickup,
      destination: context.slots.destination,
      vehicle_type: context.slots.vehicle_type,
      confirmed: context.confirmed,
      booking: context.booking,
    },
    null,
    2,
  );
}

async function sendChatMessage(message) {
  appendChatMessage("user", message);
  const result = await postJson("/conversation/chat", {
    session_id: conversationContext?.session_id || currentSessionId,
    message,
    context: conversationContext,
  });

  conversationContext = result.context;
  appendChatMessage("assistant", result.assistant_message);
  if (result.audio_key) {
    appendChatMessage("assistant", `Audio thu sẵn: ${result.audio_key}`);
  }
  renderFormState(conversationContext);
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
