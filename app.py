import sqlite3
import json
import csv
import io
import os
from datetime import datetime, timedelta
from flask import Flask, request, jsonify, send_file, render_template_string, render_template
from collections import defaultdict

app = Flask(__name__)
DB_PATH = os.path.join(os.path.dirname(__file__), 'finance.db')

CATEGORY_KEYWORDS = {
    'Alimentação': ['restaurante', 'lanche', 'mercado', 'supermercado', 'padaria', 'pizza', 'delivery', 'ifood', 'uber eats', 'refeição', 'almoço', 'jantar', 'café'],
    'Transporte': ['uber', '99', 'combustível', 'gasolina', 'ônibus', 'metrô', 'táxi', 'estacionamento', 'pedágio', 'manutenção auto'],
    'Saúde': ['farmácia', 'médico', 'hospital', 'consulta', 'plano de saúde', 'exame', 'dentista', 'academia', 'remédio'],
    'Moradia': ['aluguel', 'condomínio', 'água', 'luz', 'energia', 'internet', 'telefone', 'gás', 'iptu', 'reforma'],
    'Educação': ['escola', 'faculdade', 'curso', 'livro', 'mensalidade', 'material', 'idioma', 'treinamento'],
    'Lazer': ['cinema', 'teatro', 'show', 'viagem', 'hotel', 'streaming', 'netflix', 'spotify', 'jogo', 'clube'],
    'Vestuário': ['roupa', 'calçado', 'tênis', 'camisa', 'calça', 'vestido', 'loja'],
    'Salário': ['salário', 'pagamento', 'ordenado', 'holerite', 'vencimento'],
    'Freelance': ['freelance', 'projeto', 'consultoria', 'serviço prestado', 'honorário'],
    'Investimento': ['dividendo', 'rendimento', 'juros', 'cdb', 'ações', 'fundo'],
}

def auto_categorize(description):
    desc_lower = description.lower()
    for category, keywords in CATEGORY_KEYWORDS.items():
        for kw in keywords:
            if kw in desc_lower:
                return category
    return 'Outros'

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    conn.executescript('''
        CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            description TEXT NOT NULL,
            amount REAL NOT NULL,
            type TEXT NOT NULL CHECK(type IN ('receita','despesa')),
            category TEXT NOT NULL,
            date TEXT NOT NULL,
            notes TEXT DEFAULT '',
            created_at TEXT DEFAULT (datetime('now'))
        );
        CREATE INDEX IF NOT EXISTS idx_date ON transactions(date);
        CREATE INDEX IF NOT EXISTS idx_type ON transactions(type);
    ''')
    # Seed demo data if empty
    count = conn.execute('SELECT COUNT(*) FROM transactions').fetchone()[0]
    if count == 0:
        seed_data = [
            ('Salário mensal', 5500, 'receita', 'Salário', '2024-01-05'),
            ('Freelance design', 1200, 'receita', 'Freelance', '2024-01-12'),
            ('Supermercado Extra', -380, 'despesa', 'Alimentação', '2024-01-08'),
            ('Aluguel apartamento', -1500, 'despesa', 'Moradia', '2024-01-01'),
            ('Uber', -45, 'despesa', 'Transporte', '2024-01-10'),
            ('Academia Smart Fit', -99, 'despesa', 'Saúde', '2024-01-03'),
            ('Netflix', -39.90, 'despesa', 'Lazer', '2024-01-15'),
            ('Luz CPFL', -210, 'despesa', 'Moradia', '2024-01-18'),
            ('Restaurante Outback', -150, 'despesa', 'Alimentação', '2024-01-20'),
            ('Salário mensal', 5500, 'receita', 'Salário', '2024-02-05'),
            ('Farmácia Drogasil', -85, 'despesa', 'Saúde', '2024-02-07'),
            ('Combustível posto', -200, 'despesa', 'Transporte', '2024-02-12'),
            ('Curso Python', -299, 'despesa', 'Educação', '2024-02-14'),
            ('Dividendos ações', 320, 'receita', 'Investimento', '2024-02-20'),
            ('Supermercado Carrefour', -420, 'despesa', 'Alimentação', '2024-02-22'),
            ('Salário mensal', 5500, 'receita', 'Salário', '2024-03-05'),
            ('Freelance web', 2000, 'receita', 'Freelance', '2024-03-10'),
            ('Internet Vivo', -100, 'despesa', 'Moradia', '2024-03-01'),
            ('Cinema ingresso', -60, 'despesa', 'Lazer', '2024-03-16'),
            ('Roupa Renner', -280, 'despesa', 'Vestuário', '2024-03-22'),
            ('Aluguel apartamento', -1500, 'despesa', 'Moradia', '2024-03-01'),
            ('Supermercado', -350, 'despesa', 'Alimentação', '2024-03-25'),
        ]
        conn.executemany(
            'INSERT INTO transactions (description,amount,type,category,date) VALUES (?,?,?,?,?)',
            seed_data
        )
        conn.commit()
    conn.close()

# ─── Routes ───────────────────────────────────────────────────────────────────

@app.route("/", methods=["GET"])
def index():
    return render_template("index.html")

