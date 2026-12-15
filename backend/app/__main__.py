"""Run with: python -m app"""
import os
from flask import Flask,jsonify
from flask_cors import CORS
from dotenv import load_dotenv
load_dotenv()
from .db import initialize_database
from .routes import api
app=Flask(__name__)
CORS(app,resources={r"/api/*":{"origins":os.getenv("CORS_ORIGIN","*")}})
app.register_blueprint(api)
@app.errorhandler(404)
def not_found(_e):return jsonify({"error":"Resource not found"}),404
@app.errorhandler(500)
def server_error(_e):return jsonify({"error":"Unexpected server error"}),500
initialize_database()
if __name__=="__main__":app.run(host=os.getenv("APP_HOST","127.0.0.1"),port=int(os.getenv("APP_PORT",5000)),debug=os.getenv("FLASK_ENV")=="development")
