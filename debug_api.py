import requests
import json

# Test the API response
r = requests.get('http://localhost:8000/v1/tasks/deploy-services/marketcap')
data = r.json()

print("API Response:")
print(json.dumps(data, indent=2))
print("\nChecking salary fields:")
print(f"medianSalaryUsd exists: {'medianSalaryUsd' in data}")
print(f"medianSalaryUsd value: {data.get('medianSalaryUsd')}")
print(f"medianSalaryUsd is truthy: {bool(data.get('medianSalaryUsd'))}")
print(f"averageSalaryUsd exists: {'averageSalaryUsd' in data}")
print(f"averageSalaryUsd value: {data.get('averageSalaryUsd')}")
print(f"averageSalaryUsd is truthy: {bool(data.get('averageSalaryUsd'))}")
