// ============================================================
// PRODUTOS.JS - VERSÃO FUNCIONAL SEM BOTÃO DE TESTE
// ============================================================

document.addEventListener("DOMContentLoaded", function() {
    console.log("📦 Módulo de Produtos carregado com sucesso!");

    // ============================================================
    // FUNÇÃO PRINCIPAL DE FILTRAR
    // ============================================================
    function filtrarProdutos() {
        const produtos = document.querySelectorAll('.product-card');
        const catRacao = document.getElementById('catRacao');
        const catBrinquedos = document.getElementById('catBrinquedos');
        const catAcessorios = document.getElementById('catAcessorios');
        const catSaude = document.getElementById('catSaude');
        const catTodos = document.getElementById('catTodos');
        const rangePreco = document.getElementById('rangePreco');
        
        let visibleCount = 0;
        const categoriasSelecionadas = [];
        
        // Pega o valor do range de preço
        const precoMax = parseFloat(rangePreco ? rangePreco.value : 300) || 300;
        
        // Se "Todos" estiver marcado, mostra tudo (mas ainda filtra por preço)
        if (catTodos && catTodos.checked) {
            produtos.forEach(produto => {
                const col = produto.closest('.col');
                const preco = extrairPreco(produto);
                if (col) {
                    if (preco <= precoMax) {
                        col.style.display = 'block';
                        visibleCount++;
                    } else {
                        col.style.display = 'none';
                    }
                }
            });
            atualizarContador(visibleCount);
            return;
        }
        
        // Coleta categorias selecionadas
        if (catRacao && catRacao.checked) categoriasSelecionadas.push('Rações');
        if (catBrinquedos && catBrinquedos.checked) categoriasSelecionadas.push('Brinquedos');
        if (catAcessorios && catAcessorios.checked) categoriasSelecionadas.push('Acessórios');
        if (catSaude && catSaude.checked) categoriasSelecionadas.push('Farmácia / Higiene');
        
        // Se nenhuma categoria selecionada, mostra todos (mas filtra por preço)
        if (categoriasSelecionadas.length === 0) {
            produtos.forEach(produto => {
                const col = produto.closest('.col');
                const preco = extrairPreco(produto);
                if (col) {
                    if (preco <= precoMax) {
                        col.style.display = 'block';
                        visibleCount++;
                    } else {
                        col.style.display = 'none';
                    }
                }
            });
            atualizarContador(visibleCount);
            return;
        }
        
        // Filtra produtos por categoria E preço
        produtos.forEach(produto => {
            const categoria = produto.querySelector('.product-category')?.textContent?.trim() || '';
            const match = categoriasSelecionadas.some(cat => categoria.includes(cat));
            const preco = extrairPreco(produto);
            
            const col = produto.closest('.col');
            if (col) {
                if (match && preco <= precoMax) {
                    col.style.display = 'block';
                    visibleCount++;
                } else {
                    col.style.display = 'none';
                }
            }
        });
        
        atualizarContador(visibleCount);
    }
    
    // Função para extrair o preço do produto
    function extrairPreco(produto) {
        const precoTexto = produto.querySelector('.current-price')?.textContent?.replace('R$ ', '').replace(',', '.') || '0';
        return parseFloat(precoTexto) || 0;
    }

    function atualizarContador(count) {
        const contador = document.querySelector('.bg-white .text-muted');
        if (contador) {
            contador.textContent = `Exibindo ${count} ${count === 1 ? 'produto' : 'produtos'} encontrados`;
        }
    }

    // ============================================================
    // ADICIONA EVENTOS AOS CHECKBOXES
    // ============================================================
    const checkboxes = document.querySelectorAll('#catRacao, #catBrinquedos, #catAcessorios, #catSaude, #catTodos');
    
    checkboxes.forEach(checkbox => {
        checkbox.addEventListener('change', function() {
            // Se for "Todos", sincroniza os outros
            if (this.id === 'catTodos') {
                const outros = document.querySelectorAll('#catRacao, #catBrinquedos, #catAcessorios, #catSaude');
                outros.forEach(cb => {
                    cb.checked = this.checked;
                });
            } else {
                // Se desmarcou algum, desmarca "Todos"
                if (!this.checked) {
                    const catTodos = document.getElementById('catTodos');
                    if (catTodos) catTodos.checked = false;
                }
                
                // Verifica se todos estão marcados
                const todos = document.querySelectorAll('#catRacao, #catBrinquedos, #catAcessorios, #catSaude');
                const todosMarcados = Array.from(todos).every(cb => cb.checked);
                if (todosMarcados) {
                    const catTodos = document.getElementById('catTodos');
                    if (catTodos) catTodos.checked = true;
                }
            }
            
            filtrarProdutos();
        });
    });

    // ============================================================
    // RANGE DE PREÇO
    // ============================================================
    const rangePreco = document.getElementById('rangePreco');
    if (rangePreco) {
        // Atualiza o texto do range
        rangePreco.addEventListener('input', function() {
            const span = this.parentElement?.querySelector('.d-flex .text-muted');
            if (span) {
                const spans = span.querySelectorAll('span');
                if (spans.length >= 2) {
                    spans[1].textContent = `Até R$ ${this.value}`;
                } else {
                    // Se não tiver os spans, recria
                    span.innerHTML = `<span>R$ 0</span><span>Até R$ ${this.value}</span>`;
                }
            }
            filtrarProdutos();
        });
        
        // Define o valor inicial
        rangePreco.value = 300;
        rangePreco.max = 300;
    }

    // ============================================================
    // RADIO DE ESPÉCIE
    // ============================================================
    const radioAnimal = document.querySelectorAll('input[name="radioAnimal"]');
    radioAnimal.forEach(radio => {
        radio.addEventListener('change', function() {
            filtrarProdutos();
        });
    });

    // ============================================================
    // ORDENAÇÃO
    // ============================================================
    const sortSelect = document.getElementById('sortSelect');
    if (sortSelect) {
        sortSelect.addEventListener('change', function() {
            ordenarProdutos();
            filtrarProdutos();
        });
    }

    function ordenarProdutos() {
        const sortValue = sortSelect.value;
        const grid = document.querySelector('.row.g-3');
        const items = Array.from(grid.querySelectorAll('.col'));

        items.sort((a, b) => {
            const precoA = extrairPreco(a.querySelector('.product-card'));
            const precoB = extrairPreco(b.querySelector('.product-card'));
            const nomeA = a.querySelector('.product-name')?.textContent || '';
            const nomeB = b.querySelector('.product-name')?.textContent || '';

            switch (sortValue) {
                case 'menor': return precoA - precoB;
                case 'maior': return precoB - precoA;
                default: return nomeA.localeCompare(nomeB);
            }
        });

        items.forEach(item => grid.appendChild(item));
    }

    // ============================================================
    // INICIALIZAÇÃO
    // ============================================================
    const totalProdutos = document.querySelectorAll('.product-card').length;
    atualizarContador(totalProdutos);
    console.log('✅ Filtros inicializados com sucesso!');
});

