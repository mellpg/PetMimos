// ============================================================
// SERVICES.JS - COMPLETO E CORRIGIDO
// ============================================================

document.addEventListener("DOMContentLoaded", function() {

  // ============================================================
  // 🔥 FUNÇÃO PARA VERIFICAR SE ESTÁ LOGADO (VIA SESSÃO)
  // ============================================================
  function estaLogado() {
    // Verifica se o botão de logout existe (só aparece quando logado)
    // OU verifica se há um elemento com dados do usuário
    const logoutBtn = document.getElementById('logoutBtn');
    const userMenu = document.querySelector('.user-menu');
    
    // Se encontrar o botão de logout, está logado
    if (logoutBtn) return true;
    
    // Se encontrar um menu de usuário, está logado
    if (userMenu) return true;
    
    // Fallback: verifica se há um cookie de sessão (não muito confiável)
    // OU verifica se o token existe no localStorage (para compatibilidade)
    const token = localStorage.getItem("token") || localStorage.getItem("usuario_logado");
    return !!token;
  }

  // ============================================================
  // FUNÇÃO PARA OBTER TOKEN (FALLBACK)
  // ============================================================
  function obterToken() {
    return localStorage.getItem("token") || localStorage.getItem("usuario_logado");
  }

  // ============================================================
  // FORMULÁRIO DE BANHO - CORRIGIDO
  // ============================================================
  var formAgendamento = document.getElementById("form-pet-service");
  if (formAgendamento) {
    formAgendamento.addEventListener("submit", function(event) {
      event.preventDefault();

      // 🔥 VERIFICA LOGIN PELA SESSÃO
      if (!estaLogado()) {
        mostrarStatusModal(false, "🔒 Você precisa estar logado para agendar um serviço!\n\nFaça login e tente novamente. 🐾");
        return;
      }

      // 🔥 PEGA OS DADOS
      var petName = document.getElementById("inputPetName")?.value.trim();
      var data = document.getElementById("inputDate")?.value;
      var horario = document.getElementById("selectTime")?.value;
      var porte = document.getElementById("banhoPorte")?.value;

      // 🔥 VALIDAÇÃO
      if (!petName) {
        mostrarStatusModal(false, "⚠️ Por favor, preencha o nome do seu pet.");
        return;
      }

      if (!data) {
        mostrarStatusModal(false, "⚠️ Por favor, selecione uma data.");
        return;
      }

      if (!horario) {
        mostrarStatusModal(false, "⚠️ Por favor, selecione um horário.");
        return;
      }

      // 🔥 SUCESSO
    mostrarStatusModal(true, 
    "✅ Agendamento confirmado com sucesso! 🎉\n\n" +
    "📋 Resumo do agendamento #3\n" +
    "• 🐾 Pet: " + petName + "\n" +
    "• 📅 Data: " + data + " às " + horario + "\n" +
    "• 🏷️ Serviço: Banho & Tosa\n" +
    "• 📏 Porte: " + porte + "\n" +
    "• 👤 Cliente: Mel pereira guimarães\n\n" +
    "📞 Entraremos em contato para confirmar os detalhes!\n\n" +
    "Obrigado por confiar na PetMimos! 🐾❤️"
);
      
      formAgendamento.reset();
      
      // Fecha o modal
      fecharModalLocal('modalBanho');
    });
  }

  // ============================================================
  // HOTEL & CRECHE - CORRIGIDO
  // ============================================================
  var btnConfirmarHotel = document.getElementById('btnConfirmarHotel');
  if (btnConfirmarHotel) {
    btnConfirmarHotel.addEventListener('click', function(event) {
      event.preventDefault();

      // 🔥 VERIFICA LOGIN PELA SESSÃO
      if (!estaLogado()) {
        fecharModalLocal('modalHotel');
        mostrarStatusModal(false, "🔒 Você precisa estar logado para reservar o Hotelzinho!\n\nFaça login e tente novamente. 🐾");
        return;
      }

      // 🔥 PEGA OS DADOS
      var petName = document.getElementById('inputPetName')?.value.trim();
      var dataInicio = document.getElementById('hotelDataInicio')?.value;
      var dataFim = document.getElementById('hotelDataFim')?.value;
      var porte = document.getElementById('hotelPorte')?.value;
      var observacao = document.getElementById('hotelObservacao')?.value.trim();

      // 🔥 VALIDAÇÃO
      if (!petName) {
        mostrarStatusModal(false, "⚠️ Por favor, informe o nome do seu pet.");
        return;
      }

      if (!dataInicio || !dataFim) {
        mostrarStatusModal(false, "⚠️ Por favor, selecione as datas de entrada e saída.");
        return;
      }

      if (dataFim <= dataInicio) {
        mostrarStatusModal(false, "⚠️ A data de saída deve ser posterior à data de entrada.");
        return;
      }

      // 🔥 SUCESSO
      fecharModalLocal('modalHotel');
      mostrarStatusModal(true, 
        "✅ Reserva confirmada com sucesso! 🎉\n\n" +
        "📋 **Detalhes da reserva:**\n" +
        "• Pet: " + petName + "\n" +
        "• Entrada: " + dataInicio + "\n" +
        "• Saída: " + dataFim + "\n" +
        "• Porte: " + porte + "\n" +
        (observacao ? "• Observações: " + observacao + "\n" : "") +
        "\nEntraremos em contato para confirmar os detalhes. 🐾"
      );
    });
  }

  // ============================================================
  // FUNÇÃO PARA FECHAR MODAIS
  // ============================================================
  function fecharModalLocal(idModal) {
    var modalElemento = document.getElementById(idModal);
    if (modalElemento) {
      modalElemento.classList.remove("active");
    }
    var backdrop = document.querySelector(".modal-backdrop");
    if (backdrop) backdrop.remove();
    document.body.style.overflow = "";
  }

  // ============================================================
  // FECHAR MODAIS COM ESC
  // ============================================================
  document.addEventListener('keydown', function(e) {
    if (e.key === 'Escape') {
      document.querySelectorAll('.modal-overlay.active').forEach(function(modal) {
        fecharModalLocal(modal.id);
      });
    }
  });

  // ============================================================
  // FECHAR MODAIS CLICANDO NO OVERLAY
  // ============================================================
  document.querySelectorAll('.modal-overlay').forEach(function(modal) {
    modal.addEventListener('click', function(e) {
      if (e.target === this) {
        fecharModalLocal(this.id);
      }
    });
  });

  // ============================================================
  // FECHAR MODAIS PELO BOTÃO CANCELAR
  // ============================================================
  document.querySelectorAll('.btn-cancel[data-modal], .modal-close[data-modal]').forEach(function(btn) {
    btn.addEventListener('click', function() {
      var modalId = this.getAttribute('data-modal');
      if (modalId) {
        fecharModalLocal(modalId);
      }
    });
  });

  // ============================================================
  // OBSERVAR MUDANÇAS NO DOM PARA DETECTAR LOGIN/LOGOUT
  // ============================================================
  // Cria um MutationObserver para detectar quando o botão logout aparece/desaparece
  var observer = new MutationObserver(function() {
    // Verifica se o botão logout foi adicionado ou removido
    var logoutBtn = document.getElementById('logoutBtn');
    console.log('🔄 Estado do login atualizado:', logoutBtn ? 'Logado' : 'Deslogado');
  });

  // Observa o corpo da página por mudanças
  observer.observe(document.body, {
    childList: true,
    subtree: true
  });

  console.log('📦 Services.js carregado com sucesso!');
});