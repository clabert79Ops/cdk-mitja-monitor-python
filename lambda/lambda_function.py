import boto3
import hashlib
import requests
from bs4 import BeautifulSoup
import os
import json
from twilio.rest import Client


URL = "https://inscripciones.rpmsports.es/en/event/hyundai-mitja-marato-barcelona-by-brooks-2026/transfer-registration"
PARAMETER_NAME = os.environ.get("PARAMETER_NAME", "/race-monitor/mitja2026/hash")
REGION = os.environ.get("AWS_REGION", "eu-west-1")
USER_AGENT = "Mozilla/5.0 (compatible; MitjaMonitor/2.0)"
TWILIO_SECRET_ARN = os.environ["TWILIO_SECRET_ARN"]

ssm = boto3.client("ssm", region_name=REGION)
secrets = boto3.client("secretsmanager", region_name=REGION)

def get_twilio_creds():
    secret_value = secrets.get_secret_value(SecretId=TWILIO_SECRET_ARN)
    data = json.loads(secret_value["SecretString"])
    return data

def get_last_hash():
    try:
        resp = ssm.get_parameter(Name=PARAMETER_NAME)
        return resp["Parameter"]["Value"]
    except ssm.exceptions.ParameterNotFound:
        return None


def save_hash(value):
    ssm.put_parameter(Name=PARAMETER_NAME, Value=value, Type="String", Overwrite=True)

def get_page_text():
    headers = {"User-Agent": USER_AGENT}
    resp = requests.get(URL, headers=headers, timeout=30)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "html.parser")  
    text = soup.get_text(" ", strip=True).lower()
    keywords = ["transfer", "bib", "sell", "registration"]
    
    return " ".join([w for w in text.split() if any(k in w for k in keywords)])


def send_whatsapp_alert(old, new):
    creds = get_twilio_creds()
    twilio_client = Client(creds["account_sid"], creds["auth_token"])

    msg = (
        f"Cambio Mitja Marató 2026!\nLa pagina è cambiata:\n{URL}\n\nOld hash: {old}\nNew hash: {new}"
    )

    twilio_client.messages.create(
        body=msg,
        from_=creds["from"],
        to=creds["to"]
    )

def lambda_handler(event, context):
    text = get_page_text()
    current_hash = hashlib.sha256(text.encode()).hexdigest()
    last_hash = get_last_hash()


    if not last_hash:
        save_hash(current_hash)
        return {"status": "initialized"}


    if current_hash != last_hash:
        send_whatsapp_alert(last_hash, current_hash)
        save_hash(current_hash)
        return {"status": "changed"}


    return {"status": "no change"}