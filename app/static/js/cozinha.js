console.log("Painel Admin • JS carregado com WhatsApp automático");

let ultimoMapaPedidos = {}; // Para detectar pedidos novos

/* ======================================================
   FUNÇÕES AUXILIARES
====================================================== */
function formatarValor(v) {
  const num = Number(v) || 0;
  return "R$ " + num.toFixed(2).replace(".", ",");
}

function criarPillStatus(status) {
  const span = document.createElement("span");
  span.classList.add("status-pill");

  const s = (status || "").toLowerCase();

  if (s === "novo") {
    span.classList.add("status-novo-pill");
    span.textContent = "Novo";
  } else if (s === "em preparo") {
    span.classList.add("status-preparo-pill");
    span.textContent = "Em preparo";
  } else if (s === "saiu para entrega") {
    span.classList.add("status-entrega-pill");
    span.textContent = "Saiu p/ entrega";
  } else if (s === "finalizado") {
    span.classList.add("status-finalizado-pill");
    span.textContent = "Finalizado";
  } else {
    span.textContent = status || "—";
  }

  return span;
}

/* ======================================================
   ENVIO AUTOMÁTICO PARA WHATSAPP
====================================================== */
function enviarWhats(telefone, msg) {
  if (!telefone || !msg) return;

  const texto = encodeURIComponent(msg);

  // 🔥 Tentativa REAL do WhatsApp Desktop
  const linkDesktop = `whatsapp://send?phone=55${telefone}&text=${texto}`;

  // 🔥 Backup via navegador caso desktop não responda
  const linkWeb = `https://wa.me/55${telefone}?text=${texto}`;

  console.log("Enviando mensagem WhatsApp...");

  let abriu = false;

  try {
    const win = window.open(linkDesktop);
    abriu = true;
  } catch (err) {
    abriu = false;
  }

  // Se o desktop não abriu, então usa o WhatsApp Web
  if (!abriu) {
    console.log("Falha no Desktop → Usando WhatsApp Web");
    window.open(linkWeb, "_blank");
  }
}

/* ======================================================
   ALTERAR STATUS + WHATSAPP
====================================================== */
async function alterarStatus(pedido, status) {
  try {
    await fetch(`/api/pedido/${pedido.id}/status`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status }),
    });

    // ⛔ NÃO ENVIAR WHATSAPP PARA FINALIZADO
    if (status === "finalizado") {
      console.log("Pedido finalizado — WhatsApp NÃO será enviado.");
      carregarPedidos();
      return;
    }

    // Mensagens permitidas
    const mensagens = {
      "em preparo": `Olá! Seu pedido #${pedido.id} está sendo preparado com carinho 💚`,
      "saiu para entrega": `Seu pedido #${pedido.id} saiu para entrega! 🛵💨`
    };

    if (mensagens[status]) {
      enviarWhats(pedido.telefone, mensagens[status]);
    }

    carregarPedidos();

  } catch (e) {
    console.error("Erro ao alterar status:", e);
  }
}

/* ======================================================
   MONTAR CARD DE PEDIDO
====================================================== */
function montarCard(pedido) {
  const card = document.createElement("article");
  card.className = "card-pedido";

  const topo = document.createElement("div");
  topo.className = "card-topo";

  const topoEsq = document.createElement("div");
  topoEsq.className = "card-topo-esq";

  topoEsq.innerHTML = `
    <div class="card-id">#${pedido.id}</div>
    <div class="card-cliente">${pedido.cliente || "Cliente não informado"}</div>
    <div class="card-info-contato">
      ${pedido.telefone || ""} • ${pedido.endereco || ""}
    </div>
  `;

  const topoDir = document.createElement("div");
  topoDir.className = "card-valor";
  topoDir.textContent = formatarValor(pedido.total);

  topo.appendChild(topoEsq);
  topo.appendChild(topoDir);

  const pill = criarPillStatus(pedido.status);

  const blocoItens = document.createElement("div");
  blocoItens.className = "card-itens";

  const h4Itens = document.createElement("h4");
  h4Itens.textContent = "Itens";

  const ul = document.createElement("ul");
  ul.className = "lista-itens";

  (pedido.itens || []).forEach(i => {
    const li = document.createElement("li");
    li.textContent = `${i.qtd}x ${i.produto} — ${formatarValor(i.subtotal)}`;
    ul.appendChild(li);
  });

  blocoItens.appendChild(h4Itens);
  blocoItens.appendChild(ul);

  const blocoExtra = document.createElement("div");
  blocoExtra.className = "card-extra";

  const pag = document.createElement("span");
  pag.className = "pagamento-pill";
  pag.textContent = pedido.pagamento ? `Pagamento: ${pedido.pagamento}` : "Pagamento não informado";
  blocoExtra.appendChild(pag);

  if (pedido.observacao) {
    const obs = document.createElement("div");
    obs.className = "obs-text";
    obs.textContent = `Obs: ${pedido.observacao}`;
    blocoExtra.appendChild(obs);
  }

  const rodape = document.createElement("div");
  rodape.className = "card-footer";

  const botoes = [
    { txt: "Novo", st: "novo" },
    { txt: "Em preparo", st: "em preparo" },
    { txt: "Saiu p/ entrega", st: "saiu para entrega" },
    { txt: "Finalizado", st: "finalizado" },
  ];

  botoes.forEach(btn => {
    const el = document.createElement("button");
    el.className = "btn-status";
    el.textContent = btn.txt;
    el.addEventListener("click", () => alterarStatus(pedido, btn.st));
    rodape.appendChild(el);
  });

  card.appendChild(topo);
  card.appendChild(pill);
  card.appendChild(blocoItens);
  card.appendChild(blocoExtra);
  card.appendChild(rodape);

  return card;
}

