try:
    data = json.loads(response.choices[0].message.content)
except Exception:
    data = {}  # 🚨 silencio operacionales