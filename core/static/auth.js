// ============================================================
// AUTH.JS - LOGIN E CADASTRO
// ============================================================

if (!window._authInicializado) {
  window._authInicializado = true;

  document.addEventListener("DOMContentLoaded", function() {
    const formLogin = document.querySelector("#collapseLogin form");
    const formCadastro = document.querySelector("#collapseCadastro form");

    if (formLogin) {
      formLogin.addEventListener("submit", function() {
        localStorage.setItem("token", "usuario_autenticado");
        localStorage.setItem("usuario_logado", "true");
      });
    }

    if (formCadastro) {
      formCadastro.addEventListener("submit", function() {
        localStorage.setItem("token", "usuario_autenticado");
        localStorage.setItem("usuario_logado", "true");
      });
    }
  });
}

// ============================================================
// BOTÃO LOGOUT
// ============================================================
document.addEventListener('DOMContentLoaded', function() {
    const logoutBtn = document.getElementById('logoutBtn');
    if (logoutBtn) {
        logoutBtn.addEventListener('click', function(e) {
            e.preventDefault();
            
            // Faz logout via Django
            fetch('/members/logout/', {
                method: 'GET',
                headers: {
                    'X-CSRFToken': document.querySelector('meta[name="csrf-token"]')?.getAttribute('content') || '',
                }
            }).then(function(response) {
                // Limpa localStorage
                localStorage.removeItem('token');
                localStorage.removeItem('usuario_logado');
                
                // Mostra modal de sucesso
                mostrarStatusModal(true, '✅ Você foi deslogado com sucesso!\n\nVolte sempre para cuidar do seu pet! 🐾❤️');
                
                // Recarrega a página após 2 segundos
                setTimeout(function() {
                    window.location.href = '/';
                }, 2000);
            }).catch(function(error) {
                console.error('Erro ao deslogar:', error);
                mostrarStatusModal(false, '❌ Erro ao deslogar. Tente novamente!');
            });
        });
    }
});