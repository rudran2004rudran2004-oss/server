from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class employee_detail(db.Model):
    __tablename__ = 'employee_detail'
    EmployeeID     = db.Column(db.String,  primary_key=True)
    Level          = db.Column(db.Text)
    role           = db.Column(db.Text)
    Department     = db.Column(db.Text)
    first_name     = db.Column(db.Text)
    last_name      = db.Column(db.Text)
    JoiningDate    = db.Column(db.Text)
    Account_Number = db.Column(db.String)
    Phone_Number   = db.Column(db.String)
    email          = db.Column(db.String)
    public_key     = db.Column(db.Text,    nullable=True)
    secret_key     = db.Column(db.Text,    nullable=True)


def _salary_model(table_name):
    attrs = {
        '__tablename__':          table_name,
        'EmployeeID':             db.Column(db.String,  primary_key=True),
        'basic':                  db.Column(db.Integer),
        'house_allowance':        db.Column(db.Integer),
        'fixed_allowance':        db.Column(db.Integer),
        'tax':                    db.Column(db.Integer),
        'deduction':              db.Column(db.String),
        'bonuse':                 db.Column(db.String),
        'stack_options':          db.Column(db.String),
        'net_salary':             db.Column(db.Integer),
        'gross_salary':           db.Column(db.Integer),
        'target_to_be_completed': db.Column(db.String),
        'targets_completed':      db.Column(db.String),
        'WorkingDays':            db.Column(db.Integer),
        'PresentDays':            db.Column(db.Integer),
    }
    return type(table_name, (db.Model,), attrs)


jan_2025 = _salary_model('January_2025')
feb_2025 = _salary_model('February_2025')
mar_2025 = _salary_model('March_2025')
apr_2025 = _salary_model('April_2025')
may_2025 = _salary_model('May_2025')
jun_2025 = _salary_model('June_2025')
jul_2025 = _salary_model('July_2025')
aug_2025 = _salary_model('August_2025')
sep_2025 = _salary_model('September_2025')
oct_2025 = _salary_model('October_2025')
nov_2025 = _salary_model('November_2025')
dec_2025 = _salary_model('December_2025')
