# mpesa.py
import os, requests
from dotenv import load_dotenv
load_dotenv()

def daraja_stk_push(phone, amount, account_reference, transaction_desc, callback_url):
    consumer_key = os.getenv("MPESA_CONSUMER_KEY")
    consumer_secret = os.getenv("MPESA_CONSUMER_SECRET")
    if not consumer_key or not consumer_secret:
        print("Daraja credentials missing")
        return {"error":"missing credentials"}
    auth = (consumer_key, consumer_secret)
    r = requests.get("https://sandbox.safaricom.co.ke/oauth/v1/generate?grant_type=client_credentials", auth=auth)
    token = r.json().get('access_token')
    url = "https://sandbox.safaricom.co.ke/mpesa/stkpush/v1/processrequest"
    headers = {"Authorization": f"Bearer {token}"}
    payload = {"BusinessShortCode": "174379", "Password": "BASE64(PARTS)", "Timestamp": "YYYYMMDDHHMMSS",
               "TransactionType": "CustomerPayBillOnline", "Amount": amount, "PartyA": phone, "PartyB": "174379",
               "PhoneNumber": phone, "CallBackURL": callback_url, "AccountReference": account_reference,
               "TransactionDesc": transaction_desc}
    resp = requests.post(url, json=payload, headers=headers)
    return resp.json()

def africa_talking_momo(phone, amount):
    username = os.getenv("AT_USERNAME")
    api_key = os.getenv("AT_API_KEY")
    if not username or not api_key:
        return {"error":"AT credentials missing"}
    return {"ok":"call africastalking SDK here"}