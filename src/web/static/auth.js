const loginForm = document.querySelector("#loginForm");
const registerForm = document.querySelector("#registerForm");
const resendForm = document.querySelector("#resendForm");
const pageStatus = document.querySelector("#pageStatus");
const loginStatus = document.querySelector("#loginStatus");
const registerStatus = document.querySelector("#registerStatus");
const resendStatus = document.querySelector("#resendStatus");

async function postJson(url, body) {
  const response = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || "Request thất bại.");
  }
  return data;
}

function formPayload(form) {
  return Object.fromEntries(new FormData(form).entries());
}

function redirectForRole(user) {
  window.location.href = user.role === "admin" ? "/admin" : "/app";
}

function renderPageStatusFromQuery() {
  const params = new URLSearchParams(window.location.search);
  if (params.get("verified") === "1") {
    pageStatus.textContent = "Email đã được xác minh. Bạn có thể đăng nhập.";
    pageStatus.classList.add("success");
    window.history.replaceState({}, "", "/");
    return;
  }

  const verifyError = params.get("verify_error");
  if (!verifyError) {
    return;
  }

  const messages = {
    expired: "Link xác minh đã hết hạn. Hãy gửi lại email xác minh.",
    invalid: "Link xác minh không hợp lệ hoặc đã được sử dụng.",
  };
  pageStatus.textContent = messages[verifyError] || "Không thể xác minh email.";
  pageStatus.classList.add("error");
  window.history.replaceState({}, "", "/");
}

async function checkExistingSession() {
  const response = await fetch("/auth/me");
  if (!response.ok) {
    return;
  }
  redirectForRole(await response.json());
}

loginForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  loginStatus.textContent = "Đang đăng nhập...";
  try {
    const data = await postJson("/auth/login", formPayload(loginForm));
    sessionStorage.setItem("vvr_csrf_token", data.csrf_token);
    redirectForRole(data.user);
  } catch (error) {
    loginStatus.textContent = error.message;
  }
});

registerForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  registerStatus.textContent = "Đang tạo tài khoản...";
  try {
    const data = await postJson("/auth/register", formPayload(registerForm));
    registerStatus.textContent = data.message;
    registerForm.reset();
  } catch (error) {
    registerStatus.textContent = error.message;
  }
});

resendForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  resendStatus.textContent = "Đang gửi email xác minh...";
  try {
    const data = await postJson("/auth/resend-verification", formPayload(resendForm));
    resendStatus.textContent = data.message;
  } catch (error) {
    resendStatus.textContent = error.message;
  }
});

renderPageStatusFromQuery();
checkExistingSession();
