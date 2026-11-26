"""Operate a fictional clinic queue over multiple CLI invocations."""
import argparse
import json
import sqlite3
from relay import Inbox,response

class PayerStore:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.execute('create table if not exists accepted(id text primary key, message text not null)')
    def submit(self,request):
        claim=request['entry'][0]['resource']
        case=claim['id']
        with self.db:
            if claim.get('supportingInfo'):
                self.update(case,'approved')
            else:
                self.db.execute('insert or ignore into accepted values(?,?)',
                    (case,json.dumps(response(case,'pending'))))
        return self.inquiry(case)
    def inquiry(self,case):
        row=self.db.execute('select message from accepted where id=?',(case,)).fetchone()
        if not row:
            raise ValueError('No accepted request for this identifier')
        return json.loads(row[0])
    def update(self,case,stage):
        with self.db:
            count=self.db.execute('update accepted set message=? where id=?',
                (json.dumps(response(case,stage)),case)).rowcount
            if not count:
                raise ValueError('Unknown payer case')

def main():
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['submit','inquire','request-document','attach','queue','history'])
    p.add_argument('--case',default='referral-104')
    p.add_argument('--timeout',action='store_true')
    p.add_argument('--db',default='clinic.db')
    a=p.parse_args()
    inbox=Inbox(a.db)
    payer=PayerStore(a.db+'.payer')
    if a.action=='submit':
        inbox.submit(a.case,payer,timeout=a.timeout)
    elif a.action=='inquire':
        inbox.receive(payer.inquiry(a.case))
    elif a.action=='request-document':
        payer.update(a.case,'needs-document')
        inbox.receive(payer.inquiry(a.case))
    elif a.action=='attach':
        case=next((r for r in inbox.queue() if r['id']==a.case),None)
        if case is None or case['state']!='needs-document':
            p.error('An outstanding document request is required')
        inbox.submit(a.case,payer,document='signed-referral')
    print(json.dumps(inbox.history() if a.action=='history' else inbox.queue(),indent=2))

if __name__=='__main__':
    main()

