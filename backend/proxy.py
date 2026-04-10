from flask import Flask, jsonify
from flask_cors import CORS
import requests

app = Flask(__name__)
CORS(app)

RYU = "http://localhost:8080"  # Ryu REST API

@app.route('/switches')
def switches():
    return jsonify(requests.get(f"{RYU}/stats/switches").json())

@app.route('/flows/<int:dpid>')
def flows(dpid):
    return jsonify(requests.get(f"{RYU}/stats/flow/{dpid}").json())

if __name__ == '__main__':
    app.run(port=5000)
