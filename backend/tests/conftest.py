import os,tempfile
from pathlib import Path
os.environ['DATABASE_URL']='sqlite:///'+str(Path(tempfile.mkdtemp())/'tests.db')
os.environ['JWT_SECRET']='test-only-secret-not-for-use-in-deployment-12345'
os.environ['LLM_PROVIDER']='none'; os.environ['EMBEDDING_MODE']='hash'; os.environ['WORKFLOW_ENGINE']='native'
