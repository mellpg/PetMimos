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
// ============================================================
// 🔥 REMOVE CÍRCULO AZUL DO BOTÃO X DO MODAL
// ============================================================
document.addEventListener('DOMContentLoaded', function() {
    // Função para remover o foco do botão X
    function removerFocoBotaoX() {
        const botoesX = document.querySelectorAll('.modal-header .btn-close');
        botoesX.forEach(function(btn) {
            // Remove o foco
            btn.blur();
            // Remove qualquer atributo de foco
            btn.removeAttribute('data-focus');
            // Força a remoção do outline
            btn.style.outline = 'none';
            btn.style.boxShadow = 'none';
            btn.style.border = 'none';
        });
    }

    // Observa quando o modal é aberto
    const modalElement = document.getElementById('petMimosModal');
    if (modalElement) {
        modalElement.addEventListener('shown.bs.modal', function() {
            // Aguarda um pouco e remove o foco
            setTimeout(removerFocoBotaoX, 50);
            setTimeout(removerFocoBotaoX, 200);
        });

        // Remove o foco ao fechar também
        modalElement.addEventListener('hide.bs.modal', function() {
            removerFocoBotaoX();
        });
    }

    // Remove o foco de QUALQUER botão X que aparecer
    document.addEventListener('click', function(e) {
        if (e.target.closest('.btn-close')) {
            setTimeout(removerFocoBotaoX, 10);
        }
    });

    // Remove o foco quando o modal for mostrado por qualquer motivo
    const observer = new MutationObserver(function() {
        if (modalElement && modalElement.classList.contains('show')) {
            removerFocoBotaoX();
        }
    });

    if (modalElement) {
        observer.observe(modalElement, {
            attributes: true,
            attributeFilter: ['class']
        });
    }

    // Executa imediatamente ao carregar
    setTimeout(removerFocoBotaoX, 100);
});

// ============================================================
// 🔥 SOBRESCREVE O MÉTODO SHOW DO MODAL (SOLUÇÃO EXTREMA)
// ============================================================
(function() {
    const originalModalShow = bootstrap.Modal.prototype.show;
    bootstrap.Modal.prototype.show = function() {
        originalModalShow.call(this);
        // Aguarda o modal mostrar e remove o foco
        setTimeout(function() {
            const botoesX = document.querySelectorAll('.modal-header .btn-close');
            botoesX.forEach(function(btn) {
                btn.blur();
                btn.style.outline = 'none';
                btn.style.boxShadow = 'none';
                btn.style.border = 'none';
            });
        }, 100);
    };
})();

// ============================================================
// 🔥 DESATIVA FOCUS DO BOOTSTRAP NOS MODAIS
// ============================================================
document.addEventListener('DOMContentLoaded', function() {
    // Remove o atributo autofocus de qualquer elemento
    document.querySelectorAll('[autofocus]').forEach(function(el) {
        el.removeAttribute('autofocus');
    });

    // Impede que o Bootstrap dê foco no botão X
    const modalElement = document.getElementById('petMimosModal');
    if (modalElement) {
        modalElement.addEventListener('shown.bs.modal', function(e) {
            // Previne o foco automático
            e.preventDefault();
            // Mantém o foco no body ou em outro lugar
            document.body.focus();
            
            // Remove o foco do botão X
            const btnX = this.querySelector('.btn-close');
            if (btnX) {
                btnX.blur();
                btnX.style.outline = 'none';
                btnX.style.boxShadow = 'none';
            }
        });
    }
});
// ============================================================
// 🔥 REMOVE CÍRCULO AZUL DO X DOS ALERTS VIA JS
// ============================================================
document.addEventListener('DOMContentLoaded', function() {
    // Função que remove o foco e estilo do X
    function corrigirBtnClose() {
        document.querySelectorAll('.alert .btn-close').forEach(function(btn) {
            // Remove foco
            btn.blur();
            // Remove estilos indesejados
            btn.style.outline = 'none';
            btn.style.boxShadow = 'none';
            btn.style.border = 'none';
            btn.style.backgroundColor = 'transparent';
            // Força o background do X
            btn.style.backgroundImage = 'url("data:image/svg+xml,%3csvg xmlns=\'http://www.w3.org/2000/svg\' viewBox=\'0 0 16 16\' fill=\'%23000\'%3e%3cpath d=\'M.293.293a1 1 0 011.414 0L8 6.586 14.293.293a1 1 0 111.414 1.414L9.414 8l6.293 6.293a1 1 0 01-1.414 1.414L8 9.414l-6.293 6.293a1 1 0 01-1.414-1.414L6.586 8 .293 1.707a1 1 0 010-1.414z\'/%3e%3c/svg%3e")';
            btn.style.backgroundSize = '14px';
            btn.style.backgroundRepeat = 'no-repeat';
            btn.style.backgroundPosition = 'center';
        });
    }

    // Executa imediatamente
    setTimeout(corrigirBtnClose, 100);

    // Observa mudanças no DOM (para alerts que aparecem depois)
    const observer = new MutationObserver(function() {
        corrigirBtnClose();
    });

    observer.observe(document.body, {
        childList: true,
        subtree: true
    });

    // Executa sempre que um alert for adicionado
    document.addEventListener('DOMNodeInserted', function(e) {
        if (e.target.classList && e.target.classList.contains('alert')) {
            setTimeout(corrigirBtnClose, 50);
        }
    });
});
// ============================================================
// ABRIR MODAL DE BOAS-VINDAS
// ============================================================
function abrirWelcomeModal(nome) {
    const modalElement = document.getElementById('welcomeModal');
    if (!modalElement) return;
    
    // Atualiza o nome do usuário
    const nomeElement = document.getElementById('welcomeUserName');
    if (nomeElement) {
        nomeElement.textContent = `Olá, ${nome}!`;
    }
    
    // Abre o modal
    const modal = new bootstrap.Modal(modalElement, {
        backdrop: 'static',
        keyboard: false
    });
    modal.show();
    
    // Fecha automaticamente após 5 segundos
    setTimeout(function() {
        modal.hide();
    }, 5000);
}

// ============================================================
// EXEMPLO DE USO - QUANDO O USUÁRIO LOGAR
// ============================================================
// Na sua view de login, após o login bem-sucedido, faça:
// abrirWelcomeModal('melpg');