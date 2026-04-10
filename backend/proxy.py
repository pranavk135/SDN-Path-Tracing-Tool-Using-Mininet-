from flask import Flask, jsonify, request
from flask_cors import CORS
import requests

app = Flask(__name__)
CORS(app)

RYU = "http://localhost:8080"

@app.route('/switches')
def switches():
    return jsonify(requests.get(f"{RYU}/stats/switches").json())

@app.route('/flows/<int:dpid>')
def flows(dpid):
    return jsonify(requests.get(f"{RYU}/stats/flow/{dpid}").json())

@app.route('/blocked')
def get_blocked():
    """Return currently blocked MAC pairs"""
    from backend_state import BLOCKED_PAIRS
    return jsonify({'blocked': list(BLOCKED_PAIRS)})

@app.route('/unblock', methods=['POST'])
def unblock():
    """Remove block between two MACs by deleting DROP flow rules"""
    data = request.json
    src = data.get('src')
    dst = data.get('dst')

    switches_res = requests.get(f"{RYU}/stats/switches").json()

    for sw in switches_res:
        # Delete flow rule matching this src/dst on each switch
        payload = {
            "dpid": sw,
            "priority": 10,
            "match": {
                "dl_src": src,
                "dl_dst": dst
            }
        }
        requests.delete(f"{RYU}/stats/flow/{sw}", json=payload)

    return jsonify({'status': 'unblocked', 'src': src, 'dst': dst})

if __name__ == '__main__':
    app.run(port=5000)
