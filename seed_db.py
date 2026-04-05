"""
Run once after deploy:  python seed_db.py
Creates sample employees and 12 months of salary data for testing.
"""
import os, random
from datetime import date
from app import app, db
from models import (employee_detail,
                    jan_2025, feb_2025, mar_2025, apr_2025, may_2025, jun_2025,
                    jul_2025, aug_2025, sep_2025, oct_2025, nov_2025, dec_2025)

monthly = [jan_2025, feb_2025, mar_2025, apr_2025, may_2025, jun_2025,
           jul_2025, aug_2025, sep_2025, oct_2025, nov_2025, dec_2025]

DEPTS   = ['Engineering','Finance','HR','Marketing','Sales']
ROLES   = ['Software Engineer','Financial Analyst','HR Manager','Brand Manager','Sales Lead']
LEVELS  = ['L1','L2','L3','L4','L5']
FNAMES  = ['Aarav','Priya','Rahul','Sneha','Vikram','Ananya','Rohan','Kavya','Arjun','Meera']
LNAMES  = ['Kumar','Sharma','Patel','Singh','Reddy','Nair','Iyer','Joshi','Gupta','Mehta']

def seed():
    with app.app_context():
        db.create_all()
        if employee_detail.query.count() > 0:
            print('Already seeded — skipping.')
            return

        print('Seeding 50 demo employees …')
        for i in range(1, 51):
            fn = random.choice(FNAMES)
            ln = random.choice(LNAMES)
            eid = f'EMP{i:05d}'
            emp = employee_detail(
                EmployeeID     = eid,
                Level          = random.choice(LEVELS),
                role           = random.choice(ROLES),
                Department     = random.choice(DEPTS),
                first_name     = fn,
                last_name      = ln,
                JoiningDate    = str(date(random.randint(2018,2023), random.randint(1,12), random.randint(1,28))),
                Account_Number = str(random.randint(1000000000, 9999999999)),
                Phone_Number   = f'+91-{random.randint(7000000000, 9999999999)}',
                email          = f'{fn.lower()}.{ln.lower()}{i}@mnccorp.com',
            )
            db.session.add(emp)

            basic = random.randint(40_000, 150_000)
            for Model in monthly:
                hra  = int(basic * 0.4)
                fa   = int(basic * 0.2)
                tax  = int(basic * 0.1)
                ded  = int(basic * 0.05)
                bon  = int(basic * 0.08)
                net  = basic + hra + fa + bon - tax - ded
                gross= basic + hra + fa + bon
                db.session.add(Model(
                    EmployeeID             = eid,
                    basic                  = basic,
                    house_allowance        = hra,
                    fixed_allowance        = fa,
                    tax                    = tax,
                    deduction              = str(ded),
                    bonuse                 = str(bon),
                    stack_options          = '0',
                    net_salary             = net,
                    gross_salary           = gross,
                    target_to_be_completed = str(random.randint(5, 20)),
                    targets_completed      = str(random.randint(3, 20)),
                    WorkingDays            = 26,
                    PresentDays            = random.randint(20, 26),
                ))

        db.session.commit()
        print(f'✅ Seeded 50 employees with 12 months each.')
        print('   Login: username=EMP00001  password=EMP00001')

if __name__ == '__main__':
    seed()
