"""25 jobs with the answer key and a strict automatic check in code. Each check(text) -> bool."""
import json, re, sqlite3, datetime as dt

def parse_json(text):
    t = text.strip()
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", t, flags=re.S).strip()
    try:
        return json.loads(t)
    except Exception:
        return None

def last_number(text):
    m = re.findall(r"ANSWER:\s*(-?[\d,]*\.?\d+)", text)
    return float(m[-1].replace(",", "")) if m else None

def eq_str(a, b): return isinstance(a, str) and a.strip().lower() == b.lower()

JSON_RULE = "\n\nReturn only a JSON object with exactly these keys, no other text: "
JOBS = []
def job(jid, kind, prompt, check): JOBS.append(dict(id=jid, kind=kind, prompt=prompt, check=check))

# ---- 5 extraction jobs
def ex1(t):
    j = parse_json(t); return bool(j) and set(j) == {"customer","order_id","quantity","unit_price_inr","city","pincode"} and eq_str(j["customer"],"Priya Sharma") and j["order_id"]=="A-1042" and j["quantity"]==2 and j["unit_price_inr"]==499 and eq_str(j["city"],"Pune") and str(j["pincode"])=="411001"
job("e1","extract","Text: \"ord #A-1042 -- placed by priya sharma on 3rd Nov, 2 x USB-C cable @ Rs.499 each. Pls ship 2 Pune 411001\"" + JSON_RULE + "customer (string, title case), order_id (string), quantity (integer), unit_price_inr (integer), city (string), pincode (string).", ex1)
def ex2(t):
    j = parse_json(t); return bool(j) and set(j) == {"vendor","invoice_no","total","currency","due_date"} and eq_str(j["vendor"],"Northwind Traders") and str(j["invoice_no"])=="INV-2291" and j["total"]==1349.5 and j["currency"]=="EUR" and j["due_date"]=="2026-12-15"
job("e2","extract","Text: \"Invoice INV-2291 from Northwind Traders. Amount due: EUR 1,349.50 (incl. tax). Payment due 15 December 2026. Thank you for your business!\"" + JSON_RULE + "vendor (string), invoice_no (string), total (number), currency (3-letter code), due_date (YYYY-MM-DD).", ex2)
def ex3(t):
    j = parse_json(t); return bool(j) and set(j) == {"date","start_time","attendees"} and j["date"]=="2026-11-09" and j["start_time"]=="14:30" and isinstance(j["attendees"],list) and sorted(x.lower() for x in j["attendees"])==["asha","dev","meera"]
job("e3","extract","Text: \"Sync moved to Mon 9 Nov 2026, 2.30pm. Asha, Dev and Meera will join. Ravi is on leave.\"" + JSON_RULE + "date (YYYY-MM-DD), start_time (24-hour HH:MM), attendees (list of first names, only people who will join).", ex3)
def ex4(t):
    j = parse_json(t); return bool(j) and set(j) == {"flight","from","to","departure_time"} and j["flight"]=="AI-505" and j["from"]=="BLR" and j["to"]=="DEL" and j["departure_time"]=="06:45"
job("e4","extract","Text: \"Your flight AI 505 from Bengaluru (BLR) to New Delhi (DEL) departs at 6:45 AM. Check-in closes 60 minutes before.\"" + JSON_RULE + "flight (string like AI-505), from (airport code), to (airport code), departure_time (24-hour HH:MM).", ex4)
def ex5(t):
    j = parse_json(t); return bool(j) and set(j) == {"brand","model","storage_gb","price_usd"} and eq_str(j["brand"],"Zentra") and eq_str(j["model"],"Nova X2") and j["storage_gb"]==256 and j["price_usd"]==649
job("e5","extract","Text: \"NEW!! Zentra Nova X2 smartphone, 256GB, midnight blue - only $649 (was $729). Free case included.\"" + JSON_RULE + "brand (string), model (string), storage_gb (integer), price_usd (integer, the current price).", ex5)

