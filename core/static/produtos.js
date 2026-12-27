document.addEventListener("DOMContentLoaded", function() {

    // ========== SINCRONIZA ESTOQUE COM O BACKEND ==========
    async function sincronizarEstoqueDoBackend() {
        try {
            const response = await fetch('/api/products/');
            if (!response.ok) return;

            const produtosBackend = await response.json();

            // Cria mapa: nome -> estoque
            const mapaEstoque = {};
            produtosBackend.forEach(p => {
                mapaEstoque[p.id] = p.stock_quantity;
            });

            // Atualiza cada card no HTML
            document.querySelectorAll('.product-card').forEach(card => {
                const btnComprar = card.querySelector('.btn-comprar');
                if (!btnComprar) return;

                const produtoId = parseInt(btnComprar.dataset.id, 10);

                if (mapaEstoque.hasOwnProperty(produtoId)) {
                    const estoqueReal = mapaEstoque[produtoId];
                    btnComprar.dataset.estoque = estoqueReal;
                    card.dataset.estoque = estoqueReal;
                }
            });

            // Reaplica bloqueios e filtros
            aplicarBloqueiosIniciais();
            filtrarProdutos();

        } catch (error) {
            console.error('Erro ao sincronizar estoque:', error);
            // Fallback: usa data-estoque do HTML
            aplicarBloqueiosIniciais();
        }
    }
    // =====================================================

    function filtrarProdutos() {
        const produtos = document.querySelectorAll('.product-card');
        const catRacao = document.getElementById('catRacao');
        const catBrinquedos = document.getElementById('catBrinquedos');
        const catAcessorios = document.getElementById('catAcessorios');
        const catSaude = document.getElementById('catSaude');
        const catTodos = document.getElementById('catTodos');
        const rangePreco = document.getElementById('rangePreco');
        const animalSelecionado = document.querySelector('input[name="radioAnimal"]:checked')?.id || 'animalTodos';

        let visibleCount = 0;
        const categoriasSelecionadas = [];

        if (catRacao && catRacao.checked) categoriasSelecionadas.push('Rações');
        if (catBrinquedos && catBrinquedos.checked) categoriasSelecionadas.push('Brinquedos');
        if (catAcessorios && catAcessorios.checked) categoriasSelecionadas.push('Acessórios');
        if (catSaude && catSaude.checked) categoriasSelecionadas.push('Farmácia / Higiene');

        const rawMax = rangePreco ? parseFloat(rangePreco.value) : 300;
        const precoMax = Number.isNaN(rawMax) ? 300 : rawMax;

        const mostrarTodasCategorias =
            (catTodos && catTodos.checked) || categoriasSelecionadas.length === 0;

        produtos.forEach(produto => {
            const categoria = produto.querySelector('.product-category')?.textContent?.trim() || '';
            const especie = (produto.dataset.especie || 'todos').toLowerCase();
            const preco = extrairPreco(produto);

            // Pega estoque do botão (mais confiável) ou do card
            const btnComprar = produto.querySelector('.btn-comprar');
            const estoque = parseInt(
                btnComprar?.dataset.estoque ?? produto.dataset.estoque ?? '0',
                10
            );
            const semEstoque = Number.isNaN(estoque) || estoque <= 0;

            aplicarBloqueioEstoque(produto, semEstoque);

            const matchCategoria =
                mostrarTodasCategorias ||
                categoriasSelecionadas.some(cat => categoria.includes(cat));

            const matchEspecie =
                animalSelecionado === 'animalTodos' ||
                (animalSelecionado === 'animalCaes' && (especie === 'caes' || especie === 'todos')) ||
                (animalSelecionado === 'animalGatos' && (especie === 'gatos' || especie === 'todos'));

            const matchPreco = preco <= precoMax;

            const col = produto.closest('.col');
            if (col) {
                if (matchCategoria && matchEspecie && matchPreco) {
                    col.style.display = '';
                    if (!semEstoque) visibleCount++;
                } else {
                    col.style.display = 'none';
                }
            }
        });

        atualizarContador(visibleCount);
    }

    function aplicarBloqueioEstoque(produto, semEstoque) {
        if (!produto) return;

        if (semEstoque) {
            produto.classList.add('produto-bloqueado');
            produto.dataset.bloqueado = 'true';

            const status = produto.querySelector('.estoque-status');
            if (status) status.hidden = false;

            const botoes = produto.querySelectorAll('.btn-comprar, button[onclick*="comprarProduto"]');
            botoes.forEach(btn => {
                if (!btn.disabled) {
                    btn.disabled = true;
                    btn.dataset.textoOriginal = btn.innerHTML;
                    btn.innerHTML = '<i class="bi bi-x-circle"></i> Sem Estoque';
                    btn.classList.add('btn-disabled');
                }
            });
        } else {
            produto.classList.remove('produto-bloqueado');
            produto.dataset.bloqueado = 'false';

            const status = produto.querySelector('.estoque-status');
            if (status) status.hidden = true;

            const botoes = produto.querySelectorAll('.btn-comprar, button[onclick*="comprarProduto"]');
            botoes.forEach(btn => {
                btn.disabled = false;
                if (btn.dataset.textoOriginal) {
                    btn.innerHTML = btn.dataset.textoOriginal;
                    delete btn.dataset.textoOriginal;
                }
                btn.classList.remove('btn-disabled');
            });
        }
    }

    function aplicarBloqueiosIniciais() {
        document.querySelectorAll('.product-card').forEach(produto => {
            const btnComprar = produto.querySelector('.btn-comprar');
            const estoque = parseInt(
                btnComprar?.dataset.estoque ?? produto.dataset.estoque ?? '0',
                10
            );
            const semEstoque = Number.isNaN(estoque) || estoque <= 0;
            aplicarBloqueioEstoque(produto, semEstoque);
        });
    }

    function extrairPreco(produto) {
        if (!produto) return 0;
        const precoTexto = produto.querySelector('.current-price')?.textContent || '0';
        const normalizado = precoTexto.replace(/[^\d,]/g, '').replace(',', '.');
        return parseFloat(normalizado) || 0;
    }

    function atualizarContador(count) {
        const contador = document.querySelector('.bg-white .text-muted');
        if (contador) {
            const bloqueados = document.querySelectorAll('.product-card.produto-bloqueado').length;
            if (bloqueados > 0) {
                contador.textContent = `Exibindo ${count} ${count === 1 ? 'produto' : 'produtos'} disponíveis (${bloqueados} sem estoque)`;
            } else {
                contador.textContent = `Exibindo ${count} ${count === 1 ? 'produto' : 'produtos'} encontrados`;
            }
        }
    }

    const checkboxes = document.querySelectorAll('#catRacao, #catBrinquedos, #catAcessorios, #catSaude, #catTodos');

    checkboxes.forEach(checkbox => {
        checkbox.addEventListener('change', function() {
            if (this.id === 'catTodos') {
                const outros = document.querySelectorAll('#catRacao, #catBrinquedos, #catAcessorios, #catSaude');
                outros.forEach(cb => { cb.checked = this.checked; });
            } else {
                if (!this.checked) {
                    const catTodos = document.getElementById('catTodos');
                    if (catTodos) catTodos.checked = false;
                }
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

    const rangePreco = document.getElementById('rangePreco');
    const rangePrecoValor = document.getElementById('rangePrecoValor');

    function atualizarRangePreco() {
        if (!rangePreco) return;
        if (rangePrecoValor) {
            rangePrecoValor.textContent = `Até R$ ${rangePreco.value}`;
        } else {
            const container = rangePreco.parentElement?.querySelector('.d-flex.text-muted');
            if (container) {
                const spans = container.querySelectorAll('span');
                if (spans.length >= 2) {
                    spans[1].textContent = `Até R$ ${rangePreco.value}`;
                } else {
                    container.innerHTML = `<span>R$ 0</span><span>Até R$ ${rangePreco.value}</span>`;
                }
            }
        }
        filtrarProdutos();
    }

    if (rangePreco) {
        rangePreco.max = 300;
        rangePreco.value = 300;
        rangePreco.addEventListener('input', atualizarRangePreco);
        rangePreco.addEventListener('change', atualizarRangePreco);
        atualizarRangePreco();
    }

    const radioAnimal = document.querySelectorAll('input[name="radioAnimal"]');
    radioAnimal.forEach(radio => {
        radio.addEventListener('change', function() { filtrarProdutos(); });
    });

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

    // ========== INICIALIZAÇÃO ==========
    const totalProdutos = document.querySelectorAll('.product-card').length;
    atualizarContador(totalProdutos);

    // 1. Aplica bloqueio com dados do HTML (rápido)
    aplicarBloqueiosIniciais();

    // 2. Busca estoque atualizado do Admin (assíncrono)
    sincronizarEstoqueDoBackend();
});


// ========== FUNÇÃO COMPRAR PRODUTO ==========
async function comprarProduto(identificadorProduto) {
    // Busca o card do produto
    let produtoCard = null;
    let btnComprar = null;

    if (typeof identificadorProduto === 'number') {
        btnComprar = document.querySelector(`.btn-comprar[data-id="${identificadorProduto}"]`);
    } else if (typeof identificadorProduto === 'string') {
        document.querySelectorAll('.btn-comprar').forEach(btn => {
            const nome = btn.dataset.nome || '';
            if (nome.includes(identificadorProduto)) {
                btnComprar = btn;
            }
        });
    }

    if (btnComprar) {
        produtoCard = btnComprar.closest('.product-card');
    }

    // Verifica estoque no card
    if (btnComprar) {
        const estoque = parseInt(btnComprar.dataset.estoque ?? '0', 10);
        if (Number.isNaN(estoque) || estoque <= 0) {
            const status = produtoCard?.querySelector('.estoque-status');
            if (status) status.hidden = false;
            return;
        }
    }

    // Verifica login
    const token = localStorage.getItem("token") || localStorage.getItem("usuario_logado");
    const logoutBtn = document.getElementById('logoutBtn');
    const userMenu = document.querySelector('.user-menu');
    const hasSession = document.cookie.includes('sessionid') || document.cookie.includes('csrftoken');
    const isLoggedIn = token || logoutBtn || userMenu || hasSession;

    if (!isLoggedIn) {
        if (typeof mostrarStatusModal === "function") {
            mostrarStatusModal(false, "Você precisa estar logado para comprar!\n\nFaça login e tente novamente.");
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
            mensagemProduto + " adicionado ao seu carrinho com sucesso!\n\nFinalize sua compra no carrinho."
        );
    } else {
        alert(mensagemProduto + " adicionado ao seu carrinho com sucesso!");
    }
}