/* ======================================================
   CARREGAR LISTA DE PEDIDOS
====================================================== */
async function carregarPedidos() {
  const statusCon = document.getElementById("status-conexao");

  try {
    const mapaAnterior = { ...ultimoMapaPedidos };
    const resp = await fetch("/api/pedidos", { cache: "no-store" });

    if (!resp.ok) {
      statusCon.textContent = "Offline";
      statusCon.className = "status-dot status-erro";
      return;
    }

    const pedidos = await resp.json();

    statusCon.textContent = "Online";
    statusCon.className = "status-dot status-ok";

    const colNovo = document.getElementById("lista-novo");
    const colPrep = document.getElementById("lista-preparo");
    const colEnt = document.getElementById("lista-entrega");
    const colFin = document.getElementById("lista-finalizado");

    colNovo.innerHTML = "";
    colPrep.innerHTML = "";
    colEnt.innerHTML = "";
    colFin.innerHTML = "";

    const novoMapa = {};

    // 🔥 Contadores
    let countNovo = 0;
    let countPreparo = 0;
    let countEntrega = 0;
    let countFinalizado = 0;

    pedidos.forEach(p => {
      novoMapa[p.id] = p.status;

      const card = montarCard(p);
      const st = (p.status || "").toLowerCase();

      if (st === "novo") {
        colNovo.appendChild(card);
        countNovo++;
      } else if (st === "em preparo") {
        colPrep.appendChild(card);
        countPreparo++;
      } else if (st === "saiu para entrega") {
        colEnt.appendChild(card);
        countEntrega++;
      } else if (st === "finalizado") {
        colFin.appendChild(card);
        countFinalizado++;
      }
    });

    // 🔥 Atualiza badges
    document.getElementById("badge-novo").textContent = countNovo;
    document.getElementById("badge-preparo").textContent = countPreparo;
    document.getElementById("badge-entrega").textContent = countEntrega;
    document.getElementById("badge-finalizado").textContent = countFinalizado;

    // 🔔 DETECTAR NOVO PEDIDO (som)
    let tocouSom = false;

    pedidos.forEach(p => {
      const id = String(p.id);
      const status = (p.status || "").toLowerCase();

      // 🔔 Pedido é novo se:
      // - status é "novo"
      // - NÃO existia no mapa anterior
      if (status === "novo" && !mapaAnterior[id]) {
        tocouSom = true;
      }
    });


    // Atualiza o mapa APÓS verificar
    ultimoMapaPedidos = {};
    pedidos.forEach(p => {
      ultimoMapaPedidos[String(p.id)] = p.status;
    });

    // Toca som somente se chegou pedido novo
    if (tocouSom) {
      tocarSomNovoPedido();
    }


  } catch (e) {
    console.error("Erro ao carregar pedidos:", e);
    statusCon.textContent = "Offline";
    statusCon.className = "status-dot status-erro";
  }
}

/* ======================================================
   SOM DE PEDIDO NOVO
====================================================== */
function tocarSomNovoPedido() {
  const audio = document.getElementById("som-novo-pedido");
  if (!audio) return;

  audio.currentTime = 0;
  audio.play().catch(() => {});
}

/* ======================================================
   RELÓGIO
====================================================== */
function iniciarRelogio() {
  const el = document.getElementById("clock");
  const atualizar = () => {
    const d = new Date();
    el.textContent =
      `${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}:${String(d.getSeconds()).padStart(2, "0")}`;
  };

  atualizar();
  setInterval(atualizar, 1000);
}

/* ======================================================
   INICIALIZAÇÃO
====================================================== */
window.addEventListener("DOMContentLoaded", () => {
  iniciarRelogio();

  // 🔓 Desbloqueia áudio no primeiro clique do usuário
  document.body.addEventListener("click", () => {
    const audio = document.getElementById("som-novo-pedido");
    if (audio) {
      audio.play().then(() => {
        audio.pause();
        audio.currentTime = 0;
        console.log("🔊 Áudio desbloqueado");
      }).catch(() => {});
    }
  }, { once: true });
  iniciarRelogio();
  carregarPedidos();
  setInterval(carregarPedidos, 4000);
});

