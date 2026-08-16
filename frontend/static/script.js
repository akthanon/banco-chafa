// Configuración de URLs
const API_BASE_URL = 'https://banco.cuackerman.uk';  // Tu dominio para el backend

function getApiUrl(endpoint) {
    return `${API_BASE_URL}/api${endpoint}`;
}

// Estado de la aplicación
let appState = {
    user: null,
    account: null,
    balance: 0,
    accountId: null
};

// ============ UTILIDADES ============
function showSection(sectionId) {
    document.querySelectorAll('.section').forEach(el => el.classList.remove('active'));
    document.getElementById(sectionId).classList.add('active');
}

function formatCurrency(amount) {
    return '$' + parseFloat(amount).toFixed(2);
}

// ============ LOGIN ============
document.getElementById('login-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const username = document.getElementById('username').value;
    const password = document.getElementById('password').value;
    const errorEl = document.getElementById('login-error');
    
    try {
        const response = await fetch(getApiUrl('/login'), {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({username, password})
        });
        
        const data = await response.json();
        
        if (!response.ok) {
            errorEl.textContent = data.error || 'Error al iniciar sesión';
            return;
        }
        
        // Guardar estado
        appState.user = data.user;
        appState.account = data.account;
        appState.accountId = data.account.id;
        appState.balance = data.account.balance;
        
        // Mostrar dashboard
        showSection('dashboard-section');
        loadDashboard();
        
    } catch (error) {
        errorEl.textContent = 'Error de conexión';
        console.error(error);
    }
});

// ============ LOGOUT ============
document.getElementById('logout-btn').addEventListener('click', () => {
    appState = { user: null, account: null, balance: 0, accountId: null };
    showSection('login-section');
    document.getElementById('username').value = 'admin';
    document.getElementById('password').value = 'admin123';
});

// ============ REGISTRO ============
// Mostrar formulario de registro
document.getElementById('go-to-register')?.addEventListener('click', (e) => {
    e.preventDefault();
    showSection('register-section');
});

// Volver al login
document.getElementById('go-to-login')?.addEventListener('click', (e) => {
    e.preventDefault();
    showSection('login-section');
});

// Manejar registro
document.getElementById('register-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const username = document.getElementById('reg-username').value.trim();
    const password = document.getElementById('reg-password').value;
    const initialBalance = parseFloat(document.getElementById('reg-balance').value);
    const messageEl = document.getElementById('register-message');
    
    // Validar
    if (username.length < 3) {
        messageEl.className = 'message error';
        messageEl.textContent = 'El usuario debe tener al menos 3 caracteres';
        return;
    }
    
    if (password.length < 4) {
        messageEl.className = 'message error';
        messageEl.textContent = 'La contraseña debe tener al menos 4 caracteres';
        return;
    }
    
    if (isNaN(initialBalance) || initialBalance < 0) {
        messageEl.className = 'message error';
        messageEl.textContent = 'Ingresa un monto inicial válido';
        return;
    }
    
    try {
        const response = await fetch(getApiUrl('/register'), {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                username: username,
                password: password,
                initial_balance: initialBalance
            })
        });
        
        const data = await response.json();
        
        if (!response.ok) {
            messageEl.className = 'message error';
            messageEl.textContent = data.error || 'Error al crear la cuenta';
            return;
        }
        
        // Éxito - mostrar mensaje y redirigir al login
        messageEl.className = 'message success';
        messageEl.textContent = `✅ ${data.message} - Cuenta: ${data.account.account_number}`;
        
        // Limpiar formulario
        document.getElementById('reg-username').value = '';
        document.getElementById('reg-password').value = '';
        document.getElementById('reg-balance').value = '1000.00';
        
        // Redirigir al login después de 2 segundos
        setTimeout(() => {
            showSection('login-section');
            messageEl.className = '';
            messageEl.textContent = '';
            // Llenar los campos con el nuevo usuario
            document.getElementById('username').value = username;
            document.getElementById('password').value = password;
        }, 2500);
        
    } catch (error) {
        messageEl.className = 'message error';
        messageEl.textContent = 'Error de conexión';
        console.error(error);
    }
});

// ============ DASHBOARD ============
async function loadDashboard() {
    // Actualizar información
    document.getElementById('account-number').textContent = appState.account.account_number;
    document.getElementById('balance').textContent = formatCurrency(appState.balance);
    
    // Cargar transacciones
    await loadTransactions();
    
    // Cargar compras
    await loadPurchases();
}

