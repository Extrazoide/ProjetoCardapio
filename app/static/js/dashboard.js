console.log("Dashboard carregado!");

// ======================
// 1. CHAMAR APIs
// ======================

async function getJSON(url) {
    const r = await fetch(url);
    return await r.json();
}

// ======================
// 2. CARDS
// ======================
async function carregarCards() {
    const dados = await getJSON("/api/stats/faturamento");

    document.getElementById("fat-hoje").textContent       = "R$ " + dados.faturamento_hoje.toFixed(2);
    document.getElementById("fat-mes").textContent        = "R$ " + dados.faturamento_mes.toFixed(2);
    document.getElementById("total-pedidos").textContent  = dados.total_pedidos;
    document.getElementById("ticket-medio").textContent   = "R$ " + dados.ticket_medio.toFixed(2);
}

// ======================
// 3. GRÁFICO: HORÁRIOS
// ======================
async function graficoHorarios() {
    const dados = await getJSON("/api/stats/horarios");

    new Chart(document.getElementById("graficoHorarios"), {
        type: "line",
        data: {
            labels: dados.horas,
            datasets: [{
                label: "Pedidos por Hora",
                data: dados.quantidades,
                borderColor: "#3b82f6",
                borderWidth: 3,
                tension: 0.4
            }]
        },
        options: {
            plugins: { legend: { display: false } },
            scales: {
                y: { ticks: { color: "#fff" } },
                x: { ticks: { color: "#fff" } }
            }
        }
    });
}

// ======================
// 4. GRÁFICO: PRODUTOS
// ======================
async function graficoProdutos() {
    const dados = await getJSON("/api/stats/produtos");

    new Chart(document.getElementById("graficoProdutos"), {
        type: "bar",
        data: {
            labels: dados.produtos,
            datasets: [{
                label: "Mais vendidos",
                data: dados.quantidades,
                backgroundColor: "#22c55e"
            }]
        },
        options: {
            plugins: { legend: { display: false } },
            scales: {
                y: { ticks: { color: "#fff" } },
                x: { ticks: { color: "#fff" } }
            }
        }
    });
}

// ===========================
// 5. GRÁFICO: CATEGORIAS
// ===========================
async function graficoCategorias() {
    const dados = await getJSON("/api/stats/categorias");

    new Chart(document.getElementById("graficoCategorias"), {
        type: "pie",
        data: {
            labels: dados.categorias,
            datasets: [{
                data: dados.total,
                backgroundColor: ["#3b82f6", "#22c55e", "#f59e0b", "#ef4444"]
            }]
        }
    });
}

// ===========================
// 6. ÚLTIMOS PEDIDOS
// ===========================
async function ultimosPedidos() {
    const dados = await getJSON("/api/stats/ultimos");

    const div = document.getElementById("lista-ultimos");
    div.innerHTML = "";

    dados.forEach(p => {
        const item = document.createElement("div");
        item.className = "pedido-item";
        item.textContent = `#${p.id} - ${p.cliente} • R$ ${p.total.toFixed(2)}`;
        div.appendChild(item);
    });
}

// ===========================
// INICIAR
// ===========================
async function iniciarDashboard() {
    await carregarCards();
    await graficoHorarios();
    await graficoProdutos();
    await graficoCategorias();
    await ultimosPedidos();
}

iniciarDashboard();
