"""
Telecom Customer Intelligence Agent - Synthetic Data Generator
================================================================
Run this script to create the telecom_intelligence.db SQLite database.
Usage: python data/generate_data.py
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
import sqlite3
import os

np.random.seed(42)
random.seed(42)

NUM_CUSTOMERS = 5000
DATE_START = datetime(2023, 1, 1)
DATE_END = datetime(2025, 1, 31)

# Determine output path (project root)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
DB_PATH = os.path.join(PROJECT_ROOT, "telecom_intelligence.db")

# ============================================================
# 1. PLANS TABLE
# ============================================================
plans_data = {
    'plan_id': ['P001', 'P002', 'P003', 'P004', 'P005', 'P006', 'P007'],
    'plan_name': ['Essentials', 'Go5G', 'Go5G Plus', 'Go5G Next',
                  'Business Unlimited', 'Senior Essentials', 'Prepaid Basic'],
    'monthly_cost': [60.0, 75.0, 90.0, 100.0, 85.0, 45.0, 30.0],
    'data_limit_gb': [50, 100, -1, -1, 100, 50, 10],
    'plan_type': ['postpaid']*6 + ['prepaid'],
    'has_hotspot': [False, True, True, True, True, False, False],
    'has_streaming': [False, False, True, True, False, False, False],
    'international_included': [False, False, True, True, False, False, False]
}
plans_df = pd.DataFrame(plans_data)

# ============================================================
# 2. CUSTOMERS TABLE
# ============================================================
first_names = ['James','Mary','Robert','Patricia','John','Jennifer','Michael','Linda',
    'David','Elizabeth','William','Barbara','Richard','Susan','Joseph','Jessica',
    'Thomas','Sarah','Christopher','Karen','Daniel','Lisa','Matthew','Nancy',
    'Anthony','Betty','Mark','Margaret','Donald','Sandra','Steven','Ashley',
    'Andrew','Kimberly','Paul','Emily','Joshua','Donna','Kenneth','Michelle',
    'Amir','Priya','Wei','Fatima','Carlos','Yuki','Raj','Sofia','Omar','Mei']
last_names = ['Smith','Johnson','Williams','Brown','Jones','Garcia','Miller','Davis',
    'Rodriguez','Martinez','Hernandez','Lopez','Gonzalez','Wilson','Anderson',
    'Thomas','Taylor','Moore','Jackson','Martin','Lee','Perez','Thompson',
    'White','Harris','Sanchez','Clark','Ramirez','Lewis','Robinson',
    'Patel','Kim','Chen','Shah','Singh','Nguyen','Ali','Khan','Park','Wu']
states = ['CA','TX','FL','NY','IL','PA','OH','GA','NC','MI','NJ','VA','WA','AZ','MA',
    'TN','IN','MO','MD','WI','CO','MN','SC','AL','LA','KY','OR','OK','CT','NV']
cities_by_state = {
    'CA': ['Los Angeles','San Francisco','San Diego','Sacramento'],
    'TX': ['Houston','Dallas','Austin','San Antonio'],
    'FL': ['Miami','Orlando','Tampa','Jacksonville'],
    'NY': ['New York','Buffalo','Albany','Rochester'],
    'IL': ['Chicago','Springfield','Naperville','Rockford'],
    'PA': ['Philadelphia','Pittsburgh','Allentown','Erie'],
    'OH': ['Columbus','Cleveland','Cincinnati','Dayton'],
    'GA': ['Atlanta','Savannah','Augusta','Macon'],
    'NC': ['Charlotte','Raleigh','Durham','Greensboro'],
    'MI': ['Detroit','Grand Rapids','Ann Arbor','Lansing'],
}
for s in states:
    if s not in cities_by_state:
        cities_by_state[s] = [f'{s} City 1', f'{s} City 2', f'{s} City 3']

segments = ['High Value','Mid Value','Low Value','New Customer']
segment_weights = [0.15, 0.40, 0.30, 0.15]
credit_tiers = ['Excellent','Good','Fair','Poor']
credit_weights = [0.25, 0.35, 0.25, 0.15]
channels = ['Retail Store','Online','Telesales','Dealer','App']
channel_weights = [0.30, 0.35, 0.10, 0.10, 0.15]

customers = []
for i in range(NUM_CUSTOMERS):
    cust_id = f'CUST{str(i+1).zfill(6)}'
    state = random.choice(states)
    city = random.choice(cities_by_state[state])
    segment = np.random.choice(segments, p=segment_weights)
    credit_tier = np.random.choice(credit_tiers, p=credit_weights)
    if segment == 'New Customer': tenure = random.randint(1, 12)
    elif segment == 'Low Value': tenure = random.randint(3, 36)
    elif segment == 'Mid Value': tenure = random.randint(6, 60)
    else: tenure = random.randint(12, 96)
    signup_date = DATE_END - timedelta(days=tenure * 30)
    if segment == 'High Value':
        num_lines = random.choices([1,2,3,4,5], weights=[0.05,0.15,0.30,0.30,0.20])[0]
    elif segment == 'Mid Value':
        num_lines = random.choices([1,2,3,4], weights=[0.20,0.35,0.30,0.15])[0]
    else:
        num_lines = random.choices([1,2,3], weights=[0.50,0.35,0.15])[0]
    if segment == 'High Value': plan_id = np.random.choice(['P003','P004'], p=[0.4,0.6])
    elif segment == 'Mid Value': plan_id = np.random.choice(['P002','P003','P005'], p=[0.4,0.35,0.25])
    elif segment == 'New Customer': plan_id = np.random.choice(['P001','P002','P007'], p=[0.3,0.4,0.3])
    else: plan_id = np.random.choice(['P001','P006','P007'], p=[0.4,0.3,0.3])
    customers.append({
        'customer_id': cust_id, 'first_name': random.choice(first_names),
        'last_name': random.choice(last_names), 'age': random.randint(18,75),
        'state': state, 'city': city, 'segment': segment, 'credit_tier': credit_tier,
        'tenure_months': tenure, 'signup_date': signup_date.strftime('%Y-%m-%d'),
        'num_lines': num_lines, 'plan_id': plan_id,
        'acquisition_channel': np.random.choice(channels, p=channel_weights),
        'autopay_enrolled': random.choices([True,False], weights=[0.6,0.4])[0],
        'paperless_billing': random.choices([True,False], weights=[0.7,0.3])[0],
        'is_active': True
    })
customers_df = pd.DataFrame(customers)

# ============================================================
# 3-7. REMAINING TABLES (billing, payments, collections, interactions, churn)
# ============================================================
print("Generating billing records...")
billing_records = []
bill_id = 1
for _, cust in customers_df.iterrows():
    plan_cost = plans_df[plans_df['plan_id']==cust['plan_id']]['monthly_cost'].values[0]
    base_cost = plan_cost * cust['num_lines']
    signup = datetime.strptime(cust['signup_date'], '%Y-%m-%d')
    current = max(signup, DATE_START)
    while current <= DATE_END:
        overage = random.choices([0,5,10,15,25], weights=[0.70,0.12,0.08,0.05,0.05])[0]
        taxes = round(base_cost * random.uniform(0.06,0.12), 2)
        device_payment = round(random.uniform(15,45),2) if random.random()<0.4 else 0
        autopay_discount = -5.0*cust['num_lines'] if cust['autopay_enrolled'] else 0
        months_since = (current.year-signup.year)*12 + current.month-signup.month
        promo = -round(random.uniform(10,30),2) if months_since<=12 and random.random()<0.3 else 0
        total = round(max(base_cost+overage+taxes+device_payment+autopay_discount+promo, 0), 2)
        billing_records.append({
            'bill_id': f'BILL{str(bill_id).zfill(8)}', 'customer_id': cust['customer_id'],
            'billing_date': current.strftime('%Y-%m-%d'), 'billing_month': current.strftime('%Y-%m'),
            'base_charges': round(base_cost,2), 'overage_charges': overage, 'taxes_fees': taxes,
            'device_payment': device_payment, 'autopay_discount': autopay_discount,
            'promo_discount': promo, 'total_amount': total,
            'due_date': (current+timedelta(days=21)).strftime('%Y-%m-%d')
        })
        bill_id += 1
        current = current.replace(year=current.year+1, month=1) if current.month==12 else current.replace(month=current.month+1)
billing_df = pd.DataFrame(billing_records)

print("Generating payment records...")
payment_records = []
pay_id = 1
for _, bill in billing_df.iterrows():
    cust = customers_df[customers_df['customer_id']==bill['customer_id']].iloc[0]
    due_date = datetime.strptime(bill['due_date'], '%Y-%m-%d')
    credit = cust['credit_tier']
    cfg = {'Excellent':(0.98,-10,2,0.02), 'Good':(0.93,-5,7,0.05),
           'Fair':(0.82,-2,21,0.12), 'Poor':(0.65,0,45,0.20)}
    pay_prob, d_min, d_max, partial_prob = cfg[credit]
    if random.random() < pay_prob:
        days_offset = random.randint(d_min, d_max)
        if random.random() < partial_prob:
            amt = round(bill['total_amount']*random.uniform(0.3,0.8), 2)
            status = 'partial'
        else:
            amt = bill['total_amount']; status = 'paid'
        method = 'autopay' if cust['autopay_enrolled'] and random.random()<0.8 else \
            np.random.choice(['credit_card','debit_card','bank_transfer','autopay','cash'],
                           p=[0.25,0.20,0.15,0.30,0.10])
        payment_records.append({
            'payment_id': f'PAY{str(pay_id).zfill(8)}', 'bill_id': bill['bill_id'],
            'customer_id': bill['customer_id'],
            'payment_date': (due_date+timedelta(days=days_offset)).strftime('%Y-%m-%d'),
            'amount_paid': amt, 'payment_method': method, 'payment_status': status,
            'days_past_due': max(0, days_offset)
        })
        pay_id += 1
payments_df = pd.DataFrame(payment_records)

print("Generating collections records...")
collections_records = []
coll_id = 1
paid_bills = set(payments_df[payments_df['payment_status']=='paid']['bill_id'].values)
all_bills = set(billing_df['bill_id'].values)
late_pays = payments_df[payments_df['days_past_due']>14]
partial_pays = payments_df[payments_df['payment_status']=='partial']
delinquent = (all_bills-paid_bills)|set(late_pays['bill_id'].values)|set(partial_pays['bill_id'].values)
actions_map = {
    'precollect': ['SMS Reminder','Email Reminder','Push Notification','IVR Call','No Action'],
    'early_collect': ['Agent Call','SMS Warning','Email Warning','Payment Plan Offer','Digital Self-Service'],
    'late_collect': ['Collections Call','Final Notice Letter','Payment Arrangement','Settlement Offer','Skip Trace']
}
dispositions = ['Promise to Pay','Payment Made','No Contact','Refused to Pay',
                'Wrong Number','Dispute Filed','Payment Plan Setup','Voicemail']
for bv in list(delinquent)[:3000]:
    bill = billing_df[billing_df['bill_id']==bv].iloc[0]
    cust = customers_df[customers_df['customer_id']==bill['customer_id']].iloc[0]
    due = datetime.strptime(bill['due_date'], '%Y-%m-%d')
    strat = np.random.choice(['Champion','Challenger'], p=[0.6,0.4])
    amt = bill['total_amount']
    pr = payments_df[payments_df['bill_id']==bv]
    if len(pr)>0: amt = bill['total_amount']-pr.iloc[0]['amount_paid']
    for stage, prob, d_range, c_ch, c_cl, r_ch, r_cl in [
        ('precollect',0.8,(1,15),0.65,0.55,0.45,0.35),
        ('early_collect',0.5,(15,45),0.60,0.50,0.40,0.30),
        ('late_collect',0.25,(45,90),0.46,0.46,0.25,0.25)]:
        if random.random()<prob:
            ad = due+timedelta(days=random.randint(*d_range))
            cp = c_ch if strat=='Champion' else c_cl
            rp = r_ch if strat=='Champion' else r_cl
            contacted = random.random()<cp
            collections_records.append({
                'collection_id': f'COLL{str(coll_id).zfill(8)}',
                'customer_id': bill['customer_id'], 'bill_id': bv, 'stage': stage,
                'strategy': strat, 'action_taken': random.choice(actions_map[stage]),
                'action_date': ad.strftime('%Y-%m-%d'), 'days_past_due': (ad-due).days,
                'amount_outstanding': round(max(amt*random.uniform(0.3,1.0),0),2),
                'contacted': contacted,
                'disposition': random.choice(dispositions) if contacted else 'No Contact',
                'resolved': random.random()<rp if contacted else False,
                'segment': cust['segment'], 'credit_tier': cust['credit_tier']
            })
            coll_id += 1
collections_df = pd.DataFrame(collections_records)

print("Generating interaction records...")
int_records = []
int_id = 1
reasons = ['billing_inquiry','payment_issue','plan_change','technical_support',
    'device_upgrade','account_inquiry','complaint','cancellation_request',
    'new_line_addition','international_roaming','promo_inquiry','coverage_issue']
for _, cust in customers_df.iterrows():
    n = random.randint(3,15) if cust['segment']=='High Value' else \
        random.randint(2,10) if cust['segment']=='Mid Value' else random.randint(1,8)
    signup = datetime.strptime(cust['signup_date'], '%Y-%m-%d')
    for _ in range(n):
        d = signup + timedelta(days=random.randint(0, max((DATE_END-signup).days,1)))
        reason = random.choice(reasons)
        ch = random.choice(['call','chat','store_visit','app','email'])
        if reason in ['complaint','cancellation_request','coverage_issue']:
            sat = np.random.choice([1,2,3,4,5], p=[0.20,0.30,0.25,0.15,0.10])
        elif cust['segment']=='High Value':
            sat = np.random.choice([1,2,3,4,5], p=[0.05,0.10,0.20,0.35,0.30])
        else:
            sat = np.random.choice([1,2,3,4,5], p=[0.10,0.15,0.30,0.25,0.20])
        ht = random.randint(3,35) if ch=='call' else random.randint(5,45) if ch=='chat' \
            else random.randint(10,60) if ch=='store_visit' else random.randint(1,10)
        int_records.append({
            'interaction_id': f'INT{str(int_id).zfill(8)}', 'customer_id': cust['customer_id'],
            'interaction_date': d.strftime('%Y-%m-%d'), 'interaction_type': ch, 'reason': reason,
            'satisfaction_score': sat, 'handle_time_minutes': ht,
            'first_call_resolution': random.choices([True,False], weights=[0.72,0.28])[0],
            'agent_id': f'AGT{random.randint(100,500)}'
        })
        int_id += 1
interactions_df = pd.DataFrame(int_records)

print("Generating churn events...")
churn_records = []
churn_reasons = ['competitor_offer','price_dissatisfaction','poor_coverage',
    'poor_service','relocation','financial_hardship','contract_end',
    'device_dissatisfaction','better_deal_elsewhere']
churn_idx = np.random.choice(NUM_CUSTOMERS, size=int(NUM_CUSTOMERS*0.12), replace=False)
cid = 1
for idx in churn_idx:
    cust = customers_df.iloc[idx]
    signup = datetime.strptime(cust['signup_date'], '%Y-%m-%d')
    md = (DATE_END-signup).days
    if md<=30: continue
    cd = signup+timedelta(days=random.randint(30,md))
    reason = np.random.choice(churn_reasons)
    pc = plans_df[plans_df['plan_id']==cust['plan_id']]['monthly_cost'].values[0]
    churn_records.append({
        'churn_id': f'CHN{str(cid).zfill(6)}', 'customer_id': cust['customer_id'],
        'churn_date': cd.strftime('%Y-%m-%d'), 'churn_reason': reason,
        'monthly_revenue_lost': round(pc*cust['num_lines'],2),
        'tenure_at_churn': (cd-signup).days//30,
        'was_in_collections': cust['customer_id'] in collections_df['customer_id'].values,
        'last_satisfaction_score': random.randint(1,4),
        'win_back_eligible': random.choices([True,False], weights=[0.4,0.6])[0]
    })
    cid += 1
    customers_df.loc[customers_df['customer_id']==cust['customer_id'], 'is_active'] = False
churn_df = pd.DataFrame(churn_records)

# ============================================================
# SAVE TO SQLITE
# ============================================================
print(f"\nSaving database to: {DB_PATH}")
if os.path.exists(DB_PATH): os.remove(DB_PATH)
conn = sqlite3.connect(DB_PATH)
for name, df in [('plans',plans_df),('customers',customers_df),('billing',billing_df),
    ('payments',payments_df),('collections',collections_df),('interactions',interactions_df),
    ('churn_events',churn_df)]:
    df.to_sql(name, conn, index=False, if_exists='replace')
for idx_sql in [
    'CREATE INDEX idx_cust_id ON customers(customer_id)',
    'CREATE INDEX idx_bill_cust ON billing(customer_id)',
    'CREATE INDEX idx_pay_cust ON payments(customer_id)',
    'CREATE INDEX idx_coll_cust ON collections(customer_id)',
    'CREATE INDEX idx_int_cust ON interactions(customer_id)',
    'CREATE INDEX idx_churn_cust ON churn_events(customer_id)',
    'CREATE INDEX idx_coll_stage ON collections(stage)',
    'CREATE INDEX idx_coll_strategy ON collections(strategy)',
]:
    conn.execute(idx_sql)
conn.commit()
conn.close()

print("\n✅ Database created successfully!")
print(f"  Plans:        {len(plans_df):>8,} rows")
print(f"  Customers:    {len(customers_df):>8,} rows")
print(f"  Billing:      {len(billing_df):>8,} rows")
print(f"  Payments:     {len(payments_df):>8,} rows")
print(f"  Collections:  {len(collections_df):>8,} rows")
print(f"  Interactions: {len(interactions_df):>8,} rows")
print(f"  Churn Events: {len(churn_df):>8,} rows")
