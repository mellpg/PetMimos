
// AUTH.JS - Logout e limpeza segura de tokens JWT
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

function limparTokensLocal() {
  if (window.PetMimosAPI && typeof window.PetMimosAPI.clearTokens === "function") {
    window.PetMimosAPI.clearTokens();
    return;
  }
  localStorage.removeItem("pm_access_token");
  localStorage.removeItem("pm_refresh_token");
  localStorage.removeItem("token");
  localStorage.removeItem("usuario_logado");
}

document.addEventListener("DOMContentLoaded", function () {
  const logoutBtn = document.getElementById("logoutBtn");
  if (!logoutBtn) return;

  logoutBtn.addEventListener("click", function (e) {
    e.preventDefault();

    fetch("/logout/", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-CSRFToken": getCsrfToken(),
      },
      credentials: "same-origin",
    })
      .then(function () {
        limparTokensLocal();
        if (typeof window.mostrarStatusModal === "function") {
          window.mostrarStatusModal(
            true,
            "Você foi deslogado com sucesso!"
          );
        }
        setTimeout(function () {
          window.location.href = "/";
        }, 1200);
      })
      .catch(function () {
        limparTokensLocal();
        if (typeof window.mostrarStatusModal === "function") {
          window.mostrarStatusModal(false, " Erro ao deslogar.");
        }
      });
  });
});
