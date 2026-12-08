import os, hashlib, secrets, hmac, time, re
from collections import defaultdict, deque
from threading import Lock
import jwt
from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from .db import User, db_session
SECRET=os.getenv('JWT_SECRET') or secrets.token_urlsafe(48)
if len(SECRET)<32: raise RuntimeError('JWT_SECRET must be at least 32 characters')

def hash_password(password):
    salt=secrets.token_hex(16)
    digest=hashlib.scrypt(password.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1).hex()
    return f'{salt}:{digest}'
def verify_password(password, encoded):
    salt, digest=encoded.split(':')
    actual=hashlib.scrypt(password.encode(),salt=bytes.fromhex(salt),n=16384,r=8,p=1).hex()
    return hmac.compare_digest(actual,digest)
def token(user):
    return jwt.encode({'sub':str(user.id),'iat':int(time.time()),'exp':int(time.time())+3600,'iss':'incidentiq','aud':'incidentiq-api'},SECRET,algorithm='HS256')
bearer=HTTPBearer(auto_error=False)
def current_user(credentials: HTTPAuthorizationCredentials|None=Depends(bearer),db:Session=Depends(db_session)):
    try:
        if credentials is None: raise ValueError()
        payload=jwt.decode(credentials.credentials,SECRET,algorithms=['HS256'],issuer='incidentiq',audience='incidentiq-api',options={'require':['sub','exp','iat']})
        user=db.get(User,int(payload['sub']))
        if not user: raise ValueError()
        return user
    except (jwt.PyJWTError,ValueError,TypeError): raise HTTPException(401,'Authentication required')
def engineer(user:User=Depends(current_user)):
    if user.role not in ('admin','engineer'): raise HTTPException(403,'Engineer access required')
    return user

def redact(text):
    # Redact quoted values (including spaces), bearer tokens and bare secrets.
    key = r"(?i)(\b(?:password|api[_-]?key|access[_-]?token|refresh[_-]?token|token|secret|authorization)\b[\"']?\s*[=:]\s*)"
    values = r"(?:\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*'|(?:bearer\s+)?[^\s,;\"'}]+)"
    text=re.sub(key+values,lambda m:m.group(1)+'[REDACTED]',text)
    return re.sub(r'\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b','[EMAIL]',text)

class Limiter:
    def __init__(self): self.buckets=defaultdict(deque); self.lock=Lock()
    def allow(self,key,limit=30,window=60):
        now=time.monotonic()
        with self.lock:
            if len(self.buckets)>10000:
                for k in list(self.buckets):
                    if not self.buckets[k] or self.buckets[k][-1]<now-window: del self.buckets[k]
                if len(self.buckets)>10000 and key not in self.buckets: return False
            q=self.buckets[key]
            while q and q[0]<now-window: q.popleft()
            if len(q)>=limit: return False
            q.append(now); return True
