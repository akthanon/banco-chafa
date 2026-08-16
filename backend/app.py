from flask import Flask, request, jsonify
from flask_cors import CORS
from database import get_db_connection
from models import User, Account, Transaction, Purchase
import config
import json

app = Flask(__name__)
CORS(app)

# ============ UTILIDADES ============
def get_user_by_username(username):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, username, password_hash FROM users WHERE username = %s", (username,))
    user = cur.fetchone()
    cur.close()
    conn.close()
    if user:
        return {'id': user[0], 'username': user[1], 'password_hash': user[2]}
    return None

def get_account_by_user(user_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, user_id, account_number, balance FROM accounts WHERE user_id = %s", (user_id,))
    account = cur.fetchone()
    cur.close()
    conn.close()
    if account:
        return {'id': account[0], 'user_id': account[1], 'account_number': account[2], 'balance': float(account[3])}
    return None

# ============ RUTAS PÚBLICAS ============
@app.route('/')
def home():
    return jsonify({'message': 'Banco API - Bienvenido', 'status': 'online'})

@app.route('/api/login', methods=['POST'])
def login():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    
    user = get_user_by_username(username)
    if not user:
        return jsonify({'error': 'Usuario no encontrado'}), 404
    
    # En producción usar hash, aquí comparación simple
    if user['password_hash'] != password:
        return jsonify({'error': 'Contraseña incorrecta'}), 401
    
    account = get_account_by_user(user['id'])
    return jsonify({
        'success': True,
        'user': {
            'id': user['id'],
            'username': user['username']
        },
        'account': account
    })

# ============ RUTAS DE CUENTAS ============
@app.route('/api/accounts/<int:account_id>', methods=['GET'])
def get_account(account_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("SELECT id, user_id, account_number, balance FROM accounts WHERE id = %s", (account_id,))
    account = cur.fetchone()
    cur.close()
    conn.close()
    
    if not account:
        return jsonify({'error': 'Cuenta no encontrada'}), 404
    
    return jsonify({
        'id': account[0],
        'user_id': account[1],
        'account_number': account[2],
        'balance': float(account[3])
    })

@app.route('/api/accounts/transfer', methods=['POST'])
def transfer():
    data = request.get_json()
    from_account_id = data.get('from_account_id')
    to_account_number = data.get('to_account_number')
    amount = data.get('amount')
    
    if not all([from_account_id, to_account_number, amount]):
        return jsonify({'error': 'Faltan datos'}), 400
    
    amount = float(amount)
    if amount <= 0:
        return jsonify({'error': 'El monto debe ser mayor a 0'}), 400
    
    conn = get_db_connection()
    cur = conn.cursor()
    
    try:
        # Verificar cuenta origen
        cur.execute("SELECT id, balance FROM accounts WHERE id = %s", (from_account_id,))
        from_account = cur.fetchone()
        if not from_account:
            return jsonify({'error': 'Cuenta origen no encontrada'}), 404
        
        if float(from_account[1]) < amount:
            return jsonify({'error': 'Saldo insuficiente'}), 400
        
        # Verificar cuenta destino
        cur.execute("SELECT id FROM accounts WHERE account_number = %s", (to_account_number,))
        to_account = cur.fetchone()
        if not to_account:
            return jsonify({'error': 'Cuenta destino no encontrada'}), 404
        
        # Realizar transferencia
        cur.execute("UPDATE accounts SET balance = balance - %s WHERE id = %s", (amount, from_account_id))
        cur.execute("UPDATE accounts SET balance = balance + %s WHERE id = %s", (amount, to_account[0]))
        
        # Registrar transacción
        cur.execute("""
            INSERT INTO transactions (from_account_id, to_account_id, amount, type)
            VALUES (%s, %s, %s, 'transfer')
        """, (from_account_id, to_account[0], amount))
        
        conn.commit()
        
        # Obtener nuevo saldo
        cur.execute("SELECT balance FROM accounts WHERE id = %s", (from_account_id,))
        new_balance = cur.fetchone()[0]
        
        return jsonify({
            'success': True,
            'message': 'Transferencia realizada con éxito',
            'new_balance': float(new_balance)
        })
        
    except Exception as e:
        conn.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        cur.close()
        conn.close()

# ============ RUTAS DE TRANSACCIONES ============
@app.route('/api/transactions/<int:account_id>', methods=['GET'])
def get_transactions(account_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, from_account_id, to_account_id, amount, timestamp, type
        FROM transactions 
        WHERE from_account_id = %s OR to_account_id = %s
        ORDER BY timestamp DESC
        LIMIT 50
    """, (account_id, account_id))
    transactions = cur.fetchall()
    cur.close()
    conn.close()
    
    result = []
    for t in transactions:
        result.append({
            'id': t[0],
            'from_account_id': t[1],
            'to_account_id': t[2],
            'amount': float(t[3]),
            'timestamp': t[4].isoformat(),
            'type': t[5]
        })
    
    return jsonify(result)

# ============ RUTAS DE COMPRAS (API para sistema externo) ============
@app.route('/api/purchases/authorize', methods=['POST'])
def authorize_purchase():
    data = request.get_json()
    account_id = data.get('account_id')
    amount = data.get('amount')
    merchant = data.get('merchant', 'Desconocido')
    reference = data.get('reference')
    
    if not all([account_id, amount, reference]):
        return jsonify({'error': 'Faltan datos: account_id, amount, reference'}), 400
    
    amount = float(amount)
    if amount <= 0:
        return jsonify({'error': 'El monto debe ser mayor a 0'}), 400
    
    conn = get_db_connection()
    cur = conn.cursor()
    
    try:
        # Verificar saldo
        cur.execute("SELECT id, balance FROM accounts WHERE id = %s", (account_id,))
        account = cur.fetchone()
        if not account:
            return jsonify({'error': 'Cuenta no encontrada'}), 404
        
        if float(account[1]) < amount:
            return jsonify({
                'authorized': False,
                'error': 'Saldo insuficiente'
            }), 400
        
        # Crear registro de compra (reserva de fondos sin debitar)
        cur.execute("""
            INSERT INTO purchases (account_id, amount, merchant, status, reference)
            VALUES (%s, %s, %s, 'authorized', %s)
            RETURNING id
        """, (account_id, amount, merchant, reference))
        purchase_id = cur.fetchone()[0]
        
        conn.commit()
        
        return jsonify({
            'authorized': True,
            'purchase_id': purchase_id,
            'reference': reference,
            'message': 'Compra autorizada'
        })
        
    except Exception as e:
        conn.rollback()
        return jsonify({'authorized': False, 'error': str(e)}), 500
    finally:
        cur.close()
        conn.close()

@app.route('/api/purchases/confirm', methods=['POST'])
def confirm_purchase():
    data = request.get_json()
    purchase_id = data.get('purchase_id')
    reference = data.get('reference')
    
    if not purchase_id and not reference:
        return jsonify({'error': 'Se requiere purchase_id o reference'}), 400
    
    conn = get_db_connection()
    cur = conn.cursor()
    
    try:
        # Buscar compra
        if purchase_id:
            cur.execute("SELECT id, account_id, amount, status FROM purchases WHERE id = %s", (purchase_id,))
        else:
            cur.execute("SELECT id, account_id, amount, status FROM purchases WHERE reference = %s", (reference,))
        
        purchase = cur.fetchone()
        if not purchase:
            return jsonify({'error': 'Compra no encontrada'}), 404
        
        if purchase[3] != 'authorized':
            return jsonify({'error': f'Compra en estado {purchase[3]}, no se puede confirmar'}), 400
        
        # Debitar fondos
        cur.execute("UPDATE accounts SET balance = balance - %s WHERE id = %s", (purchase[2], purchase[1]))
        cur.execute("UPDATE purchases SET status = 'confirmed' WHERE id = %s", (purchase[0],))
        
        # Registrar transacción
        cur.execute("""
            INSERT INTO transactions (from_account_id, amount, type, purchase_id)
            VALUES (%s, %s, 'purchase', %s)
        """, (purchase[1], purchase[2], purchase[0]))
        
        conn.commit()
        
        return jsonify({
            'success': True,
            'message': 'Compra confirmada y debitada'
        })
        
    except Exception as e:
        conn.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        cur.close()
        conn.close()

@app.route('/api/purchases/cancel', methods=['POST'])
def cancel_purchase():
    data = request.get_json()
    purchase_id = data.get('purchase_id')
    reference = data.get('reference')
    
    if not purchase_id and not reference:
        return jsonify({'error': 'Se requiere purchase_id o reference'}), 400
    
    conn = get_db_connection()
    cur = conn.cursor()
    
    try:
        # Buscar compra
        if purchase_id:
            cur.execute("SELECT id, status FROM purchases WHERE id = %s", (purchase_id,))
        else:
            cur.execute("SELECT id, status FROM purchases WHERE reference = %s", (reference,))
        
        purchase = cur.fetchone()
        if not purchase:
            return jsonify({'error': 'Compra no encontrada'}), 404
        
        if purchase[1] != 'authorized':
            return jsonify({'error': f'Compra en estado {purchase[1]}, no se puede cancelar'}), 400
        
        # Cancelar (liberar reserva)
        cur.execute("UPDATE purchases SET status = 'cancelled' WHERE id = %s", (purchase[0],))
        conn.commit()
        
        return jsonify({
            'success': True,
            'message': 'Compra cancelada'
        })
        
    except Exception as e:
        conn.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        cur.close()
        conn.close()

@app.route('/api/purchases/account/<int:account_id>', methods=['GET'])
def get_purchases_by_account(account_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT id, amount, merchant, status, reference, created_at
        FROM purchases 
        WHERE account_id = %s
        ORDER BY created_at DESC
    """, (account_id,))
    purchases = cur.fetchall()
    cur.close()
    conn.close()
    
    result = []
    for p in purchases:
        result.append({
            'id': p[0],
            'amount': float(p[1]),
            'merchant': p[2],
            'status': p[3],
            'reference': p[4],
            'created_at': p[5].isoformat()
        })
    
    return jsonify(result)

@app.route('/api/register', methods=['POST'])
def register():
    data = request.get_json()
    username = data.get('username')
    password = data.get('password')
    initial_balance = data.get('initial_balance', 0.0)
    
    # Validaciones
    if not username or not password:
        return jsonify({'error': 'Usuario y contraseña son requeridos'}), 400
    
    if len(username) < 3:
        return jsonify({'error': 'El usuario debe tener al menos 3 caracteres'}), 400
    
    if len(password) < 4:
        return jsonify({'error': 'La contraseña debe tener al menos 4 caracteres'}), 400
    
    try:
        initial_balance = float(initial_balance)
        if initial_balance < 0:
            return jsonify({'error': 'El monto inicial no puede ser negativo'}), 400
    except ValueError:
        return jsonify({'error': 'Monto inicial inválido'}), 400
    
    conn = get_db_connection()
    cur = conn.cursor()
    
    try:
        # Verificar si el usuario ya existe
        cur.execute("SELECT id FROM users WHERE username = %s", (username,))
        if cur.fetchone():
            return jsonify({'error': 'El usuario ya existe'}), 400
        
        # Crear usuario
        cur.execute(
            "INSERT INTO users (username, password_hash) VALUES (%s, %s) RETURNING id",
            (username, password)
        )
        user_id = cur.fetchone()[0]
        
        # Generar número de cuenta automático
        account_number = f"ACC{user_id:03d}"
        
        # Crear cuenta con el monto inicial
        cur.execute(
            "INSERT INTO accounts (user_id, account_number, balance) VALUES (%s, %s, %s) RETURNING id",
            (user_id, account_number, initial_balance)
        )
        account_id = cur.fetchone()[0]
        
        # Registrar transacción de depósito inicial
        if initial_balance > 0:
            cur.execute("""
                INSERT INTO transactions (from_account_id, to_account_id, amount, type)
                VALUES (%s, %s, %s, 'deposit')
            """, (account_id, account_id, initial_balance))
        
        conn.commit()
        
        return jsonify({
            'success': True,
            'message': 'Usuario creado exitosamente',
            'user': {
                'id': user_id,
                'username': username
            },
            'account': {
                'id': account_id,
                'account_number': account_number,
                'balance': initial_balance
            }
        })
        
    except Exception as e:
        conn.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        cur.close()
        conn.close()


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