# ---- 5 classification jobs
LAB = "Classify this customer message into exactly one label from: billing, technical, shipping, account, other.\nReply with the label only, in lowercase, nothing else.\n\nMessage: "
def cl(label): return lambda t: t.strip().strip(".").lower() == label
job("k1","classify",LAB+"\"I was charged twice for my subscription this month, please refund one.\"", cl("billing"))
job("k2","classify",LAB+"\"The app crashes every time I open the camera screen on Android 14.\"", cl("technical"))
job("k3","classify",LAB+"\"My parcel says delivered but nothing arrived at my door.\"", cl("shipping"))
job("k4","classify",LAB+"\"I forgot my password and the reset email never comes.\"", cl("account"))
job("k5","classify",LAB+"\"Do you have any openings for a summer internship?\"", cl("other"))

# ---- 5 arithmetic word problems
ANS = "\n\nShow short working, then end with a final line exactly like: ANSWER: <number>"
def num(x, tol=1e-6): return lambda t: (last_number(t) is not None) and abs(last_number(t) - x) < tol
job("a1","arith","Pens cost 12 rupees each and notebooks cost 45 rupees each. Rina buys 7 pens and 4 notebooks and gets a 10% discount on the total. How many rupees does she pay (give 2 decimals)?"+ANS, num((7*12+4*45)*0.9, 0.005))
job("a2","arith","A tank holds 1200 litres. It starts with 150 litres. A pump adds 45 litres per minute while a leak removes 15 litres per minute. How many minutes until the tank is exactly full?"+ANS, num((1200-150)/(45-15)))
job("a3","arith","A car drives at 60 km/h for 2 hours 30 minutes, then at 80 km/h for 45 minutes. How many kilometres does it travel in total?"+ANS, num(60*2.5+80*0.75))
job("a4","arith","A price of 800 rises by 25%, then the new price falls by 20%. What is the final price?"+ANS, num(800*1.25*0.8, 0.005))
job("a5","arith","3 workers build a wall in 8 days. All workers work at the same rate. How many days would 4 workers need?"+ANS, num(3*8/4))

# ---- 4 date jobs
DATE = "\n\nReply with only the answer, nothing else."
d1 = (dt.date(2026,11,20)+dt.timedelta(days=100)).isoformat()
job("d1","date","What is the date 100 days after 2026-11-20? Format: YYYY-MM-DD."+DATE, lambda t: t.strip().strip(".")==d1)
wd = dt.date(2026,12,25).strftime("%A")
job("d2","date","Which day of the week is 2026-12-25? Give the full English day name."+DATE, lambda t: t.strip().strip(".").lower()==wd.lower())
d3 = (dt.date(2026,9,2)-dt.date(2026,3,15)).days
job("d3","date","How many days are there from 2026-03-15 to 2026-09-02 (the end date minus the start date)? Give a number only."+DATE, lambda t: t.strip().strip(".")==str(d3))
job("d4","date","What is the last day of the month that is 3 months after 2026-11-30? Format: YYYY-MM-DD."+DATE, lambda t: t.strip().strip(".")=="2027-02-28")

