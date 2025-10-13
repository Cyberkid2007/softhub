from flask import Flask, request, jsonify
from rules_engine import RuleEngine
import json

app = Flask(__name__)
engine = RuleEngine("rules.json")

@app.route('/rules', methods=['GET'])
def get_rules():
    return jsonify(engine.rules)

@app.route('/rules', methods=['POST'])
def add_rule():
    rule = request.get_json()
    engine.add_rule(rule)
    return jsonify({"message": "Rule added."}), 201

@app.route('/events', methods=['POST'])
def receive_event():
    event = request.get_json()
    alerts = engine.evaluate(event)
    return jsonify(alerts), 200

if __name__ == '__main__':
    app.run(debug=True)