import os, io, base64, uuid, random
from datetime import datetime, timedelta
from flask import (Flask, request, redirect, url_for,
                   render_template, session, jsonify, send_file, Response, stream_with_context)
from werkzeug.utils import secure_filename
from sqlalchemy import and_, or_, select
from num2words import num2words
import pandas as pd
import numpy as np

from models import (db, employee_detail,
                    jan_2025, feb_2025, mar_2025, apr_2025, may_2025, jun_2025,
                    jul_2025, aug_2025, sep_2025, oct_2025, nov_2025, dec_2025)

# ── App Setup ─────────────────────────────────────────────────────────────────
app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'quantum-payroll-secret-2025')
app.config['UPLOAD_FOLDER'] = 'uploads'
app.permanent_session_lifetime = timedelta(minutes=35)

# ── Database (PostgreSQL on Render, SQLite locally) ───────────────────────────
DATABASE_URL = os.environ.get('DATABASE_URL', '')
if DATABASE_URL.startswith('postgres://'):          # Render uses postgres://
    DATABASE_URL = DATABASE_URL.replace('postgres://', 'postgresql://', 1)

if DATABASE_URL:
    app.config['SQLALCHEMY_DATABASE_URI'] = DATABASE_URL
else:
    db_path = os.path.abspath('emp_pay.db')
    app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'

app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db.init_app(app)

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs('signed_files', exist_ok=True)
os.makedirs('signature_upload', exist_ok=True)

# ── Monthly model map ─────────────────────────────────────────────────────────
monthly_models = {
    'January_2025': jan_2025,   'February_2025': feb_2025,
    'March_2025':   mar_2025,   'April_2025':    apr_2025,
    'May_2025':     may_2025,   'June_2025':     jun_2025,
    'July_2025':    jul_2025,   'August_2025':   aug_2025,
    'September_2025': sep_2025, 'October_2025':  oct_2025,
    'November_2025': nov_2025,  'December_2025': dec_2025,
}

# ── Helpers ───────────────────────────────────────────────────────────────────
def fetching_data():
    user_id = session.get('username')
    if not user_id:
        return None
    user = employee_detail.query.filter_by(EmployeeID=user_id).first()
    if user:
        return {
            'hello':      f'Welcome {user.first_name} {user.last_name}',
            'role':       user.role,
            'level':      user.Level,
            'Department': user.Department,
            'firstname':  user.first_name,
            'lastname':   user.last_name,
            'email':      user.email,
            'Phone':      user.Phone_Number,
            'account':    user.Account_Number,
            'doj':        user.JoiningDate,
        }
    return None


def get_user_salary_data(employee_id, month, year):
    key = f'{month}_{year}'
    Model = monthly_models.get(key)
    if not Model:
        return {'error': f'No data for {key}'}
    personal = employee_detail.query.filter_by(EmployeeID=employee_id).first()
    salary   = Model.query.filter_by(EmployeeID=employee_id).first()
    if not personal or not salary:
        return {'error': 'User data not found'}
    return {
        'employeeID':          employee_id,
        'name':                f'{personal.first_name} {personal.last_name}',
        'department':          personal.Department,
        'role':                personal.role,
        'Basic':               salary.basic,
        'HouseAllowance':      salary.house_allowance,
        'FixedAllowance':      salary.fixed_allowance,
        'Tax':                 salary.tax,
        'Deduction':           salary.deduction,
        'Bonus':               salary.bonuse,
        'StockOptions':        salary.stack_options,
        'NetSalary':           salary.net_salary,
        'GrossSalary':         salary.gross_salary,
        'TargetsCompleted':    salary.targets_completed,
        'TargetToBeCompleted': salary.target_to_be_completed,
        'WorkingDays':         salary.WorkingDays,
        'PresentDays':         salary.PresentDays,
    }


def get_net_salary_in_words(employee_id, month, year):
    key = f'{month.strip().capitalize()}_{year}'
    Model = monthly_models.get(key)
    if not Model:
        return f'No salary table for {month} {year}.'
    try:
        result = db.session.query(Model.net_salary).filter(Model.EmployeeID == employee_id).one()
        return num2words(int(result[0]), to='cardinal', lang='en_IN').title()
    except Exception as e:
        return f'Error: {e}'


