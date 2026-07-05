import requests
import json

r = requests.get('http://localhost:8000/v1/tasks/deploy-services/marketcap')
data = r.json()
print(json.dumps(data, indent=2))
