import os, re, math, hashlib, io, csv, json
from collections import Counter
from functools import lru_cache
from sqlalchemy import select, or_, func
from sqlalchemy.orm import aliased
from .db import Document, Chunk
from .security import redact
MODE=os.getenv('EMBEDDING_MODE','hash')
def words(s): return re.findall(r'[a-z0-9_]+',s.lower())
@lru_cache(maxsize=1)
def model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer('BAAI/bge-small-en-v1.5',trust_remote_code=False)
@lru_cache(maxsize=1)
def reranker():
    from sentence_transformers import CrossEncoder
    return CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')
def embed(text,query=False):
    if MODE=='bge': return model().encode(('Represent this sentence for searching relevant passages: ' if query else '')+text,normalize_embeddings=True).tolist()
    v=[0.0]*384
    for w,n in Counter(words(text)).items():
        h=int.from_bytes(hashlib.blake2b(w.encode(),digest_size=8).digest(),'big'); v[h%384]+= (1+math.log(n))*(1 if (h>>63)&1 else -1)
    norm=math.sqrt(sum(x*x for x in v)) or 1
    return [x/norm for x in v]
def extract(name,raw):
    ext=name.rsplit('.',1)[-1].lower()
    if ext=='pdf':
        from pypdf import PdfReader
        reader=PdfReader(io.BytesIO(raw));
        if len(reader.pages)>100: raise ValueError('PDF exceeds 100 pages')
        return '\n'.join(p.extract_text() or '' for p in reader.pages)
    if ext not in ('txt','md','json','csv','log'): raise ValueError('Unsupported file type')
    s=raw.decode('utf-8-sig')
    if ext=='json': json.loads(s)
    if ext=='csv': list(csv.reader(io.StringIO(s)))
    return s
def ingest(db,owner,name,text,service='all',visibility='private'):
    text=redact(text).strip()
    if not text or len(text)>300000: raise ValueError('Document must contain 1–300,000 characters')
    version=(db.scalar(select(func.max(Document.version)).where(Document.owner==owner,Document.name==name)) or 0)+1
    doc=Document(owner=owner,name=name,version=version,service=service,visibility=visibility); db.add(doc); db.flush()
    tokens=text.split()
    for i in range(0,len(tokens),180):
        chunk=' '.join(tokens[i:i+220]); db.add(Chunk(document_id=doc.id,position=i//180,text=chunk,embedding=embed(chunk)))
    db.flush(); return doc

def permitted(owner): return or_(Document.owner==owner,Document.visibility=='shared')
def search(db,owner,query,service=None,k=5,mode='hybrid'):
    newer=aliased(Document)
    # Determine latest visible version before service filtering or candidate cap.
    visible_newer=or_(newer.owner==owner,newer.visibility=='shared')
    superseded=select(newer.id).where(newer.owner==Document.owner,newer.name==Document.name,newer.version>Document.version,visible_newer).exists()
    stmt=select(Chunk,Document).join(Document).where(permitted(owner),~superseded)
    if service: stmt=stmt.where(Document.service.in_([service,'all']))
    rows=db.execute(stmt.order_by(Chunk.id.desc()).limit(5000)).all()
    if not rows: return []
    q=embed(query,True); qw=set(words(query)); df=Counter(w for c,d in rows for w in set(words(c.text)) if w in qw)
    def lexical(c):
        tf=Counter(words(c.text)); return sum(math.log(1+(len(rows)-df[w]+.5)/(df[w]+.5))*tf[w]*2.2/(tf[w]+1.2) for w in qw if tf[w])
    dense={c.id:sum(a*b for a,b in zip(q,c.embedding)) for c,d in rows}; sparse={c.id:lexical(c) for c,d in rows}
    ranks={}
    for scores in [dense,sparse] if mode=='hybrid' else [dense]:
        for n,(i,s) in enumerate(sorted(scores.items(),key=lambda p:(-p[1],p[0]))):
            if s>0: ranks[i]=ranks.get(i,0)+1/(60+n+1)
    candidates=sorted([(c,d) for c,d in rows if c.id in ranks],key=lambda p:-ranks[p[0].id])[:max(k*4,20)]
    if mode=='hybrid' and candidates:
        if MODE=='bge':
            scores=reranker().predict([(query,c.text) for c,d in candidates]); candidates=[p for _,p in sorted(zip(scores,candidates),key=lambda p:-p[0])]
        else: candidates.sort(key=lambda p:-(ranks[p[0].id]+.02*len(qw&set(words(p[0].text)))/max(len(qw),1)))
    return [{'id':f'C{c.id}','document_id':d.id,'source':d.name,'version':d.version,'text':c.text,'service':d.service} for c,d in candidates[:k]]