def login_required(f):
    from functools import wraps
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('logged_in'):
            return redirect(url_for('sign_in', next=request.path))
        return f(*args, **kwargs)
    return decorated


# ── Routes ────────────────────────────────────────────────────────────────────
@app.route('/')
def home():
    return render_template('home.html', signed_in=session.get('signed_in', False))


@app.route('/sign_in', methods=['GET', 'POST'])
def sign_in():
    next_page = request.args.get('next') or request.form.get('next') or '/'
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        stmt = select(employee_detail).where(
            and_(
                or_(employee_detail.EmployeeID == username,
                    employee_detail.email == username),
                employee_detail.EmployeeID == password
            )
        )
        result = db.session.execute(stmt).fetchone()
        if result:
            user = result[0]
            session.permanent = True
            session['username']  = user.EmployeeID
            session['logged_in'] = True
            session['signed_in'] = True
            return redirect(next_page)
        return render_template('sign_in_1.html',
                               error='Invalid credentials.', next=next_page)
    return render_template('sign_in_1.html', next=next_page)


@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')


@app.route('/emp_identity')
@login_required
def emp_identity():
    return render_template('emp_identiy.html', data=fetching_data())


@app.route('/payroll', methods=['GET', 'POST'])
@app.route('/salary', methods=['GET', 'POST'])
@login_required
def payroll():
    employee_id = session.get('username')
    if request.method == 'POST':
        month = request.form.get('month')
        year  = request.form.get('year')
        data  = get_user_salary_data(employee_id, month, year)
        data2 = fetching_data()
        words = get_net_salary_in_words(employee_id, month, year)
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return render_template('partials/payslip.html',
                                   data=data, data2=data2,
                                   month=month, year=year, net_pay_words=words)
        return render_template('ceo_salary.html',
                               data=data, data2=data2,
                               month=month, year=year, net_pay_words=words)
    return render_template('ceo_salary.html')


@app.route('/tax')
def tax():
    return render_template('payroll_clean.html')


@app.route('/quantum_encryption')
@login_required
def quantum_encryption():
    import time, math
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    def fig_to_html(fig):
        buf = io.BytesIO()
        fig.savefig(buf, format='png', bbox_inches='tight')
        buf.seek(0)
        img = base64.b64encode(buf.read()).decode()
        plt.close(fig)
        return f'<img src="data:image/png;base64,{img}" style="max-width:100%"/>'

    num = 100_000
    payroll_data = pd.DataFrame({
        'Emp_ID':     [f'E{str(i).zfill(7)}' for i in range(1, num+1)],
        'Department': random.choices(['IT','HR','Finance','Admin'], k=num),
        'Salary':     [random.randint(30_000, 90_000) for _ in range(num)]
    })
    for _ in range(10):
        payroll_data.loc[random.randint(0, num-1), 'Salary'] = 999_999

    algorithms = {
        'RSA (Classical)': {'time_complexity': 'O(N^3)',        'type': 'Classical'},
        'Shor (Quantum)':  {'time_complexity': 'O((log N)^3)', 'type': 'Quantum'},
        'Grover (Quantum)':{'time_complexity': 'O(√N)',         'type': 'Quantum'},
    }

    t0 = time.time(); payroll_data[payroll_data['Salary'] > 200_000]; t_classical = time.time()-t0
    t0 = time.time(); time.sleep(math.sqrt(num)/30_000);              t_grover    = time.time()-t0
    speed_gain = t_classical / t_grover if t_grover else float('inf')

    fig1, ax = plt.subplots(figsize=(7,4))
    ax.hist(payroll_data['Salary'], bins=40, color='skyblue', edgecolor='black')
    ax.axvline(200_000, color='red', linestyle='--', label='Anomaly Threshold')
    ax.set_title('Salary Distribution'); ax.legend(); ax.grid(True)
    salary_plot = fig_to_html(fig1)

    fig2, ax2 = plt.subplots(figsize=(5,4))
    ax2.bar(['Classical','Grover'], [t_classical, t_grover], color=['orange','green'])
    ax2.set_title('Speed Comparison'); ax2.set_ylabel('Seconds')
    speed_plot = fig_to_html(fig2)

    fig3, ax3 = plt.subplots(figsize=(6,4))
    payroll_data.groupby('Department')['Salary'].mean().sort_values().plot(
        kind='bar', color='teal', edgecolor='black', ax=ax3)
    ax3.set_title('Avg Salary by Dept'); ax3.grid(True, axis='y')
    dept_plot = fig_to_html(fig3)

    anomalies = payroll_data[payroll_data['Salary'] > 200_000]
    return render_template('quantum_encryption.html',
                           algorithms=algorithms,
                           t_classical=t_classical, t_grover=t_grover,
                           speed_gain=speed_gain,
                           anomalies=anomalies.head().to_html(classes='table', border=0),
                           salary_plot=salary_plot, speed_plot=speed_plot, dept_plot=dept_plot)


