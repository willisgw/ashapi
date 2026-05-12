from flask import *
from functools import *
from werkzeug.security import *
import pymysql
from flask_cors import CORS
import os


app=Flask(__name__)
app.secret_key="super_secret_key"
CORS(app, supports_credentials=True, resources={r"/*": {"origins": "http://localhost:3000"}})
app.config['SESSION_COOKIE_SAMESITE'] = "Lax"
app.config['SESSION_COOKIE_SECURE'] = False
if not os.path.exists('static/images'):
    os.makedirs('static/images')
app.config['UPLOAD_FOLDER'] = 'static/images'

# api tracking
@app.before_request
def log_ip():
    ip=request.remote_addr
    route=request.path
    method=request.method
    useragent=request.headers.get("User-Agent")

    connection=pymysql.connect(host="localhost",user="root",password="",database="ashbuyers")

    cursor=connection.cursor()
    sql='insert into ip_logs(ip,route,method,useragent)values(%s,%s,%s,%s)'
    data=(ip,route,method,useragent)
    cursor.execute(sql,data)

    connection.commit()








def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if "user_id" not in session:
            return jsonify({"message": "Unauthorized"}), 401
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("is_admin"):
            return jsonify({"message": "Admin only"}), 403
        return f(*args, **kwargs)
    return decorated

@app.route("/api/get_logs")

def get_logs():
    connection=pymysql.connect(host="localhost",user="root",password="",database='ashbuyers')
    cursor=connection.cursor(pymysql.cursors.DictCursor)
    sql="select * from ip_logs"
    cursor.execute(sql)
    logs=cursor.fetchall()
    return jsonify(logs)


@app.route("/api/signup",methods=['POST'])
def signup():
    # user input
    username=request.form['username']
    email=request.form['email']
    password=request.form['password']
    phone=request.form['phone']
    FullName=request.form['FullName']

    hashed_password=generate_password_hash(password)

    # connect to sql
    connection=pymysql.connect(host="localhost",user="root",password="",database="ashbuyers")

    # create cursor
    cursor=connection.cursor()

    sql='insert into users(username,email,password,phone,FullName)values(%s,%s,%s,%s,%s)'

    # prepare the data
    data=(username,email,hashed_password,phone,FullName)

    # execute/run
    cursor.execute(sql,data)

    # commit
    connection.commit()
    


    return jsonify({"Message":"Thank you for joining","username":username})


@app.route("/api/login",methods=["POST"])
def login():

    # request user input
    email=request.form["email"]
    password=request.form["password"]

    # connect to database
    connection=pymysql.connect(host="localhost",user="root",password="",database="ashbuyers")

    # create a cursor
    cursor=connection.cursor(pymysql.cursors.DictCursor)

    # sql statement to check if user exists
    sql='select * from users where email=%s '

    #prepare data
    data=(email)
    cursor.execute(sql, (email,))

    # response
    if cursor.rowcount==0:
        return jsonify({'Message':"User not found"})
    
    user=cursor.fetchone()
    if check_password_hash(user['password'], password):
        session["user_id"]=user["user_id"]
        session["username"]=user["username"]
        user.pop("password",None)
        return jsonify({"message":"Login success"})
        
        
    else:
        return jsonify({"message":"Wrong credentials"})

@app.route("/api/request_agent", methods=["POST"])
@login_required
def request_agent():
    FullName = request.form["FullName"]
    email = request.form["email"]
    phone = request.form["phone"]

    connection = pymysql.connect(
        host="localhost",
        user="root",
        password="",
        database="ashbuyers"
    )

    cursor = connection.cursor()

    sql = """
    INSERT INTO agent_requests (FullName, email, phone)
    VALUES (%s, %s, %s)
    """

    data = (FullName, email, phone)
    cursor.execute(sql, data)
    connection.commit()

    return jsonify({"message": "Agent request submitted successfully"})

@app.route("/api/approve_agent/<int:request_id>", methods=["POST"])
@admin_required
def approve_agent(request_id):

    connection = pymysql.connect(
        host="localhost",
        user="root",
        password="",
        database="ashbuyers"
    )

    cursor = connection.cursor(pymysql.cursors.DictCursor)

    # get request data
    cursor.execute("SELECT * FROM agent_requests WHERE request_id=%s", (request_id,))
    req = cursor.fetchone()

    if not req:
        return jsonify({"message": "Request not found"}), 404

    # insert into agents table
    sql = "INSERT INTO agents (username, email, phone, FullName) VALUES (%s, %s, %s, %s)"
    data = (req["email"], req["email"], req["phone"], req["FullName"])
    cursor2 = connection.cursor()
    cursor2.execute(sql, data)

    # update request status
    cursor3 = connection.cursor()
    cursor3.execute(
        "UPDATE agent_requests SET status='approved' WHERE request_id=%s",
        (request_id,)
    )

    connection.commit()

    return jsonify({"message": "Agent approved successfully"})

