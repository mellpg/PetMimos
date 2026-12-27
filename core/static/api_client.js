
(function () {
  const ACCESS_KEY = "pm_access_token";
  const REFRESH_KEY = "pm_refresh_token";
  let refreshPromise = null;

  function getCsrfToken() {
    const input = document.querySelector("[name=csrfmiddlewaretoken]");
    if (input && input.value) return input.value;
    const meta = document.querySelector('meta[name="csrf-token"]');
    if (meta && meta.content) return meta.content;
    const cookies = document.cookie.split(";");
    for (const cookie of cookies) {
      const [key, value] = cookie.trim().split("=");
      if (key === "csrftoken") return decodeURIComponent(value || "");
    }
    return "";
  }

  function getAccessToken() {
    return localStorage.getItem(ACCESS_KEY);
  }

  function getRefreshToken() {
    return localStorage.getItem(REFRESH_KEY);
  }

  function setTokens(access, refresh) {
    if (access) localStorage.setItem(ACCESS_KEY, access);
    if (refresh) localStorage.setItem(REFRESH_KEY, refresh);
  }

  function clearTokens() {
    localStorage.removeItem(ACCESS_KEY);
    localStorage.removeItem(REFRESH_KEY);
    localStorage.removeItem("token");
    localStorage.removeItem("usuario_logado");
  }

  function handleUnauthorized() {
    clearTokens();
    if (typeof window.mostrarStatusModal === "function") {
      window.mostrarStatusModal(
        false,
        " Sua sessão expirou ou você precisa fazer login para continuar."
      );
    }
    const loginModal = document.getElementById("loginModal");
    if (loginModal && window.bootstrap && window.bootstrap.Modal) {
      const instance =
        window.bootstrap.Modal.getInstance(loginModal) ||
        new window.bootstrap.Modal(loginModal);
      instance.show();
      return;
    }
    if (window.location.pathname !== "/") {
      setTimeout(function () {
        window.location.href = "/";
      }, 1500);
    }
  }

  async function obtainSessionToken() {
    try {
      const resp = await fetch("/api/auth/session-token/", {
        method: "POST",
        credentials: "same-origin",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": getCsrfToken(),
        },
      });
      if (!resp.ok) return null;
      const data = await resp.json();
      if (data.access && data.refresh) {
        setTokens(data.access, data.refresh);
        return data.access;
      }
      return null;
    } catch (_) {
      return null;
    }
  }

  async function refreshAccessToken() {
    if (refreshPromise) return refreshPromise;

    refreshPromise = (async function () {
      const refresh = getRefreshToken();
      if (!refresh) {
        return obtainSessionToken();
      }
      try {
        const resp = await fetch("/api/token/refresh/", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ refresh }),
        });
        if (!resp.ok) {
          return obtainSessionToken();
        }
        const data = await resp.json();
        if (data.access) {
          setTokens(data.access, data.refresh || refresh);
          return data.access;
        }
        return null;
      } catch (_) {
        return null;
      } finally {
        refreshPromise = null;
      }
    })();

    return refreshPromise;
  }

  async function ensureToken() {
    const token = getAccessToken();
    if (token) return token;
    if (window.userIsAuthenticated === true) {
      return obtainSessionToken();
    }
    return null;
  }

  async function apiFetch(url, options = {}, _retried = false) {
    const opts = Object.assign({}, options);
    const headers = Object.assign({}, opts.headers || {});

    if (opts.body && !(opts.body instanceof FormData) && !headers["Content-Type"]) {
      headers["Content-Type"] = "application/json";
    }

    const token = await ensureToken();
    if (token) {
      headers["Authorization"] = "Bearer " + token;
    }

    opts.headers = headers;

    const response = await fetch(url, opts);

    if (response.status === 401 && !_retried) {
      const newAccess = await refreshAccessToken();
      if (newAccess) {
        return apiFetch(url, options, true);
      }
      handleUnauthorized();
    }

    return response;
  }

  window.PetMimosAPI = {
    getCsrfToken,
    getAccessToken,
    getRefreshToken,
    setTokens,
    clearTokens,
    ensureToken,
    refreshAccessToken,
    apiFetch,
    handleUnauthorized,
  };

  document.addEventListener("DOMContentLoaded", function () {
    if (window.userIsAuthenticated === true && !getAccessToken()) {
      obtainSessionToken();
    } else if (window.userIsAuthenticated === false && (getAccessToken() || getRefreshToken())) {
      clearTokens();
    }
  });
})();
