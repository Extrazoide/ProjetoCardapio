console.log("VERSÃO 9 — JS OTIMIZADO");

window.addEventListener("DOMContentLoaded", () => {
  console.log("DOM CARREGADO — EVENTOS OK");

  // ============================
  //  FILTRO POR CATEGORIA (Único e Correto)
  // ============================

  const abasCategorias = document.querySelectorAll(".tab-categoria");
  const cardsProdutos = document.querySelectorAll(".card-produto");

  function filtrarPorCategoria(catId) {
    cardsProdutos.forEach(card => {
      const cardCatId = card.dataset.catId;
      card.style.display = (cardCatId === catId ? "grid" : "none");
    });
  }

  function ativarAba(aba) {
    abasCategorias.forEach(a => a.classList.remove("ativa"));
    if (aba) aba.classList.add("ativa");
  }

  // Ativar primeira aba automaticamente
  if (abasCategorias.length > 0 && !document.querySelector(".tab-categoria.ativa")) {
    abasCategorias[0].classList.add("ativa");
  }

  // Aplicar categoria da aba ativa no carregamento
  const abaInicial = document.querySelector(".tab-categoria.ativa");
  if (abaInicial) filtrarPorCategoria(abaInicial.dataset.catId);

  // Evento de clique nas abas
  abasCategorias.forEach(aba => {
    aba.addEventListener("click", () => {
      ativarAba(aba);
      filtrarPorCategoria(aba.dataset.catId);
    });
  });

  // ============================
  //  CARRINHO
  // ============================

  let carrinho = [];

  const carregarCarrinho = () => {
    try { carrinho = JSON.parse(localStorage.getItem("carrinho_cardapio")) || []; }
    catch { carrinho = []; }
  };

  const salvarCarrinho = () =>
    localStorage.setItem("carrinho_cardapio", JSON.stringify(carrinho));

  const formatarMoeda = v => "R$ " + v.toFixed(2).replace(".", ",");

  const atualizarBarra = () => {
    const qtd = carrinho.reduce((s, i) => s + i.qtd, 0);
    const tot = carrinho.reduce((s, i) => s + i.qtd * i.preco, 0);
    document.getElementById("carrinho-qtd").textContent = `${qtd} itens`;
    document.getElementById("carrinho-total").textContent = formatarMoeda(tot);
  };

  const montarCarrinho = () => {
    const lista = document.getElementById("carrinho-itens");
    const totalEl = document.getElementById("carrinho-total-grande");

    lista.innerHTML = "";

    if (carrinho.length === 0) {
      lista.innerHTML = `<p class="carrinho-vazio">Seu carrinho está vazio.</p>`;
      totalEl.textContent = "R$ 0,00";
      return;
    }

    let total = 0;

    carrinho.forEach((item, idx) => {
      const subtotal = item.qtd * item.preco;
      total += subtotal;

      const div = document.createElement("div");
      div.className = "carrinho-item";

      div.innerHTML = `
        <div class="carrinho-item-info">
          <strong>${item.nome}</strong>
          <span>${formatarMoeda(item.preco)}</span>
        </div>
        <div class="carrinho-item-controles">
          <button class="menos">-</button>
          <span class="qtd">${item.qtd}</span>
          <button class="mais">+</button>
          <span class="subtotal">${formatarMoeda(subtotal)}</span>
          <button class="remover">x</button>
        </div>
      `;

      div.querySelector(".menos").onclick = () => {
        if (item.qtd > 1) item.qtd--;
        else carrinho.splice(idx, 1);
        salvarCarrinho(); montarCarrinho(); atualizarBarra();
      };

      div.querySelector(".mais").onclick = () => {
        item.qtd++;
        salvarCarrinho(); montarCarrinho(); atualizarBarra();
      };

      div.querySelector(".remover").onclick = () => {
        carrinho.splice(idx, 1);
        salvarCarrinho(); montarCarrinho(); atualizarBarra();
      };

      lista.appendChild(div);
    });

    totalEl.textContent = formatarMoeda(total);
  };

  // MODAL PRODUTO
  let produtoAtual = null;

  function abrirModal(prod) {
    produtoAtual = prod;
    document.getElementById("modal-produto-img").src = prod.imagem;
    document.getElementById("modal-produto-nome").textContent = prod.nome;
    document.getElementById("modal-produto-desc").textContent = prod.descricao || "";
    document.getElementById("modal-produto-preco").textContent = formatarMoeda(prod.preco);
    document.getElementById("modal-qtd").textContent = 1;
    document.getElementById("modal-observacao").value = "";
    document.getElementById("modal-produto").classList.remove("escondido");
  }

  const fecharModal = () =>
    document.getElementById("modal-produto").classList.add("escondido");

  // Abrir modal ao clicar nos produtos
  document.querySelectorAll(".card-produto").forEach(card => {
    card.addEventListener("click", () => {
      const prod = {
        id: Number(card.dataset.prodId),
        nome: card.querySelector(".card-titulo").textContent.trim(),
        preco: Number(card.querySelector(".card-preco").textContent.replace("R$", "").replace(",", ".")),
        imagem: card.querySelector("img").src,
        descricao: card.querySelector(".card-descricao")?.textContent || ""
      };
      abrirModal(prod);
    });
  });

  // Quantidade modal
  const spanQtd = document.getElementById("modal-qtd");
  document.getElementById("modal-qtd-mais").onclick = () =>
    spanQtd.textContent = Number(spanQtd.textContent) + 1;

  document.getElementById("modal-qtd-menos").onclick = () => {
    const q = Number(spanQtd.textContent);
    if (q > 1) spanQtd.textContent = q - 1;
  };

  // Adicionar ao carrinho
  document.getElementById("modal-adicionar").onclick = () => {
    if (!produtoAtual) return;

    const qtd = Number(spanQtd.textContent);
    const obs = document.getElementById("modal-observacao").value.trim();

    const existente = carrinho.find(i => i.id === produtoAtual.id && i.obs === obs);

    if (existente) existente.qtd += qtd;
    else carrinho.push({ ...produtoAtual, qtd, obs });

    salvarCarrinho();
    atualizarBarra();
    fecharModal();
  };

  document.getElementById("modal-fechar").onclick = fecharModal;

  // Abrir carrinho
  document.getElementById("btn-abrir-carrinho").onclick = () => {
    document.getElementById("tela-carrinho").classList.remove("escondido");
    montarCarrinho();
  };

  document.querySelector(".carrinho-botao").onclick = () => {
    document.getElementById("tela-carrinho").classList.remove("escondido");
    montarCarrinho();
  };

  document.getElementById("btn-fechar-carrinho").onclick = () =>
    document.getElementById("tela-carrinho").classList.add("escondido");

  // Checkout
  document.getElementById("btn-finalizar-pedido").onclick = () => {
    if (!carrinho.length) {
      alert("Seu carrinho está vazio.");
      return;
    }
    document.getElementById("modal-checkout").classList.remove("escondido");
  };

  document.getElementById("checkout-fechar").onclick = () =>
    document.getElementById("modal-checkout").classList.add("escondido");

  // Enviar pedido
  const btnConfirmar = document.getElementById("checkout-confirmar");

  if (!btnConfirmar) {
    console.error("❌ Botão checkout-confirmar NÃO encontrado!");
    return;
  }

  btnConfirmar.onclick = async () => {
    console.log("🟢 ENVIANDO PEDIDO...");

    const payload = {
      cliente: document.getElementById("checkout-nome").value.trim(),
      telefone: document.getElementById("checkout-telefone").value.trim(),
      endereco: document.getElementById("checkout-endereco").value.trim(),
      pagamento: document.getElementById("checkout-pagamento").value,
      observacao: document.getElementById("checkout-observacao").value.trim(),
      itens: carrinho.map(i => ({ nome: i.nome, preco: i.preco, qtd: i.qtd, obs: i.obs || "" }))
    };

    if (!payload.cliente || !payload.telefone || !payload.endereco) {
      alert("Preencha nome, telefone e endereço.");
      return;
    }

    try {
      const resp = await fetch("/api/pedido/novo", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });

      const dados = await resp.json();

      if (resp.ok && dados.ok) {
        alert("Pedido enviado!");
        localStorage.removeItem("carrinho_cardapio");
        window.location.href = "/";
      } else {
        alert("Erro: " + (dados.erro || "Falha desconhecida"));
      }

    } catch (erro) {
      console.error("❌ ERRO AO ENVIAR:", erro);
      alert("Erro ao enviar pedido!");
    }
  };

  carregarCarrinho();
  atualizarBarra();
});
