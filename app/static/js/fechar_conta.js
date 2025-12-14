let TOTAL_MESA = 0;
let TOTAL_PAGO_INICIAL = 0;
let TROCO_ACUMULADO = 0;
let mesaId = null;
let sessaoId = null;

/* ===========================
   LEITURA / CÁLCULO CAMPOS
=========================== */
function lerDesconto() {
  const el = document.getElementById("valor-desconto");
  if (!el) return 0;
  const v = parseFloat(String(el.value).replace(",", ".")) || 0;
  return v < 0 ? 0 : v;
}

function calcularCampos() {
  const desconto = lerDesconto();
  const totalFinal = Math.max(TOTAL_MESA - desconto, 0);
  const pago = TOTAL_PAGO_INICIAL;
  const falta = Math.max(totalFinal - pago, 0);
  return { desconto, totalFinal, pago, falta, troco: TROCO_ACUMULADO };
}

function formatBRL(v) {
  const num = Number(isNaN(v) ? 0 : v);
  return "R$ " + num.toFixed(2);
}

/* ===========================
   ATUALIZA RESUMO / KPIs
=========================== */
function atualizarResumo() {
  const { desconto, totalFinal, pago, falta, troco } = calcularCampos();

  const elTotalFinal = document.getElementById("total-final");
  const elPagoInput = document.getElementById("total-pago-input");
  const elFaltaInput = document.getElementById("falta-pagar-input");

  if (elTotalFinal) elTotalFinal.value = totalFinal.toFixed(2);
  if (elPagoInput) elPagoInput.value = pago.toFixed(2);
  if (elFaltaInput) elFaltaInput.value = falta.toFixed(2);

  const kTotal = document.getElementById("kpi-total-mesa");
  const kPago  = document.getElementById("kpi-total-pago");
  const kFalta = document.getElementById("kpi-falta");
  const kTroco = document.getElementById("kpi-troco");

  if (kTotal) kTotal.textContent = formatBRL(TOTAL_MESA);
  if (kPago)  kPago.textContent  = formatBRL(pago);
  if (kFalta) kFalta.textContent = formatBRL(falta);
  if (kTroco) kTroco.textContent = formatBRL(troco);

  if (kFalta) {
    kFalta.classList.remove("ok", "att");
    if (falta <= 0.001) kFalta.classList.add("ok");
    else kFalta.classList.add("att");
  }

  const btnFechar = document.getElementById("btn-fechar-mesa");
  const textoStatus = document.getElementById("status-fechamento-texto");

  if (btnFechar && textoStatus) {
    if (falta <= 0.001) {
      btnFechar.disabled = false;
      textoStatus.textContent = "(tudo pago)";
    } else {
      btnFechar.disabled = true;
      textoStatus.textContent = "(aguardando quitação)";
    }
  }
}

/* ===========================
   PREENCHER RESTANTE
=========================== */
function preencherRestante() {
  const campos = calcularCampos();
  const inputValor = document.getElementById("valor");
  if (!inputValor) return;

  const atual = parseFloat(String(inputValor.value).replace(",", ".")) || 0;
  const restante = Math.max(campos.falta - atual, 0);

  inputValor.value = (atual + restante).toFixed(2);
}

/* ===========================
   REGISTRAR PAGAMENTO (AJAX)
=========================== */
function registrarPagamento() {
  const valorInput = document.getElementById("valor");
  const formaSelect = document.getElementById("forma");
  const infoTroco = document.getElementById("info-troco");

  const valor = parseFloat(String(valorInput.value).replace(",", ".")) || 0;
  const forma = formaSelect.value;

  if (valor <= 0) {
    alert("Informe um valor válido para o pagamento.");
    valorInput.focus();
    return;
  }

  fetch(`/mesa/${mesaId}/pagar`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      sessao_id: sessaoId,
      forma: forma,
      valor: valor,
      desconto: lerDesconto()
    })
  })
    .then(r => r.json())
    .then(res => {
      if (!res.ok) {
        alert(res.erro || "Erro ao lançar pagamento.");
        return;
      }

      if (res.troco && res.troco > 0) {
        infoTroco.style.display = "block";
        infoTroco.textContent = `Troco desta operação: R$ ${res.troco.toFixed(2)}`;
      } else {
        infoTroco.style.display = "none";
      }

      // Recarrega pra atualizar totais e lista
      location.reload();
    })
    .catch(err => {
      console.error(err);
      alert("Erro de comunicação com o servidor.");
    });
}

/* ===========================
   SINCRONIZAR DESCONTO NO SUBMIT
=========================== */
function sincronizarDescontoHidden() {
  const hidden = document.getElementById("desconto-hidden");
  if (!hidden) return;
  const v = lerDesconto();
  hidden.value = v.toFixed(2);
}

/* ===========================
   INICIALIZA
=========================== */
document.addEventListener("DOMContentLoaded", () => {
  const root = document.getElementById("fechar-conta-root");
  if (!root) return;

  mesaId = root.dataset.mesaId;
  sessaoId = root.dataset.sessaoId;
  TOTAL_MESA = parseFloat(root.dataset.totalMesa || "0");
  TOTAL_PAGO_INICIAL = parseFloat(root.dataset.totalPago || "0");
  TROCO_ACUMULADO = parseFloat(root.dataset.trocoTotal || "0");

  const descontoInput = document.getElementById("valor-desconto");
  if (descontoInput) {
    descontoInput.addEventListener("input", () => {
      atualizarResumo();

      // Atualiza desconto gravado na sessão
      fetch(`/mesa/${mesaId}/desconto`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          sessao_id: sessaoId,
          desconto: lerDesconto()
        })
      }).catch(err => console.error("Erro ao salvar desconto:", err));
    });
  }

  atualizarResumo();
});
/* ===========================
   ATALHOS DE TECLADO
=========================== */
document.addEventListener("keydown", (e) => {

  // Ignorar se estiver digitando em textarea
  if (e.target && e.target.tagName === "TEXTAREA") return;

  // F1 → Preencher restante
  if (e.key === "F1") {
    e.preventDefault();
    preencherRestante();
    return;
  }

  // ENTER
  if (e.key === "Enter") {

    // Se foco estiver no campo de valor → registrar pagamento
    const inputValor = document.getElementById("valor");
    if (document.activeElement === inputValor) {
      e.preventDefault();
      registrarPagamento();
      return;
    }

    // Se botão "Fechar mesa" estiver habilitado → fechar
    const btnFechar = document.getElementById("btn-fechar-mesa");
    if (btnFechar && !btnFechar.disabled) {
      e.preventDefault();
      btnFechar.click();
    }
  }
});
/* ===========================
   EXCLUIR PAGAMENTO
=========================== */
function excluirPagamento(pagamentoId) {
  if (!confirm("Deseja realmente excluir este pagamento?")) return;

  fetch(`/mesa/${mesaId}/pagamento/${pagamentoId}/excluir`, {
    method: "POST"
  })
    .then(r => r.json())
    .then(res => {
      if (!res.ok) {
        alert(res.erro || "Erro ao excluir pagamento.");
        return;
      }
      location.reload();
    })
    .catch(err => {
      console.error(err);
      alert("Erro de comunicação.");
    });
}

window.excluirPagamento = excluirPagamento;

// Deixa as funções globais pra funcionar nos onClick/onSubmit do HTML
window.preencherRestante = preencherRestante;
window.registrarPagamento = registrarPagamento;
window.sincronizarDescontoHidden = sincronizarDescontoHidden;
