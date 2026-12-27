

document.addEventListener("DOMContentLoaded", function() {


  function estaLogado() {
    if (window.userIsAuthenticated === true) {
        return true;
    }

    const logoutBtn = document.getElementById('logoutBtn');
    return !!logoutBtn;
  }


  function obterToken() {
    return localStorage.getItem("token") || localStorage.getItem("usuario_logado");
  }

  
  var formAgendamento = document.getElementById("form-pet-service");
  if (formAgendamento) {
    formAgendamento.addEventListener("submit", function(event) {
      event.preventDefault();

   
      if (!estaLogado()) {
        mostrarStatusModal(false, " Você precisa estar logado para agendar um serviço!\n\nFaça login e tente novamente. ");
        return;
      }

      
      var petName = document.getElementById("inputPetName")?.value.trim();
      var data = document.getElementById("inputDate")?.value;
      var horario = document.getElementById("selectTime")?.value;
      var porte = document.getElementById("banhoPorte")?.value;

     
      if (!petName) {
        mostrarStatusModal(false, " Por favor, preencha o nome do seu pet.");
        return;
      }

      if (!data) {
        mostrarStatusModal(false, " Por favor, selecione uma data.");
        return;
      }

      if (!horario) {
        mostrarStatusModal(false, " Por favor, selecione um horário.");
        return;
      }

      
      mostrarStatusModal(true, 
        " Agendamento confirmado com sucesso! \n\n" +
        " Resumo do agendamento\n" +
        "•  Pet: " + petName + "\n" +
        "•  Data: " + data + " às " + horario + "\n" +
        "•  Serviço: Banho & Tosa\n" +
        "•  Porte: " + porte + "\n" +
        "•  Cliente: " + (window.userName || "Cliente") + "\n\n" +
        " Entraremos em contato para confirmar os detalhes!\n\n" +
        "Obrigado por confiar na PetMimos! "
      );
      
      formAgendamento.reset();
      
      // Fecha o modal
      fecharModalLocal('modalBanho');
    });
  }

  
  var btnConfirmarHotel = document.getElementById('btnConfirmarHotel');
  if (btnConfirmarHotel) {
    btnConfirmarHotel.addEventListener('click', function(event) {
      event.preventDefault();

      
      if (!estaLogado()) {
        fecharModalLocal('modalHotel');
        mostrarStatusModal(false, " Você precisa estar logado para reservar o Hotelzinho!\n\nFaça login e tente novamente. 🐾");
        return;
      }

      
      var petName = document.getElementById('inputPetName')?.value.trim();
      var dataInicio = document.getElementById('hotelDataInicio')?.value;
      var dataFim = document.getElementById('hotelDataFim')?.value;
      var porte = document.getElementById('hotelPorte')?.value;
      var observacao = document.getElementById('hotelObservacao')?.value.trim();

      
      if (!petName) {
        mostrarStatusModal(false, " Por favor, informe o nome do seu pet.");
        return;
      }

      if (!dataInicio || !dataFim) {
        mostrarStatusModal(false, " Por favor, selecione as datas de entrada e saída.");
        return;
      }

      if (dataFim <= dataInicio) {
        mostrarStatusModal(false, " A data de saída deve ser posterior à data de entrada.");
        return;
      }

      
      fecharModalLocal('modalHotel');
      mostrarStatusModal(true, 
        " Reserva confirmada com sucesso! \n\n" +
        " **Detalhes da reserva:**\n" +
        "• Pet: " + petName + "\n" +
        "• Entrada: " + dataInicio + "\n" +
        "• Saída: " + dataFim + "\n" +
        "• Porte: " + porte + "\n" +
        (observacao ? "• Observações: " + observacao + "\n" : "") +
        "\nEntraremos em contato para confirmar os detalhes. "
      );
    });
  }


  function fecharModalLocal(idModal) {
    var modalElemento = document.getElementById(idModal);
    if (modalElemento) {
      modalElemento.classList.remove("active");
    }
    var backdrop = document.querySelector(".modal-backdrop");
    if (backdrop) backdrop.remove();
    document.body.style.overflow = "";
  }

  
  document.addEventListener('keydown', function(e) {
    if (e.key === 'Escape') {
      document.querySelectorAll('.modal-overlay.active').forEach(function(modal) {
        fecharModalLocal(modal.id);
      });
    }
  });

  document.querySelectorAll('.modal-overlay').forEach(function(modal) {
    modal.addEventListener('click', function(e) {
      if (e.target === this) {
        fecharModalLocal(this.id);
      }
    });
  });


  document.querySelectorAll('.btn-cancel[data-modal], .modal-close[data-modal]').forEach(function(btn) {
    btn.addEventListener('click', function() {
      var modalId = this.getAttribute('data-modal');
      if (modalId) {
        fecharModalLocal(modalId);
      }
    });
  });


  window.estaLogado = estaLogado;
  window.fecharModalLocal = fecharModalLocal;
});