// ============================================================
// FUNÇÃO GLOBAL PARA COMPRAR PRODUTO - CORRIGIDA
// ============================================================
function comprarProduto(identificadorProduto) {
    // Verifica se o usuário está logado de 3 formas diferentes
    const token = localStorage.getItem("token") || localStorage.getItem("usuario_logado");
    
    // Verifica se existe o botão de logout (sinal que está logado)
    const logoutBtn = document.getElementById('logoutBtn');
    
    // Verifica se existe um elemento com dados do usuário
    const userMenu = document.querySelector('.user-menu');
    
    // Verifica se há um cookie de sessão (via Django)
    const hasSession = document.cookie.includes('sessionid') || document.cookie.includes('csrftoken');
    
    // Se tiver token OU botão logout OU menu de usuário, está logado
    const isLoggedIn = token || logoutBtn || userMenu || hasSession;
    
    console.log("🔍 Status do login:", {
        token: !!token,
        logoutBtn: !!logoutBtn,
        userMenu: !!userMenu,
        hasSession: hasSession,
        isLoggedIn: isLoggedIn
    });

    if (!isLoggedIn) {
        if (typeof mostrarStatusModal === "function") {
            mostrarStatusModal(false, "🔒 Você precisa estar logado para comprar!\n\nFaça login e tente novamente.");
        } else {
            alert("Você precisa estar logado para comprar!");
        }
        return;
    }

    let mensagemProduto = "Produto";
    if (typeof identificadorProduto === "string" && identificadorProduto.trim() !== "") {
        mensagemProduto = "Produto \"" + identificadorProduto + "\"";
    } else if (typeof identificadorProduto === "number") {
        mensagemProduto = "Produto #" + identificadorProduto;
    }

    if (typeof mostrarStatusModal === "function") {
        mostrarStatusModal(
            true,
            "✅ " + mensagemProduto + " adicionado ao seu carrinho com sucesso!\n\nFinalize sua compra no carrinho."
        );
    } else {
        alert(mensagemProduto + " adicionado ao seu carrinho com sucesso!");
    }
}