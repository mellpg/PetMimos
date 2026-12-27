

document.addEventListener("DOMContentLoaded", function() {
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
        
        // Pega o valor do range de preço (preservando 0 corretamente!)
        const rawMax = rangePreco ? parseFloat(rangePreco.value) : 300;
        const precoMax = Number.isNaN(rawMax) ? 300 : rawMax;

        const mostrarTodasCategorias =
            (catTodos && catTodos.checked) || categoriasSelecionadas.length === 0;
        
        produtos.forEach(produto => {
            const categoria = produto.querySelector('.product-category')?.textContent?.trim() || '';
            const especie = (produto.dataset.especie || 'todos').toLowerCase();
            const preco = extrairPreco(produto);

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
                    visibleCount++;
                } else {
                    col.style.display = 'none';
                }
            }
        });
        
        atualizarContador(visibleCount);
    }
    
    // Função para extrair o preço do produto (lida com espaços e milhar)
    function extrairPreco(produto) {
        if (!produto) return 0;
        const precoTexto = produto.querySelector('.current-price')?.textContent || '0';
        const normalizado = precoTexto.replace(/[^\d,]/g, '').replace(',', '.');
        return parseFloat(normalizado) || 0;
    }

    function atualizarContador(count) {
        const contador = document.querySelector('.bg-white .text-muted');
        if (contador) {
            contador.textContent = `Exibindo ${count} ${count === 1 ? 'produto' : 'produtos'} encontrados`;
        }
    }

   
    // ADiciona eventos aos checkboxes
    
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

    
    // Range de preco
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
        radio.addEventListener('change', function() {
            filtrarProdutos();
        });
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

  
    const totalProdutos = document.querySelectorAll('.product-card').length;
    atualizarContador(totalProdutos);
});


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

    if (!isLoggedIn) {
        if (typeof mostrarStatusModal === "function") {
            mostrarStatusModal(false, " Você precisa estar logado para comprar!\n\nFaça login e tente novamente.");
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