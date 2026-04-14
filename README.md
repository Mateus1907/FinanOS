# FinanceOS — Sistema de Gestão Financeira

Sistema web de gestão financeira pessoal construído com Python (Flask) e SQLite.

## ✨ Funcionalidades

- **Dashboard** com KPIs e gráficos em tempo real
- **Cadastro de transações** (receitas e despesas)
- **Categorização automática** por palavras-chave na descrição
- **Filtros** por mês, tipo e categoria
- **Relatórios** com tendência dos últimos 6 meses
- **Exportação CSV** (todas as transações)
- **Exportação PDF** (relatório do período com impressão)
- Dados demo pré-carregados para demonstração

## 🚀 Como rodar

### Pré-requisitos
- Python 3.8+
- pip

### Instalação

```bash
cd financeapp
pip install -r requirements.txt
python app.py
```

Acesse: **http://localhost:5000**

## 📁 Estrutura

```
financeapp/
├── app.py              # Backend Flask (API REST)
├── finance.db          # Banco SQLite (criado automaticamente)
├── requirements.txt
└── templates/
    └── index.html      # Frontend completo (HTML/CSS/JS)
```

## 🔌 API REST

| Método | Rota | Descrição |
|--------|------|-----------|
| GET | /api/transactions | Listar transações (filtros: month, year, type, category) |
| POST | /api/transactions | Criar transação |
| PUT | /api/transactions/:id | Atualizar transação |
| DELETE | /api/transactions/:id | Excluir transação |
| GET | /api/summary | KPIs e gráficos do período |
| GET | /api/categories | Listar categorias |
| GET | /api/export/csv | Download CSV |

## 🏗️ Evolução SaaS

Base pronta para escalar:
- Adicionar autenticação (Flask-Login / JWT)
- Multi-tenant com campo `user_id`
- Migrar SQLite → PostgreSQL
- Deploy no Railway/Render/Heroku
- Planos Premium com features extras

## 📦 Categorias automáticas

Alimentação, Transporte, Saúde, Moradia, Educação, Lazer, Vestuário, Salário, Freelance, Investimento, Outros
