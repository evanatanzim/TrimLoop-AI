from pathlib import Path
import secrets

path = Path('.env')
if path.exists():
    print('.env already exists; no settings were changed.')
else:
    text = Path('.env.example').read_text(encoding='utf-8')
    for name in ('JWT_SECRET', 'EMBEDDING_TOKEN'):
        text = text.replace(name + '=\n', name + '=' + secrets.token_hex(32) + '\n')
    password = secrets.token_hex(16)
    text = text.replace('local_dev_only', password)
    path.write_text(text, encoding='utf-8')
    print('Created .env. Add GEMINI_API_KEY, ADMIN_EMAIL and ADMIN_PASSWORD before starting.')
