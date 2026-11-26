"""SQLite-backed clinic inbox and two fictional payer transports."""
import argparse
import json
import sqlite3
from pathlib import Path

def bundle(resource):
    return {'resourceType':'Bundle','type':'collection','entry':[{'resource':resource}]}

def claim(case, document=None):
    resource={'resourceType':'Claim','id':case,'status':'active','use':'preauthorization',
        'patient':{'reference':'Patient/fictional-patient'},'identifier':[{'value':case}]}
    if document:
        resource['supportingInfo']=[{'sequence':1,'category':{'text':'documentation'},
            'valueReference':{'reference':'DocumentReference/'+document}}]
    return bundle(resource)

def response(case, stage):
    outcome={'pending':'queued','needs-document':'partial','approved':'complete'}[stage]
    resource={'resourceType':'ClaimResponse','id':case+'-'+stage,'status':'active',
        'use':'preauthorization','request':{'reference':'Claim/'+case},'outcome':outcome}
    if stage=='needs-document':
        resource['processNote']=[{'number':1,'text':'Signed referral form'}]
    return bundle(resource)

class PollingPayer:
    def __init__(self):
        self.accepted={}
    def submit(self,request):
        item=request['entry'][0]['resource']
        case=item['id']
        state='approved' if item.get('supportingInfo') else 'pending'
        self.accepted[case]=response(case,state)
        return self.accepted[case]
    def inquiry(self,case):
        return self.accepted[case]

class CallbackPayer(PollingPayer):
    def submit(self,request):
        super().submit(request)
        return None
    def deliver(self,case):
        return self.accepted[case]

class Inbox:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.executescript("""
          create table if not exists cases(id text primary key, state text, task text);
          create table if not exists history(seq integer primary key, case_id text, kind text, payload text);
          create table if not exists seen(id text primary key,payload text);
        """)
    def record(self,case,kind,payload):
        self.db.execute('insert into history(case_id,kind,payload) values(?,?,?)',(case,kind,json.dumps(payload,sort_keys=True)))
    def submit(self,case,payer,document=None,timeout=False):
        request=claim(case,document)
        with self.db:
            self.db.execute("insert or ignore into cases values(?,'pending','Await payer')",(case,))
            self.record(case,'submit',request)
        result=payer.submit(request)
        if timeout:
            with self.db:
                self.record(case,'timeout',{'accepted_locally':False})
        elif result:
            self.receive(result)
    def receive(self,message):
        resource=message['entry'][0]['resource']
        case=resource['request']['reference'].removeprefix('Claim/')
        state,task={'queued':('pending','Await payer'),'partial':('needs-document','Upload signed referral form'),
            'complete':('approved','File payer response')}[resource['outcome']]
        with self.db:
            row=self.db.execute('select state from cases where id=?',(case,)).fetchone()
            if not row:
                raise ValueError('Unknown case')
            encoded=json.dumps(message,sort_keys=True)
            prior=self.db.execute('select payload from seen where id=?',(resource['id'],)).fetchone()
            if prior and prior[0]!=encoded:
                raise ValueError('Conflicting response identifier')
            self.record(case,'duplicate' if prior else 'response',message)
            if prior:
                return
            self.db.execute('insert into seen values(?,?)',(resource['id'],encoded))
            if row[0]!='approved' and not (row[0]=='needs-document' and state=='pending'):
                self.db.execute('update cases set state=?,task=? where id=?',(state,task,case))
    def queue(self):
        return [dict(id=i,state=s,next_action=t) for i,s,t in self.db.execute('select * from cases order by id')]
    def history(self):
        return [dict(sequence=n,case=i,kind=k,message=json.loads(m)) for n,i,k,m in self.db.execute('select * from history order by seq')]

def scenario(payer):
    inbox=Inbox(':memory:')
    case='referral-104'
    inbox.submit(case,payer,timeout=True)
    ack=payer.inquiry(case) if type(payer)==PollingPayer else payer.deliver(case)
    inbox.receive(ack)
    inbox.receive(ack)
    inbox.receive(response(case,'needs-document'))
    waiting=inbox.queue()
    inbox.submit(case,payer,document='signed-referral')
    if isinstance(payer,CallbackPayer):
        inbox.receive(payer.deliver(case))
    return dict(waiting=waiting,completed=inbox.queue(),history=inbox.history())

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--payer',choices=['poll','callback'],default='poll')
    a=p.parse_args()
    print(json.dumps(scenario(PollingPayer() if a.payer=='poll' else CallbackPayer()),indent=2))