@app.route('/risk_engine')
@login_required
def risk_engine():
    TOTAL = 1_000_000
    processed  = random.randint(900_000, TOTAL)
    anomalies  = random.randint(50, 100)
    q_prog     = random.randint(80, 100)
    enc_prog   = random.randint(80, 100)

    def bar(cur, tot, l=30):
        f = int(cur/tot*l)
        return '█'*f + '░'*(l-f), cur/tot*100

    rb, rp = bar(processed, TOTAL)
    ab, _  = bar(anomalies, 100)
    qb, _  = bar(q_prog, 100)
    eb, _  = bar(enc_prog, 100)

    return render_template('risk_engine.html',
                           rec_bar=rb, rec_pct=rp,
                           records_processed=processed,
                           anomalies_detected=anomalies,
                           quantum_bar=qb, encrypt_bar=eb,
                           quantum_progress=q_prog, encryption_progress=enc_prog,
                           anom_bar=ab)


@app.route('/settlement')
@login_required
def settlement():
    rows = _run_forensic_sim()
    settle_html = rows['settlement_df'].sort_values('generated_at', ascending=False).head(8)\
                    .to_html(classes='table table-bordered', index=False)
    return render_template('settlement.html', settle_html=settle_html)


@app.route('/forensic')
@login_required
def forensic():
    rows = _run_forensic_sim()
    audit_html  = rows['audit_df'].sort_values('detected_at', ascending=False).head(8)\
                    .to_html(classes='table table-bordered', index=False)
    settle_html = rows['settlement_df'].sort_values('generated_at', ascending=False).head(8)\
                    .to_html(classes='table table-bordered', index=False)
    return render_template('forensic.html',
                           records_processed=rows['records_processed'],
                           anomalies_found=rows['anomalies_found'],
                           quantum_progress=rows['q_prog'],
                           encryption_progress=rows['enc_prog'],
                           audit_html=audit_html, settle_html=settle_html)


