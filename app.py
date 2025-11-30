from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from database import init_db, get_db
from datetime import datetime
from functools import wraps
import os

app = Flask(__name__)
# Use environment variable for secret key, fallback to default for local development
app.secret_key = os.environ.get('SECRET_KEY', 'fuel-tracker-secret-key-change-in-production-2024')

# Initialize database on startup
init_db()

def ensure_admin_user():
    """Ensure frandsen admin user exists"""
    db = get_db()
    admin = db.execute('SELECT id FROM users WHERE username = ?', ('frandsen',)).fetchone()
    
    if not admin:
        # Create frandsen admin user with default password 'admin' (should be changed!)
        from werkzeug.security import generate_password_hash
        password_hash = generate_password_hash('admin', method='pbkdf2:sha256')
        db.execute('''
            INSERT INTO users (username, password_hash, role)
            VALUES (?, ?, ?)
        ''', ('frandsen', password_hash, 'admin'))
        db.commit()
        print("Created admin user 'frandsen' with password 'admin' - PLEASE CHANGE THIS!")
    
    db.close()

# Ensure admin user exists on startup
ensure_admin_user()

def require_login(f):
    """Decorator to require login for routes"""
    @wraps(f)
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'error')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return wrapper

def require_admin(f):
    """Decorator to require admin role for routes"""
    @wraps(f)
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'error')
            return redirect(url_for('login'))
        
        db = get_db()
        user = db.execute('SELECT role FROM users WHERE id = ?', (session['user_id'],)).fetchone()
        db.close()
        
        if not user or user['role'] != 'admin':
            flash('Access denied. Administrator privileges required.', 'error')
            return redirect(url_for('dashboard'))
        
        return f(*args, **kwargs)
    return wrapper

@app.route('/')
def index():
    """Redirect to dashboard if logged in, otherwise to login"""
    if 'user_id' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    """User login"""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        
        if not username or not password:
            flash('Please enter both username and password.', 'error')
            return render_template('login.html')
        
        db = get_db()
        user = db.execute(
            'SELECT id, username, password_hash, role FROM users WHERE username = ?',
            (username,)
        ).fetchone()
        db.close()
        
        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role'] or 'user'
            flash('Successfully logged in!', 'success')
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid username or password.', 'error')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
@require_admin
def register():
    """User registration - Admin only"""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        confirm_password = request.form.get('confirm_password', '')
        
        if not username or not password:
            flash('Please fill in all fields.', 'error')
            return render_template('register.html')
        
        if password != confirm_password:
            flash('Passwords do not match.', 'error')
            return render_template('register.html')
        
        if len(password) < 4:
            flash('Password must be at least 4 characters long.', 'error')
            return render_template('register.html')
        
        role = request.form.get('role', 'user').strip()
        if role not in ['user', 'admin']:
            role = 'user'
        
        db = get_db()
        # Check if username already exists
        existing = db.execute(
            'SELECT id FROM users WHERE username = ?',
            (username,)
        ).fetchone()
        
        if existing:
            db.close()
            flash('Username already exists. Please choose another.', 'error')
            return render_template('register.html')
        
        # Create new user
        password_hash = generate_password_hash(password, method='pbkdf2:sha256')
        db.execute(
            'INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)',
            (username, password_hash, role)
        )
        db.commit()
        db.close()
        
        flash(f'Account "{username}" created successfully with role "{role}"!', 'success')
        return redirect(url_for('admin'))
    
    return render_template('register.html')

@app.route('/logout')
def logout():
    """User logout"""
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

@app.route('/dashboard')
@require_login
def dashboard():
    """Main dashboard showing fuel logs"""
    db = get_db()
    
    # Get all machines for the current user (for the dropdown)
    machines = db.execute('''
        SELECT id, name FROM machines
        WHERE user_id = ?
        ORDER BY name
    ''', (session['user_id'],)).fetchall()
    
    # Get all fuel logs from all users, ordered by most recent
    logs = db.execute('''
        SELECT fl.id, fl.amount, fl.unit, fl.notes, fl.logged_at, fl.meter_total, m.name as machine_name, u.username
        FROM fuel_logs fl
        LEFT JOIN machines m ON fl.machine_id = m.id
        LEFT JOIN users u ON fl.user_id = u.id
        ORDER BY fl.logged_at DESC
    ''').fetchall()
    
    # Calculate total fuel taken (all users)
    total = db.execute('''
        SELECT SUM(amount) as total
        FROM fuel_logs
    ''').fetchone()
    
    total_amount = total['total'] if total['total'] else 0
    
    db.close()
    
    return render_template('dashboard.html', logs=logs, total_amount=total_amount, machines=machines)

