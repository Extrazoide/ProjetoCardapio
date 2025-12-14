console.log("Painel PRO — filtro + busca carregado!");

const campoBusca = document.getElementById("campoBusca");
const filtroCategoria = document.getElementById("filtroCategoria");
const cards = document.querySelectorAll(".card");

function aplicarFiltros() {
  const texto = campoBusca.value.toLowerCase();
  const categoria = filtroCategoria.value.toLowerCase();

  cards.forEach(card => {
    const nome = card.querySelector("strong").textContent.toLowerCase();
    const desc = card.querySelector(".desc").textContent.toLowerCase();
    const cat = card.querySelector(".categoria").textContent.toLowerCase();

    const matchTexto =
      nome.includes(texto) ||
      desc.includes(texto) ||
      cat.includes(texto);

    const matchCategoria =
      categoria === "" || cat.includes(categoria);

    card.style.display = (matchTexto && matchCategoria)
      ? "flex"
      : "none";
  });
}

campoBusca.addEventListener("input", aplicarFiltros);
filtroCategoria.addEventListener("change", aplicarFiltros);