# ---- 3 SQL jobs, run on a tiny sqlite db
SCHEMA = """CREATE TABLE employees(id INTEGER, name TEXT, dept TEXT, salary INTEGER);
CREATE TABLE orders(id INTEGER, customer TEXT, amount REAL, status TEXT);
INSERT INTO employees VALUES (1,'Anil','eng',120000),(2,'Bela','eng',95000),(3,'Chen','ops',70000),(4,'Dina','eng',130000),(5,'Evan','ops',82000),(6,'Faye','hr',65000),(7,'Gus','hr',72000),(8,'Hari','sales',90000);
INSERT INTO orders VALUES (1,'zed',100.0,'done'),(2,'zed',50.5,'done'),(3,'amy',75.0,'done'),(4,'amy',20.0,'cancelled'),(5,'bob',300.0,'done'),(6,'bob',10.0,'done'),(7,'bob',40.0,'done'),(8,'cat',60.0,'cancelled');"""
SQL_HEAD = "SQLite schema:\nemployees(id INTEGER, name TEXT, dept TEXT, salary INTEGER)\norders(id INTEGER, customer TEXT, amount REAL, status TEXT)\n\nWrite ONE SQLite SELECT query for this task. Return only the SQL, no explanation, no markdown fence.\n\nTask: "
def run_sql(sql):
    sql = re.sub(r"^```(?:sql)?\s*|\s*```$", "", sql.strip(), flags=re.S).strip().rstrip(";")
    if not re.match(r"(?is)^(select|with)\b", sql) or ";" in sql: return None
    con = sqlite3.connect(":memory:"); con.executescript(SCHEMA)
    try:
        return [tuple(round(v,2) if isinstance(v,float) else v for v in r) for r in con.execute(sql).fetchall()]
    except Exception:
        return None
    finally: con.close()
def ref(sql):
    con = sqlite3.connect(":memory:"); con.executescript(SCHEMA)
    return [tuple(round(v,2) if isinstance(v,float) else v for v in r) for r in con.execute(sql).fetchall()]
K1 = ref("SELECT name FROM employees WHERE dept='eng' AND salary>100000 ORDER BY name")
K2 = ref("SELECT dept, SUM(salary) FROM employees GROUP BY dept ORDER BY SUM(salary) DESC LIMIT 1")
K3 = ref("SELECT customer, SUM(amount) FROM orders WHERE status='done' GROUP BY customer HAVING COUNT(*)>1 ORDER BY SUM(amount) DESC")
assert K1==[('Anil',),('Dina',)] and K2==[('eng',345000)] and K3==[('bob',350.0),('zed',150.5)], (K1,K2,K3)
job("s1","sql",SQL_HEAD+"names of employees in the eng department earning more than 100000, ordered by name. One column: name.", lambda t: run_sql(t)==K1)
job("s2","sql",SQL_HEAD+"the department with the highest total salary. Two columns: dept, total_salary. One row.", lambda t: run_sql(t)==K2)
job("s3","sql",SQL_HEAD+"for customers with more than one order whose status is 'done', give customer and the sum of those done orders' amounts, highest sum first. Two columns: customer, total.", lambda t: run_sql(t)==K3)

# ---- 3 summary jobs: word limit + required keywords
def summ(limit, kws):
    def c(t):
        w = re.findall(r"\S+", t.strip())
        return 0 < len(w) <= limit and all(k in t.lower() for k in kws)
    return c
SUM = "Summarise the text in at most {n} words. Reply with the summary only.\n\nText: "
job("m1","summary",SUM.format(n=30)+"\"The city council voted 7 to 2 on Tuesday to approve a new bike lane network covering 40 kilometres. Construction starts in March and is expected to cost 12 million dollars. Supporters say it will cut traffic deaths; opponents worry about lost parking.\"", summ(30, ["bike","40","march"]))
job("m2","summary",SUM.format(n=25)+"\"A study of 2,000 adults found that people who walked at least 7,000 steps a day had a 50 percent lower risk of early death than those who walked fewer than 4,000 steps. The benefit levelled off beyond 10,000 steps. Researchers said any increase in daily walking helps.\"", summ(25, ["7,000","50","10,000"]))
job("m3","summary",SUM.format(n=30)+"\"Acme Corp said on Monday it will lay off 8 percent of its workforce, about 600 employees, as it shifts spending to artificial intelligence. The company expects to save 90 million dollars a year. Affected staff will receive 16 weeks of severance pay.\"", summ(30, ["8","600","severance"]))
assert len(JOBS) == 25
NOISE_IDS = ["e1", "a2", "d1", "s2", "m1"]
