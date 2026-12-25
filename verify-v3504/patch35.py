import base64
def upgrade(before,host,read,adapt):
    worker=read('store34.py')+'\n'+read('bridge.py')
    strict=worker.replace('payload=json.load(sys.stdin)','''def unique(items):
        result=dict(items)
        need(len(items)==len(result))
        return result
    payload=json.load(sys.stdin,object_pairs_hook=unique,parse_constant=lambda _:need(False))''')
    compile(strict,'exchange','exec')
    enc=lambda s:base64.b64encode(s.encode()).decode()
    anchor='int actor=switch(s.role())'
    guard='''if(!"POST".equals(x.getRequestMethod())){ReadApi.reply(x,405,"{}");return;}
        for(String key:java.util.List.of("Origin","X-Agri-CSRF","X-Agri-Exchange","Content-Type")){
            if(h.get(key)==null || h.get(key).size()!=1){ReadApi.reply(x,403,"{}");return;}
        }
        '''
    style=':host{margin:0;background:#f6f6ef;'
    edits=[[[enc(worker),enc(strict)],[anchor,guard+anchor]],
        [['INVITE-ONLY DEMO &nbsp; / &nbsp; V34','INVITE-ONLY DEMO &nbsp; / &nbsp; V35'],
         [style,':host{overflow-wrap:anywhere;min-width:0}form>*,nav>*,.grid>*,.row>*{min-width:0}'+style],
         ["'Intelligence · V34.1'","'Intelligence · V35.0'"],["'AgriConnect AI · V34.1'","'AgriConnect AI · V35.0'"]]]
    after=[host.transform(t,edits[i%2]) for i,t in enumerate(before)]
    host.need([adapt.patch('security-v19/'+n,t) for n,t in zip(['Insights.java','insights.html'],after)]==after[2:],'Adapter mismatch')
    return before,after,[edits,[[host.digest(t.encode()) for t in pair] for pair in zip(before,after)]]