// ============ TRANSACCIONES ============
async function loadTransactions() {
    const container = document.getElementById('transactions-list');
    container.innerHTML = '<p class="loading">Cargando movimientos...</p>';
    
    try {
        const response = await fetch(getApiUrl(`/transactions/${appState.accountId}`));
        const transactions = await response.json();
        
        if (transactions.length === 0) {
            container.innerHTML = '<p>No hay movimientos registrados</p>';
            return;
        }
        
        container.innerHTML = transactions.map(t => {
            const isIncome = t.to_account_id === appState.accountId;
            const sign = isIncome ? '+' : '-';
            const className = isIncome ? 'positive' : 'negative';
            const typeLabel = t.type === 'transfer' ? 'Transferencia' : 
                            t.type === 'purchase' ? 'Compra' : t.type;
            
            return `
                <div class="transaction-item">
                    <div>
                        <strong>${typeLabel}</strong>
                        <small style="display:block; color:#999; font-size:12px;">
                            ${new Date(t.timestamp).toLocaleString()}
                        </small>
                    </div>
                    <div class="amount ${className}">${sign} ${formatCurrency(t.amount)}</div>
                </div>
            `;
        }).join('');
        
    } catch (error) {
        container.innerHTML = '<p class="error">Error al cargar movimientos</p>';
        console.error(error);
    }
}

// ============ COMPRAS ============
async function loadPurchases() {
    const container = document.getElementById('purchases-list');
    container.innerHTML = '<p class="loading">Cargando compras...</p>';
    
    try {
        const response = await fetch(getApiUrl(`/purchases/account/${appState.accountId}`));
        const purchases = await response.json();
        
        if (purchases.length === 0) {
            container.innerHTML = '<p>No hay compras registradas</p>';
            return;
        }
        
        container.innerHTML = purchases.map(p => {
            const statusClass = p.status;
            const statusLabel = p.status.charAt(0).toUpperCase() + p.status.slice(1);
            
            return `
                <div class="purchase-item">
                    <div>
                        <strong>${p.merchant}</strong>
                        <small style="display:block; color:#999; font-size:12px;">
                            ${new Date(p.created_at).toLocaleString()} - Ref: ${p.reference}
                        </small>
                    </div>
                    <div style="text-align: right;">
                        <div>${formatCurrency(p.amount)}</div>
                        <span class="status ${statusClass}">${statusLabel}</span>
                    </div>
                </div>
            `;
        }).join('');
        
    } catch (error) {
        container.innerHTML = '<p class="error">Error al cargar compras</p>';
        console.error(error);
    }
}

// ============ TRANSFERENCIA ============
document.getElementById('transfer-form').addEventListener('submit', async (e) => {
    e.preventDefault();
    
    const toAccount = document.getElementById('to-account').value.trim();
    const amount = parseFloat(document.getElementById('amount-transfer').value);
    const messageEl = document.getElementById('transfer-message');
    
    // Validar
    if (!toAccount) {
        messageEl.className = 'message error';
        messageEl.textContent = 'Ingrese la cuenta destino';
        return;
    }
    
    if (!amount || amount <= 0) {
        messageEl.className = 'message error';
        messageEl.textContent = 'Ingrese un monto válido';
        return;
    }
    
    try {
        const response = await fetch(getApiUrl('/accounts/transfer'), {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({
                from_account_id: appState.accountId,
                to_account_number: toAccount,
                amount: amount
            })
        });
        
        const data = await response.json();
        
        if (!response.ok) {
            messageEl.className = 'message error';
            messageEl.textContent = data.error || 'Error en la transferencia';
            return;
        }
        
        // Actualizar saldo
        appState.balance = data.new_balance;
        document.getElementById('balance').textContent = formatCurrency(appState.balance);
        
        messageEl.className = 'message success';
        messageEl.textContent = data.message || 'Transferencia exitosa';
        
        // Limpiar formulario
        document.getElementById('to-account').value = '';
        document.getElementById('amount-transfer').value = '';
        
        // Recargar historial
        await loadTransactions();
        
    } catch (error) {
        messageEl.className = 'message error';
        messageEl.textContent = 'Error de conexión';
        console.error(error);
    }
});
