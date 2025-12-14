// =============================
//  VARIÁVEIS GLOBAIS
// =============================
let carrinho = [];
let produtoSelecionado = null;

// =============================
//  ELEMENTOS DA INTERFACE
// =============================
const barraCarrinho = document.getElementById("barra-carrinho");
const telaCarrinho = document.getElementById("tela-carrinho");
const carrinhoItens = document.getElementById("carrinho-itens");
const totalGrande = document.getElementById("carrinho-total-grande");
const totalBarra = document.getElementById("carrinho-total");
const qtdBarra = document.getElementById("carrinho-qtd");

const modal = document.getElementById("modal-produto");
const modalNome = document.getElementById("modal-produto-nome");
const modalDesc = document.getElementById("modal-produto-desc");
const modalPreco = document.getElementById("modal-produto-preco");
const modalImg = document.getElementById("modal-produto-img");
const modalQtd = document.getElementById("modal-qtd");
const modalObs = document.getElementById("modal-observacao");

// =============================
//  ABRIR MODAL DO PRODUTO
// =============================
document.querySelectorAll(".card-produto").forEach(card => {
    card.addEventListener("click", () => {
        produtoSelecionado = {
            id: card.dataset.id,
            nome: card.dataset.nome,
            preco: parseFloat(card.dataset.preco),
            img: card.dataset.img,
            desc: card.dataset.desc || ""
        };

        modalNome.textContent = produtoSelecionado.nome;
        modalDesc.textContent = produtoSelecionado.desc;
        modalPreco.textContent = "R$ " + produtoSelecionado.preco.toFixed(2);
        modalImg.src = produtoSelecionado.img;

        modalQtd.textContent = 1;
        modalObs.value = "";

        modal.classList.remove("escondido");
    });
});

// =============================
//  FECHAR MODAL
// =============================
document.getElementById("modal-fechar").addEventListener("click", () => {
    modal.classList.add("escondido");
});

// =============================
//  QUANTIDADE
// =============================
document.getElementById("modal-qtd-menos").addEventListener("click", () => {
    let q = parseInt(modalQtd.textContent);
    if (q > 1) modalQtd.textContent = q - 1;
});

document.getElementById("modal-qtd-mais").addEventListener("click", () => {
    let q = parseInt(modalQtd.textContent);
    modalQtd.textContent = q + 1;
});

// =============================
//  ADICIONAR AO CARRINHO
// =============================
document.getElementById("modal-adicionar").addEventListener("click", () => {
    const item = {
        produto_id: produtoSelecionado.id,
        nome: produtoSelecionado.nome,
        preco: produtoSelecionado.preco,
        qtd: parseInt(modalQtd.textContent),
        obs: modalObs.value.trim() || ""
    };

    carrinho.push(item);
    atualizarCarrinho();

    modal.classList.add("escondido");
});

// =============================
//  ATUALIZAR EXIBIÇÃO DO CARRINHO
// =============================
function atualizarCarrinho() {
    let html = "";
    let total = 0;

    carrinho.forEach((item, i) => {
        const subtotal = item.preco * item.qtd;
        total += subtotal;

        html += `
        <div class="item-carrinho">
            <div>
                <strong>${item.qtd}x ${item.nome}</strong><br>
                ${item.obs ? "<em>" + item.obs + "</em>" : ""}
            </div>

            <div class="item-actions">
                <span>R$ ${subtotal.toFixed(2)}</span>
                <button class="btn-remove" data-index="${i}">✕</button>
            </div>
        </div>
        `;
    });

    carrinhoItens.innerHTML = html;

    totalGrande.textContent = "R$ " + total.toFixed(2);
    totalBarra.textContent = "R$ " + total.toFixed(2);
    qtdBarra.textContent = `${carrinho.length} itens`;

    // Remover item
    document.querySelectorAll(".btn-remove").forEach(btn => {
        btn.addEventListener("click", () => {
            carrinho.splice(btn.dataset.index, 1);
            atualizarCarrinho();
        });
    });
}

// =============================
//  ABRIR E FECHAR CARRINHO
// =============================
document.querySelector(".carrinho-botao").addEventListener("click", () => {
    telaCarrinho.classList.remove("escondido");
});

document.getElementById("btn-fechar-carrinho").addEventListener("click", () => {
    telaCarrinho.classList.add("escondido");
});

// =============================
//  ENVIAR PEDIDO PARA A COZINHA
// =============================
document.getElementById("btn-enviar-mesa").addEventListener("click", async () => {
    if (carrinho.length === 0) {
        alert("O pedido está vazio.");
        return;
    }

    const obs_geral = prompt("Observação geral do pedido (opcional):") || "";

    const payload = {
        mesa_id: MESA_ID,
        sessao_id: SESSAO_ID,
        obs_geral: obs_geral,
        itens: carrinho
    };

    const resp = await fetch("/api/pedido/mesa", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
    });

    if (resp.ok) {
        alert("Pedido enviado para a cozinha!");
        window.location.href = `/mesa/${MESA_ID}`;
    } else {
        alert("Erro ao enviar pedido.");
    }
});