def _run_forensic_sim():
    TOTAL, CHUNK = 200_000, 25_000
    EMP = pd.DataFrame({
        'emp_id':    [f'E{100000+i}' for i in range(8000)],
        'name':      [f'Emp_{i}'     for i in range(8000)],
        'gross_pay': np.random.randint(20000, 250000, 8000),
    })
    EMP['deductions'] = (EMP['gross_pay'] * np.random.uniform(0.05, 0.3, 8000)).astype(int)
    EMP['net_pay']    = EMP['gross_pay'] - EMP['deductions']

    processed = anomalies = q_prog = enc_prog = 0
    forensic_logs = []; settlements = []

    while processed < TOTAL:
        n = min(CHUNK, TOTAL - processed); processed += n
        lam = np.random.choice([0.1,0.3,0.6,1.2], p=[0.6,0.25,0.1,0.05])
        new_a = int(np.random.poisson(lam * n / 10_000))
        anomalies  += new_a
        q_prog      = min(100, q_prog   + random.randint(2, 8))
        enc_prog    = min(100, enc_prog + random.randint(3, 12))
        for _ in range(new_a):
            row = EMP.sample(1).iloc[0]
            sev = random.choices(['Low','Medium','High','Critical'], weights=[55,28,12,5])[0]
            forensic_logs.append({
                'forensic_id': str(uuid.uuid4())[:8],
                'emp_id': row['emp_id'], 'name': row['name'],
                'issue':  random.choice(['Duplicate Payment','Salary Spike','Tax Mismatch']),
                'severity': sev,
                'risk_score': round(random.uniform(0.4,0.99) if sev in ('High','Critical') else random.uniform(0.05,0.6), 3),
                'detected_at': pd.Timestamp.now(),
            })
        if random.random() < 0.065:
            row = EMP.sample(1).iloc[0]
            arr = int(row['net_pay'] * random.uniform(0.1, 2.0))
            tax = int(arr * random.uniform(0.05, 0.2))
            settlements.append({
                'settlement_id': str(uuid.uuid4())[:8],
                'emp_id': row['emp_id'], 'name': row['name'],
                'base_net_pay': int(row['net_pay']), 'arrears': arr,
                'tax_adjustment': tax, 'final_payout': max(0, int(row['net_pay'])+arr-tax),
                'approved': random.choice([True, False]),
                'generated_at': pd.Timestamp.now(),
            })

    # ensure minimum rows
    while len(forensic_logs) < 8:
        row = EMP.sample(1).iloc[0]
        forensic_logs.append({'forensic_id': str(uuid.uuid4())[:8],
                              'emp_id': row['emp_id'], 'name': row['name'],
                              'issue': 'Manual Override', 'severity': 'Medium',
                              'risk_score': 0.5, 'detected_at': pd.Timestamp.now()})
    while len(settlements) < 8:
        row = EMP.sample(1).iloc[0]
        arr = int(row['net_pay'] * 1.2); tax = int(arr * 0.1)
        settlements.append({'settlement_id': str(uuid.uuid4())[:8],
                            'emp_id': row['emp_id'], 'name': row['name'],
                            'base_net_pay': int(row['net_pay']),
                            'arrears': arr, 'tax_adjustment': tax,
                            'final_payout': int(row['net_pay'])+arr-tax,
                            'approved': True, 'generated_at': pd.Timestamp.now()})

    audit_df = pd.DataFrame(forensic_logs)
    return {'audit_df': audit_df, 'settlement_df': pd.DataFrame(settlements),
            'records_processed': processed, 'anomalies_found': anomalies,
            'q_prog': q_prog, 'enc_prog': enc_prog}


# ── Auth / Session ─────────────────────────────────────────────────────────────
@app.route('/security_sign')
def security_sign():
    return render_template('security_sign.html')


@app.route('/login', methods=['POST'])
def login():
    data = request.get_json() or {}
    username = data.get('username', '')
    password = data.get('password', '')
    stmt = select(employee_detail).where(
        and_(
            or_(employee_detail.EmployeeID == username, employee_detail.email == username),
            employee_detail.EmployeeID == password
        )
    )
    result = db.session.execute(stmt).fetchone()
    if result:
        user = result[0]
        session['username_qsign'] = user.EmployeeID
        session['signed_in'] = True
        return jsonify({'status': 'success', 'redirect': url_for('home')})
    return jsonify({'status': 'error'}), 401


@app.route('/check_session')
def check_session():
    return jsonify({'signed_in': bool(session.get('signed_in'))})


# ── Upload / Sign / Verify ─────────────────────────────────────────────────────
@app.route('/upload', methods=['POST'])
def upload_file():
    f = request.files.get('file')
    if not f or f.filename == '':
        return jsonify({'message': '❌ No file selected.'}), 400
    ts   = datetime.now().strftime('%Y%m%d_%H%M%S')
    name = f'{ts}_{secure_filename(f.filename)}'
    f.save(os.path.join(app.config['UPLOAD_FOLDER'], name))
    return jsonify({'message': f'✅ Saved as {name}'})


