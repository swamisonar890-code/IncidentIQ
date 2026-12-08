"""Promote an existing account from a trusted local operator shell."""
import argparse
from sqlalchemy import select
from .db import Session,User

def main():
    p=argparse.ArgumentParser(); p.add_argument('email'); args=p.parse_args()
    with Session() as db:
        u=db.scalar(select(User).where(User.email==args.email.lower()))
        if not u: p.error('Register the account first')
        u.role='admin'; db.commit(); print('Admin role assigned')
if __name__=='__main__': main()