# add agent
@app.route("/api/add_agent",methods=["POST"])
@admin_required
def add_agent():
    username=request.form['username']
    email=request.form['email']
    phone=request.form['phone']
    FullName=request.form['FullName']

    connection=pymysql.connect(host="localhost",user="root",password="",database="ashbuyers")

     # create cursor
    cursor=connection.cursor()

    sql='insert into agents(username,email,phone,FullName)values(%s,%s,%s,%s)'

    # prepare the data
    data=(username,email,phone,FullName)

    # execute/run
    cursor.execute(sql,data)

    # commit
    connection.commit()
    


    return jsonify({"Message":"Agent added successfully"})

@app.route("/api/reject_agent/<int:request_id>", methods=["POST"])
@admin_required
def reject_agent(request_id):

    connection = pymysql.connect(
        host="localhost",
        user="root",
        password="",
        database="ashbuyers"
    )

    cursor = connection.cursor()

    cursor.execute(
        "UPDATE agent_requests SET status='rejected' WHERE request_id=%s",
        (request_id,)
    )

    connection.commit()

    return jsonify({"message": "Request rejected"})
@app.route("/api/get_users")

def get_users():
    connection=pymysql.connect(host="localhost",user="root",password="",database='ashbuyers')
    cursor=connection.cursor(pymysql.cursors.DictCursor)
    sql="select * from users"
    cursor.execute(sql)
    users=cursor.fetchall()
    for user in users:
        user.pop("password", None)
        user.pop("user_id", None)
    return jsonify(users)

@app.route("/api/get_agents")

def get_agents():
    connection=pymysql.connect(host="localhost",user="root",password="",database='ashbuyers')
    cursor=connection.cursor(pymysql.cursors.DictCursor)
    sql="select * from agents"
    cursor.execute(sql)
    users=cursor.fetchall()
    for user in users:
        user.pop("agent_id", None)
    return jsonify(users)

# add product API
@app.route('/api/add_product',methods=["POST"])
@admin_required
def add_product():

    # request user input
    product_name=request.form['product_name']
    product_description=request.form['product_description']
    product_cost=request.form['product_cost']
    product_photo=request.files['product_photo']

    # extract image name
    filename=product_photo.filename
    photo_path=os.path.join(app.config['UPLOAD_FOLDER'],filename)
    product_photo.save(photo_path )

    # create connection
    connection=pymysql.connect(host='localhost',user='root',password="",database='ashbuyers')

    #create cursor
    cursor=connection.cursor()

    # SQL statement to insert the records
    sql='insert into product_details(product_name,product_description,product_cost,product_photo)values(%s,%s,%s,%s)'

    # prepare data
    data=(product_name,product_description,product_cost,filename)

    # execute/run
    cursor.execute(sql,data)

    # commit/save
    connection.commit()

    # response
    return jsonify({'Message':'product added succesfully'})

@app.route("/api/get_product")
@login_required
def get_products():
    connection=pymysql.connect(host="localhost",user="root",password="",database='ashbuyers')
    cursor=connection.cursor(pymysql.cursors.DictCursor)
    sql="select * from product_details"
    cursor.execute(sql)
    product=cursor.fetchall()
    return jsonify(product) 

@app.route("/api/delete_user/<email>",methods=['DELETE'])

def delete_user(email):
    connection=pymysql.connect(host="localhost",user="root",password="",database='ashbuyers')

    cursor = connection.cursor()

    sql = "DELETE FROM users WHERE email=%s"
    cursor.execute(sql, (email,))

    connection.commit()

    return jsonify({"Message": "User deleted successfully"})

@app.route("/api/delete_agent/<email>",methods=['DELETE'])
@admin_required
def delete_agent(email):
    connection=pymysql.connect(host="localhost",user="root",password="",database='ashbuyers')

    cursor = connection.cursor()

    sql = "DELETE FROM agents WHERE email=%s"
    cursor.execute(sql, (email,))

    connection.commit()

    return jsonify({"Message": "Agent deleted successfully"})

@app.route("/api/test_session")
def test_session():
    return jsonify(dict(session))

@app.route("/api/admin_login", methods=["POST"])
def admin_login():
    email = request.form.get("email")
    password = request.form.get("password")

    if not email or not password:
        return jsonify({"message": "Email and password are required"}), 400

    # Connect to the database
    connection = pymysql.connect(host="localhost", user="root", password="", database="ashbuyers")
    cursor = connection.cursor(pymysql.cursors.DictCursor)

    # Fetch user
    sql = "SELECT * FROM users WHERE email=%s AND is_admin=1"
    cursor.execute(sql, (email,))
    
    if cursor.rowcount == 0:
        return jsonify({"message": "Admin not found"}), 404

    user = cursor.fetchone()
    
    # Check password
    if check_password_hash(user['password'], password):
        # Set session
        session['user_id'] = user['user_id']
        session['username'] = user['username']
        session['is_admin'] = True

        # Remove password from response
        user.pop("password", None)
        
        return jsonify({"message": "Admin login successful", "username": user['username']})
    else:
        return jsonify({"message": "Wrong credentials"}), 401

