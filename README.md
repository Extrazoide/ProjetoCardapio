🍔 Cardápio Digital + Painel Administrativo (Flask)

Sistema completo para delivery/sanduicheria com:

Cardápio digital estilo iFood / Anota AI

Filtro por categorias com cores personalizadas

Modal de produto + carrinho completo

Checkout com envio de pedido

Painel administrativo: pedidos, produtos, categorias, dashboard

Sons de notificação para novos pedidos

Organização por Blueprints e pastas separadas

📁 Estrutura do Projeto
ProjetoCardapio/
│
├── run.py
├── banco.db
├── requirements.txt
├── README.md
├── venv
│
├── app/
│   ├── __init__.py
│   ├── app.py
│   ├── db.py
│   ├── routes_auth.py
│   ├── routes_public.py
│   ├── routes_admin.py
│   │
│   ├── templates/
│   │   ├── components/
│   │   |   ├── navbar.html
|   |   |
│   │   ├── index.html
│   │   ├── painel.html
│   │   ├── painel_produtos.html
│   │   ├── editar_produto.html
│   │   ├── painel_categorias.html
│   │   ├── admin_mesas.html
│   │   ├── alterar_senha.html
│   │   ├── base.html
│   │   ├── cardapio_mesa.html
│   │   ├── cozinha.html
│   │   ├── dashboard.html
│   │   ├── editar_categoria.html
│   │   ├── fechar_conta.html
│   │   ├── login.html
│   │   ├── mesa.html
│   │   ├── ordenar_categorias.html
│   │   ├── painel_admin.html
│   │   ├── painel_atendente.html
│   │   ├── painel_mesas.html
│   │   ├── painel_usuarios.html
│   │
│   ├── static/
│   |   ├── css/
│   |   │   ├── estilo.css
│   |   │   ├── painel.css
│   |   │   ├── painel_produtos.css
│   |   │   ├── painel_categorias.css
│   |   │   ├── ordenar_categorias.css
│   |   │   ├── dashboard.css
│   |   │   ├── navbar.css
│   |   │   ├── mesa.css
│   |   │   ├── login.css
│   |   │   ├── painel_mesas.css
│   |   │   ├── painel_atendente.css
│   |   │   ├── painel_admin.css
│   |   │   ├── global.css
│   |   │   ├── fechar_conta.css
│   |   │   ├── cozinha.css
│   |   │   ├── cardapio_mesa.css
│   |   │
│   |   ├── js/
│   |   │   ├── carrinho.js
│   |   │   ├── cozinha.js
│   |   │   ├── dashboard.js
│   |   │   ├── fechar_conta.js
│   |   │   ├── ordenar_categorias.js
│   |   │   ├── pedido_mesa.js
│   |   │   ├── produtos_painel.js
│   |   │
│   |   ├── img/
│   |   │   ├── logo.png
│   |   │   ├── capa.png
│   |   │   ├── sem_foto.png
│   |   │   └── imagens de produtos
│   |   │
│   |   ├── sound/
│   |       ├── new_order.mp3
│   |       ├── notify1.mp3
│   |       ├── notify2.mp3
│   |       └── outros arquivos de áudio
│   ├── utils/
│   │   └── auth_helpers.py


🧱 Banco de Dados (SQLite)

Tabelas utilizadas:

categorias → nome, cor, ordem

produtos → nome, preço, descrição, categoria, imagem

pedidos

pedido_itens

A criação do banco ocorre automaticamente em init_db().

🎨 Arquivos CSS — O Que Cada Um Faz
Arquivo	Função
estilo.css	Interface pública do cardápio (cliente)
painel.css	Layout geral do painel administrativo
painel_produtos.css	Tela de gerenciamento de produtos
painel_categorias.css	Tela de categorias (listar, editar, excluir)
ordenar_categorias.css	Tela de arrastar/ordenar categorias
dashboard.css	Dashboard com métricas e gráficos
🧠 Arquivos JS — Lógica do Sistema
Arquivo	Função
carrinho.js	Carrinho completo, modal do produto, checkout
painel.js	Atualização automática de pedidos + sons de nova notificação
dashboard.js	Carrega dados da API e atualiza gráficos
ordenar_categorias.js	Drag & drop das categorias + salvar ordem
produtos_painel.js	Filtro/busca no painel de produtos (opcional)
🔔 Sons de Notificação (/static/sound/)

A pasta sound/ contém arquivos usados no painel quando chegam novos pedidos:

new_order.mp3

notify1.mp3

notify2.mp3

Exemplo de uso no painel:

const audio = new Audio("/static/sound/new_order.mp3");
audio.play();

🖥️ URLs Importantes
Função	URL
Cardápio público	/
Painel admin	/painel
Produtos	/admin/produtos
Categorias	/admin/categorias
Ordenar categorias	/admin/categorias/ordenar
Dashboard	/admin/dashboard
▶️ Como Rodar o Projeto
# Ativar ambiente virtual
venv\Scripts\activate

# Instalar dependências
pip install -r requirements.txt

# Rodar o servidor
python run.py


Depois acesse:

👉 http://127.0.0.1:5000/

📡 API Interna
Criar pedido

POST /api/pedido/novo

Recebe JSON:

{
  "cliente": "João",
  "telefone": "62999999999",
  "endereco": "Rua X",
  "pagamento": "Pix",
  "observacao": "Sem cebola",
  "itens": [
    {"nome": "X-Salada", "preco": 16, "qtd": 2}
  ]
}

Buscar pedidos (painel)

GET /api/pedidos

Atualizar status do pedido

POST /api/pedido/<id>/status

📊 Dashboard — Rotas da API
Rota	Função
/api/stats/faturamento	faturamento hoje / mês / ticket médio
/api/stats/produtos	top 10 produtos mais vendidos
/api/stats/horarios	pedidos por hora
/api/stats/ultimos	últimos 10 pedidos
✔️ Status Atual do Projeto

 Cardápio funcional

 Carrinho e modal

 API de pedidos

 Painel admin completo

 Produtos (criar, editar, excluir)

 Categorias (criar, editar, excluir, ordenar)

 Dashboard com estatísticas

 Sons de novo pedido

 README completo (este arquivo 😊)