@app.route('/api/transactions', methods=['GET'])
def get_transactions():
    conn = get_db()
    month = request.args.get('month')
    year = request.args.get('year')
    type_filter = request.args.get('type')
    category = request.args.get('category')
    
    query = 'SELECT * FROM transactions WHERE 1=1'
    params = []
    if month and year:
        query += ' AND strftime("%m", date) = ? AND strftime("%Y", date) = ?'
        params += [month.zfill(2), year]
    if type_filter:
        query += ' AND type = ?'
        params.append(type_filter)
    if category and category != 'Todas':
        query += ' AND category = ?'
        params.append(category)
    query += ' ORDER BY date DESC, id DESC'
    
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])

@app.route('/api/transactions', methods=['POST'])
def add_transaction():
    data = request.json
    description = data.get('description', '').strip()
    amount = float(data.get('amount', 0))
    tx_type = data.get('type')
    category = data.get('category') or auto_categorize(description)
    date = data.get('date', datetime.now().strftime('%Y-%m-%d'))
    notes = data.get('notes', '')
    
    if not description or amount <= 0 or tx_type not in ('receita', 'despesa'):
        return jsonify({'error': 'Dados inválidos'}), 400
    
    conn = get_db()
    cur = conn.execute(
        'INSERT INTO transactions (description,amount,type,category,date,notes) VALUES (?,?,?,?,?,?)',
        (description, amount, tx_type, category, date, notes)
    )
    conn.commit()
    row = conn.execute('SELECT * FROM transactions WHERE id=?', (cur.lastrowid,)).fetchone()
    conn.close()
    return jsonify(dict(row)), 201

@app.route('/api/transactions/<int:tx_id>', methods=['DELETE'])
def delete_transaction(tx_id):
    conn = get_db()
    conn.execute('DELETE FROM transactions WHERE id=?', (tx_id,))
    conn.commit()
    conn.close()
    return jsonify({'deleted': tx_id})

@app.route('/api/transactions/<int:tx_id>', methods=['PUT'])
def update_transaction(tx_id):
    data = request.json
    conn = get_db()
    conn.execute('''UPDATE transactions SET description=?,amount=?,type=?,category=?,date=?,notes=?
                    WHERE id=?''',
        (data['description'], float(data['amount']), data['type'],
         data['category'], data['date'], data.get('notes',''), tx_id))
    conn.commit()
    row = conn.execute('SELECT * FROM transactions WHERE id=?', (tx_id,)).fetchone()
    conn.close()
    return jsonify(dict(row))

@app.route('/api/summary')
def summary():
    conn = get_db()
    month = request.args.get('month', datetime.now().strftime('%m'))
    year = request.args.get('year', datetime.now().strftime('%Y'))
    
    rows = conn.execute('''SELECT type, SUM(amount) as total FROM transactions
        WHERE strftime("%m",date)=? AND strftime("%Y",date)=?
        GROUP BY type''', (month.zfill(2), year)).fetchall()
    
    receita = next((r['total'] for r in rows if r['type']=='receita'), 0)
    despesa = next((r['total'] for r in rows if r['type']=='despesa'), 0)
    
    # Category breakdown
    cats = conn.execute('''SELECT category, SUM(amount) as total FROM transactions
        WHERE type='despesa' AND strftime("%m",date)=? AND strftime("%Y",date)=?
        GROUP BY category ORDER BY total DESC''', (month.zfill(2), year)).fetchall()
    
    # Monthly trend (last 6 months)
    trend = []
    for i in range(5, -1, -1):
        d = datetime.now().replace(day=1) - timedelta(days=i*30)
        m, y = d.strftime('%m'), d.strftime('%Y')
        r = conn.execute('''SELECT
            SUM(CASE WHEN type='receita' THEN amount ELSE 0 END) as receita,
            SUM(CASE WHEN type='despesa' THEN amount ELSE 0 END) as despesa
            FROM transactions WHERE strftime("%m",date)=? AND strftime("%Y",date)=?
        ''', (m, y)).fetchone()
        trend.append({'month': d.strftime('%b/%y'), 'receita': r['receita'] or 0, 'despesa': r['despesa'] or 0})
    
    conn.close()
    return jsonify({
        'receita': receita,
        'despesa': despesa,
        'saldo': receita - despesa,
        'economia_pct': round((receita - despesa) / receita * 100, 1) if receita > 0 else 0,
        'categorias': [dict(c) for c in cats],
        'trend': trend
    })

@app.route('/api/export/csv')
def export_csv():
    conn = get_db()
    rows = conn.execute('SELECT * FROM transactions ORDER BY date DESC').fetchall()
    conn.close()
    
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(['ID', 'Descrição', 'Valor', 'Tipo', 'Categoria', 'Data', 'Notas', 'Criado em'])
    for r in rows:
        writer.writerow([r['id'], r['description'], r['amount'], r['type'],
                        r['category'], r['date'], r['notes'], r['created_at']])
    
    output.seek(0)
    return send_file(
        io.BytesIO(output.getvalue().encode('utf-8-sig')),
        mimetype='text/csv',
        as_attachment=True,
        download_name=f'transacoes_{datetime.now().strftime("%Y%m%d")}.csv'
    )

@app.route('/api/categories')
def get_categories():
    return jsonify(sorted(CATEGORY_KEYWORDS.keys()) + ['Outros'])

if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)