@app.route("/api/logout", methods=["POST"])
@login_required  # ensures only logged-in users can log out
def logout():
    session.clear()  # removes all session data
    return jsonify({"message": "Logged out successfully"})

import os
import base64
import datetime
import requests
from flask import Flask, request, jsonify
from requests.auth import HTTPBasicAuth

CONSUMER_KEY = os.getenv("MPESA_CONSUMER_KEY")
CONSUMER_SECRET = os.getenv("MPESA_CONSUMER_SECRET")
PASSKEY = os.getenv("MPESA_PASSKEY")
BUSINESS_SHORT_CODE = os.getenv("MPESA_SHORTCODE", "174379")
CALLBACK_URL = os.getenv("MPESA_CALLBACK_URL")

token_data = {
    "access_token": None,
    "expires_at": datetime.datetime.now()
}

def get_access_token():
    global token_data

    if token_data["access_token"] and token_data["expires_at"] > datetime.datetime.now():
        return token_data["access_token"]

    auth_url = "https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials"

    r = requests.get(auth_url, auth=HTTPBasicAuth(CONSUMER_KEY, CONSUMER_SECRET), timeout=10)
    data = r.json()

    access_token = data.get("access_token")

    if not access_token:
        raise Exception("Failed to get access token")

    # cache token for 50 minutes
    token_data["access_token"] = access_token
    token_data["expires_at"] = datetime.datetime.now() + datetime.timedelta(minutes=50)

    return access_token


def format_phone(phone):
    phone = phone.strip()

    if phone.startswith("0"):
        return "254" + phone[1:]
    elif phone.startswith("+"):
        return phone[1:]
    return phone


@app.route('/api/mpesa_payment', methods=['POST'])
def mpesa_payment():
    try:
        amount = request.form.get('amount')
        phone = request.form.get('phone')

        if not amount or not phone:
            return jsonify({"message": "Phone and amount required"}), 400

        phone = format_phone(phone)
        amount = int(amount)

        access_token = get_access_token()

        timestamp = datetime.datetime.now().strftime('%Y%m%d%H%M%S')

        password = base64.b64encode(
            (BUSINESS_SHORT_CODE + PASSKEY + timestamp).encode()
        ).decode('utf-8')

        payload = {
            "BusinessShortCode": BUSINESS_SHORT_CODE,
            "Password": password,
            "Timestamp": timestamp,
            "TransactionType": "CustomerPayBillOnline",
            "Amount": amount,
            "PartyA": phone,
            "PartyB": BUSINESS_SHORT_CODE,
            "PhoneNumber": phone,
            "CallBackURL": CALLBACK_URL,
            "AccountReference": "MyStore",
            "TransactionDesc": "Payment"
        }

        headers = {
            "Authorization": f"Bearer {access_token}",
            "Content-Type": "application/json"
        }

        url = "https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest"

        response = requests.post(url, json=payload, headers=headers, timeout=10)
        res_json = response.json()

        return jsonify({
            "message": "STK push initiated",
            "response": res_json
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# =========================
# CALLBACK URL (IMPORTANT)
# =========================
@app.route('/api/mpesa/callback', methods=['POST'])
def mpesa_callback():
    try:
        data = request.get_json()

        # Extract STK callback data
        stk_callback = data.get("Body", {}).get("stkCallback", {})

        result_code = stk_callback.get("ResultCode")
        result_desc = stk_callback.get("ResultDesc")
        checkout_id = stk_callback.get("CheckoutRequestID")

        # Success
        if result_code == 0:
            items = stk_callback.get("CallbackMetadata", {}).get("Item", [])

            amount = next((x["Value"] for x in items if x["Name"] == "Amount"), None)
            mpesa_code = next((x["Value"] for x in items if x["Name"] == "MpesaReceiptNumber"), None)
            phone = next((x["Value"] for x in items if x["Name"] == "PhoneNumber"), None)

            print("PAYMENT SUCCESS:")
            print(amount, mpesa_code, phone)

            # TODO: Save to database here

        else:
            print("PAYMENT FAILED:", result_desc)

        return jsonify({"ResultCode": 0, "ResultDesc": "Accepted"})

    except Exception as e:
        print("Callback error:", str(e))
        return jsonify({"ResultCode": 0, "ResultDesc": "Error handled"})


app.run(debug=True)
