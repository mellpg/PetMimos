// ============================================================
// 1. FUNÇÃO PARA EXIBIR O MODAL DO PETMIMOS (CORRIGIDA)
// ============================================================
function mostrarStatusModal(sucesso, mensagem) {
  // Fecha outros modais abertos
  const modaisParaFechar = ["reservaModal", "compraModal"];
  modaisParaFechar.forEach(function(id) {
    const modalEl = document.getElementById(id);
    if (modalEl) {
      const instance = bootstrap.Modal.getInstance(modalEl);
      if (instance) instance.hide();
    }
  });

  const meuModalElemento = document.getElementById("petMimosModal");
  if (!meuModalElemento) return;

  let modalBootstrap = bootstrap.Modal.getInstance(meuModalElemento);
  if (!modalBootstrap) {
    modalBootstrap = new bootstrap.Modal(meuModalElemento);
  }

  const elementoIcone = document.getElementById("modalIcon");
  const elementoMensagem = document.getElementById("modalMessage");
  const elementoBotao = document.getElementById("modalButton");

  if (elementoMensagem) {
    elementoMensagem.textContent = mensagem;
  }

  if (sucesso) {
    if (elementoIcone) {
      elementoIcone.innerHTML = '<i class="bi bi-check-circle-fill" style="color: #28a745; font-size: 3.5rem;"></i>';
    }
    if (elementoBotao) {
      elementoBotao.style.background = '#28a745';
      elementoBotao.style.color = 'white';
      elementoBotao.className = 'btn fw-bold px-5 py-2';
      elementoBotao.innerHTML = '<i class="bi bi-check-lg"></i> Entendido';
    }
  } else {
    if (elementoIcone) {
      elementoIcone.innerHTML = '<i class="bi bi-exclamation-triangle-fill" style="color: #dc3545; font-size: 3.5rem;"></i>';
    }
    if (elementoBotao) {
      elementoBotao.style.background = '#dc3545';
      elementoBotao.style.color = 'white';
      elementoBotao.className = 'btn fw-bold px-5 py-2';
      elementoBotao.innerHTML = '<i class="bi bi-check-lg"></i> Entendido';
    }
  }

  modalBootstrap.show();
}

// ============================================================
// 2. INICIALIZAÇÃO
// ============================================================
document.addEventListener("DOMContentLoaded", function() {
  console.log("📄 Página carregada:", window.location.pathname);

  // Remove data-bs-toggle para evitar conflitos
  document.querySelectorAll(".dropdown-toggle").forEach(function(toggle) {
    toggle.removeAttribute("data-bs-toggle");
  });

  // Controle de dropdowns
  document.addEventListener("click", function(e) {
    const toggle = e.target.closest(".dropdown-toggle");
    if (toggle) {
      e.preventDefault();
      e.stopPropagation();

      const menu = toggle.nextElementSibling;
      if (menu && menu.classList.contains("dropdown-menu")) {
        const estaAberto = menu.classList.contains("show");

        document.querySelectorAll(".dropdown-menu.show").forEach(function(m) {
          m.classList.remove("show");
          const btn = m.closest(".dropdown").querySelector(".dropdown-toggle");
          if (btn) btn.classList.remove("show");
        });

        if (!estaAberto) {
          menu.classList.add("show");
          toggle.classList.add("show");
        }
      }
      return;
    }

    if (!e.target.closest(".dropdown")) {
      document.querySelectorAll(".dropdown-menu.show").forEach(function(menu) {
        menu.classList.remove("show");
        const btn = menu.closest(".dropdown").querySelector(".dropdown-toggle");
        if (btn) btn.classList.remove("show");
      });
    }
  });

  // Navegação por âncora
  document.querySelectorAll('a[href*="#"]').forEach(function(link) {
    link.addEventListener("click", function(e) {
      const href = this.getAttribute("href");
      if (!href || !href.includes("#")) return;

      const partes = href.split("#");
      const urlDestino = partes[0];
      const secao = partes[1];

      if (!secao) return;

      const urlAtual = window.location.pathname;
      const paginaAtual = urlAtual.replace(/\/$/, "");
      const paginaDestino = urlDestino.replace(/\/$/, "");

      if (paginaDestino === "" || paginaAtual === paginaDestino) {
        e.preventDefault();

        document.querySelectorAll(".dropdown-menu.show").forEach(function(menu) {
          menu.classList.remove("show");
          const btn = menu.closest(".dropdown").querySelector(".dropdown-toggle");
          if (btn) btn.classList.remove("show");
        });

        const elemento = document.getElementById(secao);
        if (elemento) {
          elemento.scrollIntoView({ behavior: "smooth", block: "start" });
          history.pushState(null, null, "#" + secao);
        }
      }
    });
  });

  // Restaura âncora
  if (window.location.hash) {
    setTimeout(function() {
      const id = window.location.hash.substring(1);
      const elemento = document.getElementById(id);
      if (elemento) {
        elemento.scrollIntoView({ behavior: "smooth", block: "start" });
      }
    }, 500);
  }

  console.log("✅ Sistema inicializado com sucesso!");
});

console.log("📦 main.js carregado!");




function getCSRFToken() {
    const name = 'csrftoken';
    const cookies = document.cookie.split(';');
    for (let cookie of cookies) {
        const [key, value] = cookie.trim().split('=');
        if (key === name) return value;
    }
    return null;
}