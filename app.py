from flask import Flask, render_template, request, jsonify
import sqlite3
import os
from datetime import datetime

app = Flask(__name__)

DATABASE = 'expenses.db'

def init_db():
    """Create the expenses table if it doesn't exist"""
    conn = sqlite3.connect(DATABASE)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            amount REAL NOT NULL,
            category TEXT NOT NULL,
            date TEXT NOT NULL
        )
    ''')
    conn.commit()
    conn.close()

def get_db_connection():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/')
def index():
    """Serve the frontend HTML"""
    return render_template('index.html')

@app.route('/api/expenses', methods=['GET'])
def get_expenses():
    """Return all expenses and total spending"""
    conn = get_db_connection()
    expenses = conn.execute('SELECT * FROM expenses ORDER BY date DESC').fetchall()
    total = conn.execute('SELECT SUM(amount) as total FROM expenses').fetchone()['total'] or 0
    conn.close()
    
    # Convert Row objects to dictionaries
    expenses_list = [dict(expense) for expense in expenses]
    return jsonify({
        'expenses': expenses_list,
        'total': total
    })

@app.route('/api/expenses', methods=['POST'])
def add_expense():
    """Add a new expense"""
    data = request.get_json()
    
    # Validate input
    if not data or not all(k in data for k in ('amount', 'category', 'date')):
        return jsonify({'error': 'Missing required fields'}), 400
    
    try:
        amount = float(data['amount'])
        if amount <= 0:
            return jsonify({'error': 'Amount must be positive'}), 400
    except ValueError:
        return jsonify({'error': 'Invalid amount'}), 400
    
    category = data['category'].strip()
    if not category:
        return jsonify({'error': 'Category cannot be empty'}), 400
    
    date = data['date']
    try:
        datetime.strptime(date, '%Y-%m-%d')
    except ValueError:
        return jsonify({'error': 'Invalid date format (use YYYY-MM-DD)'}), 400
    
    conn = get_db_connection()
    conn.execute(
        'INSERT INTO expenses (amount, category, date) VALUES (?, ?, ?)',
        (amount, category, date)
    )
    conn.commit()
    conn.close()
    
    return jsonify({'message': 'Expense added successfully'}), 201

@app.route('/api/expenses/<int:expense_id>', methods=['DELETE'])
def delete_expense(expense_id):
    """Delete an expense by ID"""
    conn = get_db_connection()
    cursor = conn.execute('DELETE FROM expenses WHERE id = ?', (expense_id,))
    conn.commit()
    deleted = cursor.rowcount > 0
    conn.close()
    
    if deleted:
        return jsonify({'message': 'Expense deleted'})
    else:
        return jsonify({'error': 'Expense not found'}), 404

if __name__ == '__main__':
    init_db()
    app.run(debug=True)