import requests
response = requests.get('http://localhost:11434/api/tags', timeout=5)
if response.status_code == 200:
    models = response.json().get('models', [])
    target_model = 'janus'
    found = False
    for model in models:
        model_name = model.get('name', '').lower()
        if target_model in model_name or model_name.startswith(target_model):
            print(f'FOUND: {model.get("name")}')
            found = True
            break
    if not found:
        print('Janus not found in:', [m.get('name') for m in models])
else:
    print('Ollama not responding')
