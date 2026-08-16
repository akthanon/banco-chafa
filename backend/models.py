# Modelos de datos para la aplicación bancaria

class User:
    """Modelo de usuario"""
    def __init__(self, id=None, username=None, password_hash=None):
        self.id = id
        self.username = username
        self.password_hash = password_hash
    
    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username
        }


class Account:
    """Modelo de cuenta bancaria"""
    def __init__(self, id=None, user_id=None, account_number=None, balance=0.0):
        self.id = id
        self.user_id = user_id
        self.account_number = account_number
        self.balance = float(balance)
    
    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'account_number': self.account_number,
            'balance': self.balance
        }


class Transaction:
    """Modelo de transacción"""
    def __init__(self, id=None, from_account_id=None, to_account_id=None, 
                 amount=0.0, timestamp=None, type=None, purchase_id=None):
        self.id = id
        self.from_account_id = from_account_id
        self.to_account_id = to_account_id
        self.amount = float(amount)
        self.timestamp = timestamp
        self.type = type
        self.purchase_id = purchase_id
    
    def to_dict(self):
        return {
            'id': self.id,
            'from_account_id': self.from_account_id,
            'to_account_id': self.to_account_id,
            'amount': self.amount,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'type': self.type,
            'purchase_id': self.purchase_id
        }


class Purchase:
    """Modelo de compra"""
    def __init__(self, id=None, account_id=None, amount=0.0, merchant=None,
                 status='authorized', reference=None, created_at=None):
        self.id = id
        self.account_id = account_id
        self.amount = float(amount)
        self.merchant = merchant
        self.status = status
        self.reference = reference
        self.created_at = created_at
    
    def to_dict(self):
        return {
            'id': self.id,
            'account_id': self.account_id,
            'amount': self.amount,
            'merchant': self.merchant,
            'status': self.status,
            'reference': self.reference,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
