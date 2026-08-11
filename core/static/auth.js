// ============================================================
// AUTH.JS - LOGIN, CADASTRO E LOGOUT CORRIGIDO
// ============================================================

// ============================================================
// FUNÇÃO PARA OBTER CSRF TOKEN
// ============================================================
function getCsrfToken() {
    const name = 'csrftoken';
    const cookies = document.cookie.split(';');
    for (let cookie of cookies) {
        const [key, value] = cookie.trim().split('=');
        if (key === name) return value;
    }
    return null;
}

// ============================================================
// FUNÇÃO PARA MOSTRAR STATUS MODAL
// ============================================================
function mostrarStatusModal(sucesso, mensagem) {
    const modalElement = document.getElementById('petMimosModal');
    if (!modalElement) return;
    
    const modal = new bootstrap.Modal(modalElement);
    const icon = document.getElementById('modalIcon');
    const message = document.getElementById('modalMessage');
    const button = document.getElementById('modalButton');
    
    if (sucesso) {
        icon.innerHTML = '<i class="bi bi-check-circle-fill" style="color: #28a745; font-size: 3.5rem;"></i>';
        button.style.background = '#28a745';
        button.style.color = 'white';
        button.innerHTML = '<i class="bi bi-check-lg"></i> Entendido';
    } else {
        icon.innerHTML = '<i class="bi bi-exclamation-triangle-fill" style="color: #dc3545; font-size: 3.5rem;"></i>';
        button.style.background = '#dc3545';
        button.style.color = 'white';
        button.innerHTML = '<i class="bi bi-check-lg"></i> Entendido';
    }
    
    message.textContent = mensagem;
    modal.show();
}

// ============================================================
// INICIALIZAÇÃO - LOGIN E CADASTRO
// ============================================================
if (!window._authInicializado) {
    window._authInicializado = true;

    document.addEventListener("DOMContentLoaded", function() {
        const formLogin = document.querySelector("#collapseLogin form");
        const formCadastro = document.querySelector("#collapseCadastro form");

        if (formLogin) {
            formLogin.addEventListener("submit", function() {
                //localStorage.setItem("token", "usuario_autenticado");
                //localStorage.setItem("usuario_logado", "true");
            });
        }

        if (formCadastro) {
            formCadastro.addEventListener("submit", function() {
                localStorage.setItem("token", "usuario_autenticado");
                localStorage.setItem("usuario_logado", "true");
            });
        }
        
        console.log('✅ Auth.js inicializado com sucesso!');
    });
}

// ============================================================
// 🔥 BOTÃO LOGOUT - CORRIGIDO (URL CERTA)
// ============================================================
document.addEventListener('DOMContentLoaded', function() {
    const logoutBtn = document.getElementById('logoutBtn');
    if (logoutBtn) {
        logoutBtn.addEventListener('click', function(e) {
            e.preventDefault();
            
            console.log('🔄 Realizando logout...');
            
            // 🔥 URL CORRETA: /logout/ (NÃO /members/logout/)
            const csrfToken = getCsrfToken();
            
            fetch('/logout/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrfToken || '',
                },
                credentials: 'include',
            })
            .then(function(response) {
                console.log('📥 Resposta do logout:', response.status);
                
                // Limpa localStorage
                //localStorage.removeItem('token');
                // localStorage.removeItem('usuario_logado');
                
                // Mostra modal de sucesso
                mostrarStatusModal(true, '✅ Você foi deslogado com sucesso!\n\nVolte sempre para cuidar do seu pet! 🐾❤️');
                
                // Recarrega a página após 2 segundos
                setTimeout(function() {
                    window.location.href = '/';
                }, 2000);
            })
            .catch(function(error) {
                console.error('❌ Erro ao deslogar:', error);
                
                // Mesmo com erro, limpa localStorage e redireciona
                localStorage.removeItem('token');
                localStorage.removeItem('usuario_logado');
                mostrarStatusModal(false, '⚠️ Erro ao deslogar. Tente novamente!');
            });
        });
    }
});

console.log('✅ Auth.js carregado com sucesso!');