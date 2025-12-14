const lista = document.getElementById("lista");
let dragItem = null;

document.querySelectorAll(".item-categoria").forEach(item => {

    item.addEventListener("dragstart", () => {
        dragItem = item;
        item.classList.add("dragging");
    });

    item.addEventListener("dragend", () => {
        dragItem = null;
        item.classList.remove("dragging");
    });

    item.addEventListener("dragover", (e) => {
        e.preventDefault();
        const bounding = item.getBoundingClientRect();
        const offset = e.clientY - bounding.top;

        if (offset > bounding.height / 2) {
            item.classList.add("drag-over");
            item.after(dragItem);
        } else {
            item.classList.add("drag-over");
            item.before(dragItem);
        }
    });

    item.addEventListener("dragleave", () => {
        item.classList.remove("drag-over");
    });
});

// SALVAR ORDEM
document.getElementById("btn-salvar").onclick = async () => {
    const ordem = [...document.querySelectorAll(".item-categoria")]
        .map(el => el.dataset.id);

    const resp = await fetch("/admin/categorias/ordenar/salvar", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ordem })
    });

    const data = await resp.json();

    if (data.ok) {
        alert("Ordem salva com sucesso!");
        location.reload();
    }
};
