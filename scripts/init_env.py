from pathlib import Path
from secrets import token_hex
p=Path(__file__).resolve().parents[1]/'.env'
if p.exists(): print('.env already exists; not overwritten')
else:
    p.write_text('\n'.join(f'{name}={token_hex(32)}' for name in ['JWT_SECRET','POSTGRES_PASSWORD','GRAFANA_PASSWORD'])+'\n'); p.chmod(0o600); print('Generated .env')