@app.route('/add_log', methods=['POST'])
@require_login
def add_log():
    """Add a new fuel log entry"""
    try:
        machine_id = request.form.get('machine_id', '').strip()
        amount = request.form.get('amount', '').strip()
        meter_total = request.form.get('meter_total', '').strip()
        notes = request.form.get('notes', '').strip()
        
        # Validate required fields
        if not machine_id:
            flash('Machine is required.', 'error')
            return redirect(url_for('dashboard'))
        
        if not amount:
            flash('Fuel amount is required.', 'error')
            return redirect(url_for('dashboard'))
        
        if not meter_total:
            flash('Total fuel from meter is required.', 'error')
            return redirect(url_for('dashboard'))
        
        try:
            amount = float(amount)
            meter_total = float(meter_total)
        except ValueError:
            flash('Amount and meter total must be valid numbers.', 'error')
            return redirect(url_for('dashboard'))
        
        if amount <= 0:
            flash('Amount must be greater than 0.', 'error')
            return redirect(url_for('dashboard'))
        
        if meter_total <= 0:
            flash('Meter total must be greater than 0.', 'error')
            return redirect(url_for('dashboard'))
        
        db = get_db()
        
        # Validate machine_id - users can only select their own machines
        machine = db.execute('''
            SELECT id FROM machines WHERE id = ? AND user_id = ?
        ''', (machine_id, session['user_id'])).fetchone()
        
        if not machine:
            db.close()
            flash('Selected machine not found or you do not have permission to use it.', 'error')
            return redirect(url_for('dashboard'))
        
        # Get the most recent log for this machine to check meter total consistency
        previous_log = db.execute('''
            SELECT meter_total FROM fuel_logs
            WHERE machine_id = ?
            ORDER BY logged_at DESC
            LIMIT 1
        ''', (machine_id,)).fetchone()
        
        # Validate meter total consistency (previous + amount should equal new total, ±5 tolerance)
        warning_message = None
        if previous_log and previous_log['meter_total']:
            previous_total = previous_log['meter_total']
            expected_total = previous_total + amount
            difference = abs(meter_total - expected_total)
            
            if difference > 5:
                warning_message = f'⚠️ Warning: Meter total mismatch! Previous total ({previous_total:.2f}L) + fuel added ({amount:.2f}L) = {expected_total:.2f}L, but you entered {meter_total:.2f}L. Difference: {difference:.2f}L (tolerance: ±5L)'
                # Add mismatch notice to notes
                if notes:
                    notes = f"{notes} | Total mismatch!"
                else:
                    notes = "Total mismatch!"
        
        db.execute('''
            INSERT INTO fuel_logs (user_id, machine_id, amount, unit, notes, meter_total)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (session['user_id'], machine_id, amount, 'liters', notes, meter_total))
        db.commit()
        db.close()
        
        if warning_message:
            flash(warning_message, 'warning')
        else:
            flash(f'Successfully logged {amount} liters of fuel.', 'success')
    except Exception as e:
        flash('An error occurred while logging fuel.', 'error')
    
    return redirect(url_for('dashboard'))

@app.route('/statistics')
@require_login
def statistics():
    """Statistics page showing fuel tracking analytics"""
    db = get_db()
    
    # Total statistics
    total_stats = db.execute('''
        SELECT 
            COUNT(*) as total_entries,
            SUM(amount) as total_fuel,
            AVG(amount) as avg_fuel,
            MIN(logged_at) as first_log,
            MAX(logged_at) as last_log
        FROM fuel_logs
    ''').fetchone()
    
    # Statistics by user
    user_stats = db.execute('''
        SELECT 
            u.username,
            COUNT(fl.id) as entry_count,
            SUM(fl.amount) as total_fuel,
            AVG(fl.amount) as avg_fuel
        FROM users u
        LEFT JOIN fuel_logs fl ON u.id = fl.user_id
        GROUP BY u.id, u.username
        HAVING COUNT(fl.id) > 0
        ORDER BY total_fuel DESC
    ''').fetchall()
    
    # Statistics by machine
    machine_stats = db.execute('''
        SELECT 
            m.name as machine_name,
            COUNT(fl.id) as entry_count,
            SUM(fl.amount) as total_fuel,
            AVG(fl.amount) as avg_fuel
        FROM machines m
        LEFT JOIN fuel_logs fl ON m.id = fl.machine_id
        GROUP BY m.id, m.name
        HAVING COUNT(fl.id) > 0
        ORDER BY total_fuel DESC
    ''').fetchall()
    
    # Recent activity (last 7 days)
    recent_7_days = db.execute('''
        SELECT 
            DATE(fl.logged_at) as log_date,
            COUNT(*) as entry_count,
            SUM(fl.amount) as total_fuel
        FROM fuel_logs fl
        WHERE fl.logged_at >= datetime('now', '-7 days')
        GROUP BY DATE(fl.logged_at)
        ORDER BY log_date DESC
    ''').fetchall()
    
    # Recent activity (last 30 days)
    recent_30_days = db.execute('''
        SELECT 
            DATE(fl.logged_at) as log_date,
            COUNT(*) as entry_count,
            SUM(fl.amount) as total_fuel
        FROM fuel_logs fl
        WHERE fl.logged_at >= datetime('now', '-30 days')
        GROUP BY DATE(fl.logged_at)
        ORDER BY log_date DESC
    ''').fetchall()
    
    # Mismatch statistics
    mismatch_count = db.execute('''
        SELECT COUNT(*) as count
        FROM fuel_logs
        WHERE notes LIKE '%Total mismatch!%'
    ''').fetchone()
    
    # Current meter totals by machine (most recent)
    current_meter_totals = db.execute('''
        SELECT 
            m.name as machine_name,
            fl.meter_total,
            fl.logged_at
        FROM machines m
        INNER JOIN fuel_logs fl ON m.id = fl.machine_id
        WHERE fl.id IN (
            SELECT id FROM fuel_logs fl2
            WHERE fl2.machine_id = m.id
            ORDER BY fl2.logged_at DESC
            LIMIT 1
        )
        ORDER BY m.name
    ''').fetchall()
    
    # Calculate 30-day totals
    total_30_days_fuel = sum(day['total_fuel'] or 0 for day in recent_30_days)
    total_30_days_entries = sum(day['entry_count'] or 0 for day in recent_30_days)
    avg_per_day_30 = total_30_days_fuel / len(recent_30_days) if recent_30_days else 0
    
    db.close()
    
    return render_template('statistics.html', 
                         total_stats=total_stats,
                         user_stats=user_stats,
                         machine_stats=machine_stats,
                         recent_7_days=recent_7_days,
                         recent_30_days=recent_30_days,
                         mismatch_count=mismatch_count,
                         current_meter_totals=current_meter_totals,
                         total_30_days_fuel=total_30_days_fuel,
                         total_30_days_entries=total_30_days_entries,
                         avg_per_day_30=avg_per_day_30)

@app.route('/delete_log/<int:log_id>', methods=['POST'])
@require_admin
def delete_log(log_id):
    """Delete a fuel log entry - Admin only"""
    db = get_db()
    
    # Admins can delete any log
    log = db.execute('SELECT id FROM fuel_logs WHERE id = ?', (log_id,)).fetchone()
    
    if log:
        db.execute('DELETE FROM fuel_logs WHERE id = ?', (log_id,))
        db.commit()
        flash('Fuel log deleted successfully.', 'success')
    else:
        flash('Log not found.', 'error')
    
    db.close()
    return redirect(url_for('dashboard'))

@app.route('/settings')
@require_login
def settings():
    """Settings page for managing machines"""
    db = get_db()
    
    # Get all machines for the current user
    machines = db.execute('''
        SELECT id, name, created_at
        FROM machines
        WHERE user_id = ?
        ORDER BY name
    ''', (session['user_id'],)).fetchall()
    
    db.close()
    
    return render_template('settings.html', machines=machines)

@app.route('/add_machine', methods=['POST'])
@require_login
def add_machine():
    """Add a new machine"""
    machine_name = request.form.get('machine_name', '').strip()
    
    if not machine_name:
        flash('Please enter a machine name.', 'error')
        return redirect(url_for('settings'))
    
    db = get_db()
    
    # Check if machine already exists for this user
    existing = db.execute('''
        SELECT id FROM machines
        WHERE user_id = ? AND name = ?
    ''', (session['user_id'], machine_name)).fetchone()
    
    if existing:
        db.close()
        flash('Machine already exists.', 'error')
        return redirect(url_for('settings'))
    
    # Add new machine
    db.execute('''
        INSERT INTO machines (user_id, name)
        VALUES (?, ?)
    ''', (session['user_id'], machine_name))
    db.commit()
    db.close()
    
    flash(f'Machine "{machine_name}" added successfully.', 'success')
    return redirect(url_for('settings'))

@app.route('/delete_machine/<int:machine_id>', methods=['POST'])
@require_admin
def delete_machine(machine_id):
    """Delete a machine - Admin only"""
    db = get_db()
    
    # Admins can delete any machine
    machine = db.execute('SELECT id, name FROM machines WHERE id = ?', (machine_id,)).fetchone()
    
    if machine:
        # Check if machine is used in any fuel logs
        logs_count = db.execute('''
            SELECT COUNT(*) as count FROM fuel_logs
            WHERE machine_id = ?
        ''', (machine_id,)).fetchone()
        
        if logs_count['count'] > 0:
            db.close()
            flash('Cannot delete machine that has fuel logs. Delete the logs first.', 'error')
            return redirect(url_for('settings'))
        
        db.execute('DELETE FROM machines WHERE id = ?', (machine_id,))
        db.commit()
        flash(f'Machine "{machine["name"]}" deleted successfully.', 'success')
    else:
        flash('Machine not found.', 'error')
    
    db.close()
    return redirect(url_for('settings'))

@app.route('/admin')
@require_admin
def admin():
    """Admin dashboard for user management"""
    db = get_db()
    
    # Get all users
    users = db.execute('''
        SELECT id, username, role, created_at
        FROM users
        ORDER BY created_at DESC
    ''').fetchall()
    
    db.close()
    
    return render_template('admin.html', users=users)

@app.route('/admin/add_user', methods=['POST'])
@require_admin
def admin_add_user():
    """Add a new user - Admin only"""
    username = request.form.get('username', '').strip()
    password = request.form.get('password', '')
    confirm_password = request.form.get('confirm_password', '')
    role = request.form.get('role', 'user').strip()
    
    if not username or not password:
        flash('Please fill in all required fields.', 'error')
        return redirect(url_for('admin'))
    
    if password != confirm_password:
        flash('Passwords do not match.', 'error')
        return redirect(url_for('admin'))
    
    if len(password) < 4:
        flash('Password must be at least 4 characters long.', 'error')
        return redirect(url_for('admin'))
    
    if role not in ['user', 'admin']:
        role = 'user'
    
    db = get_db()
    
    # Check if username already exists
    existing = db.execute(
        'SELECT id FROM users WHERE username = ?',
        (username,)
    ).fetchone()
    
    if existing:
        db.close()
        flash('Username already exists. Please choose another.', 'error')
        return redirect(url_for('admin'))
    
    # Create new user
    password_hash = generate_password_hash(password, method='pbkdf2:sha256')
    db.execute(
        'INSERT INTO users (username, password_hash, role) VALUES (?, ?, ?)',
        (username, password_hash, role)
    )
    db.commit()
    db.close()
    
    flash(f'User "{username}" created successfully with role "{role}".', 'success')
    return redirect(url_for('admin'))

@app.route('/admin/delete_user/<int:user_id>', methods=['POST'])
@require_admin
def admin_delete_user(user_id):
    """Delete a user - Admin only"""
    db = get_db()
    
    # Prevent deleting yourself
    if user_id == session['user_id']:
        db.close()
        flash('You cannot delete your own account.', 'error')
        return redirect(url_for('admin'))
    
    # Get user info
    user = db.execute('SELECT id, username FROM users WHERE id = ?', (user_id,)).fetchone()
    
    if user:
        username = user['username']
        
        # Prevent deleting the frandsen admin
        if username == 'frandsen':
            db.close()
            flash('Cannot delete the primary administrator account.', 'error')
            return redirect(url_for('admin'))
        
        # Delete user's machines and fuel logs first (cascade)
        db.execute('DELETE FROM fuel_logs WHERE user_id = ?', (user_id,))
        db.execute('DELETE FROM machines WHERE user_id = ?', (user_id,))
        db.execute('DELETE FROM users WHERE id = ?', (user_id,))
        db.commit()
        flash(f'User "{username}" deleted successfully.', 'success')
    else:
        flash('User not found.', 'error')
    
    db.close()
    return redirect(url_for('admin'))

@app.route('/admin/change_password/<int:user_id>', methods=['POST'])
@require_admin
def admin_change_password(user_id):
    """Change a user's password - Admin only"""
    new_password = request.form.get('new_password', '')
    confirm_password = request.form.get('confirm_password', '')
    
    if not new_password:
        flash('Please enter a new password.', 'error')
        return redirect(url_for('admin'))
    
    if new_password != confirm_password:
        flash('Passwords do not match.', 'error')
        return redirect(url_for('admin'))
    
    if len(new_password) < 4:
        flash('Password must be at least 4 characters long.', 'error')
        return redirect(url_for('admin'))
    
    db = get_db()
    user = db.execute('SELECT id, username FROM users WHERE id = ?', (user_id,)).fetchone()
    
    if user:
        password_hash = generate_password_hash(new_password, method='pbkdf2:sha256')
        db.execute('UPDATE users SET password_hash = ? WHERE id = ?', (password_hash, user_id))
        db.commit()
        flash(f'Password for "{user["username"]}" changed successfully.', 'success')
    else:
        flash('User not found.', 'error')
    
    db.close()
    return redirect(url_for('admin'))

if __name__ == '__main__':
    # Use environment variable for port, default to 5002 for local development
    port = int(os.environ.get('PORT', 5002))
    debug = os.environ.get('FLASK_ENV') == 'development'
    app.run(debug=debug, host='0.0.0.0', port=port)
