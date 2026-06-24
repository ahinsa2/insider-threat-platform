// Shared session helpers. The token lives in localStorage purely for this
// project's convenience -- anyone with script-execution access to this page
// (e.g. via an XSS vulnerability) could read it from here. A production
// system would use an httpOnly cookie instead, which JavaScript can never
// read at all. This is a known, named simplification, not a recommended
// real-world pattern -- worth saying exactly that if it comes up.

function saveSession(token, user) {
  localStorage.setItem("access_token", token);
  localStorage.setItem("user", JSON.stringify(user));
}

function getToken() {
  return localStorage.getItem("access_token");
}

function getUser() {
  const raw = localStorage.getItem("user");
  return raw ? JSON.parse(raw) : null;
}

function clearSession() {
  localStorage.removeItem("access_token");
  localStorage.removeItem("user");
}

function requireAuth() {
  if (!getToken()) {
    window.location.href = "/login";
  }
}

// Every authenticated request goes through this. A 401 here means the
// token is missing/expired -- bounce back to login rather than showing a
// broken dashboard.
async function apiFetch(url, options = {}) {
  const token = getToken();
  const headers = Object.assign({}, options.headers, {
    Authorization: `Bearer ${token}`,
  });
  const res = await fetch(url, Object.assign({}, options, { headers }));
  if (res.status === 401) {
    clearSession();
    window.location.href = "/login";
    return null;
  }
  return res;
}

function logout() {
  clearSession();
  window.location.href = "/login";
}