@app.route('/generate-pdf')
def generate_pdf():
    try:
        from payroll_report import build_payroll_pdf
        buf, result = build_payroll_pdf('uploads')
        if buf is None:
            return jsonify({'error': result}), 400
        return send_file(buf, mimetype='application/pdf',
                         as_attachment=True, download_name=result)
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/encrypt', methods=['POST'])
def encrypt_message():
    try:
        from PQC import pqc
        msg = (request.get_json() or {}).get('message', '')
        enc, dec = pqc(msg)
        return jsonify({'enc': enc, 'dec': dec})
    except ImportError:
        # fallback demo when liboqs not available on Render
        import hashlib
        enc = hashlib.sha256(msg.encode()).hexdigest()
        return jsonify({'enc': enc, 'dec': msg})


@app.route('/upload_from_web', methods=['POST'])
def upload_file_from_web():
    f = request.files.get('file')
    if not f:
        return jsonify({'message': 'No file uploaded'}), 400
    filepath = os.path.join('signature_upload', f.filename)
    f.save(filepath)
    try:
        from pdf_digital_signature import qds_sign
        employee_id = session.get('username_qsign')
        sig, pub_key, data, pub_key_hex = qds_sign(filepath, employee_id)
        base_name = os.path.splitext(os.path.basename(filepath))[0]
        folder = os.path.join('signed_files', base_name)
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, f'signed_{base_name}.bin'), 'wb') as fh: fh.write(data)
        with open(os.path.join(folder, f'{base_name}.sig'), 'wb') as fh: fh.write(sig)
        with open(os.path.join(folder, f'{base_name}.pub'), 'wb') as fh: fh.write(pub_key)
        return jsonify({'message': f'{f.filename} signed successfully',
                        'public_key': pub_key_hex})
    except Exception as e:
        return jsonify({'message': f'File uploaded (signing skipped: {e})',
                        'public_key': 'N/A — signing library not available'})


@app.route('/verify_file', methods=['GET', 'POST'])
def verify_file_route():
    if request.method == 'POST':
        sig_file  = request.files.get('signature')
        pub_file  = request.files.get('public_key')
        doc_file  = request.files.get('document')
        if not all([sig_file, pub_file, doc_file]):
            return jsonify({'message': 'Missing files', 'status': 'error'}), 400
        try:
            from pdf_digital_signature import verify_file
            valid = verify_file(doc_file.read(), sig_file.read(), pub_file.read())
            return jsonify({'message': 'Verified ✅' if valid else 'Failed ❌',
                            'status': 'success' if valid else 'failure'})
        except Exception as e:
            return jsonify({'message': f'Verification error: {e}', 'status': 'error'}), 500
    return render_template('verify_document.html')


@app.route('/qkd')
@login_required
def qkd():
    return render_template('qkd_test.html')


# ── Assistant (chatbot) ────────────────────────────────────────────────────────
@app.route('/assistant', methods=['GET', 'POST'])
def assistant():
    if request.method == 'GET':
        return render_template('chatbot.html')
    body       = request.get_json(force=True, silent=True) or {}
    message    = body.get('message', '').strip()
    session_id = body.get('session_id', 'default')
    if not message:
        return jsonify({'error': 'message is required'}), 400
    # When LM Studio is not running return a graceful fallback
    try:
        import requests as req
        LM = os.environ.get('LM_STUDIO_URL', 'http://127.0.0.1:5001')
        do_stream = body.get('stream', True)
        if do_stream:
            def gen():
                try:
                    with req.post(f'{LM}/chat',
                                  json={'message': message, 'session_id': session_id, 'stream': True},
                                  stream=True, timeout=(10, 300)) as r:
                        for chunk in r.iter_content(chunk_size=None):
                            yield chunk
                except Exception as e:
                    yield f'data: {{"error": "LM Studio not reachable: {e}"}}\n\n'.encode()
            return Response(stream_with_context(gen()), mimetype='text/event-stream',
                            headers={'Cache-Control': 'no-cache', 'X-Accel-Buffering': 'no'})
        r = req.post(f'{LM}/chat',
                     json={'message': message, 'session_id': session_id, 'stream': False},
                     timeout=60)
        return jsonify(r.json())
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/assistant/reset', methods=['POST'])
def assistant_reset():
    return jsonify({'status': 'reset'})


# ── DB init ───────────────────────────────────────────────────────────────────
@app.cli.command('init-db')
def init_db():
    with app.app_context():
        db.create_all()
        print('✅ Tables created.')


if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)
