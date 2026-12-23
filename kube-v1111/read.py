"""Runs inside the V11 consumer or simulator. No consumer offset writes."""
import sys,json,sqlite3,time,uuid
from contextlib import closing
def read(order,events):
    from confluent_kafka import Consumer,TopicPartition
    with closing(sqlite3.connect('file:.local/delivery/deliveries.sqlite?mode=ro',uri=True,timeout=3)) as db:
        inbox=dict(db.execute('select id,event from inbox where id in (?,?,?,?)',list(events)))
        total=db.execute('select coalesce(sum(kg),0) from monthly').fetchone()[0]
    if inbox!=events:raise ValueError('Delivery inbox incomplete')
    topic='agri.orders.v1'
    c=Consumer({'bootstrap.servers':'broker:9092','group.id':'v11-inspect-'+uuid.uuid4().hex,
        'enable.auto.commit':False,'enable.auto.offset.store':False,'allow.auto.create.topics':False,'log_level':0})
    try:
        starts=[];ends={};seen={}
        for p in range(3):
            lo,hi=c.get_watermark_offsets(TopicPartition(topic,p),timeout=4)
            if lo<hi:starts.append(TopicPartition(topic,p,max(lo,hi-500)));ends[p]=hi
        if starts:c.assign(starts)
        until=time.monotonic()+10
        while ends and time.monotonic()<until:
            msg=c.poll(.3)
            if msg is None or msg.error() or msg.partition() not in ends:continue
            part=msg.partition()
            if msg.offset()<ends[part]:
                try:
                    v=json.loads(msg.value())
                    d=v['data']; eid=d['id']
                except (TypeError,ValueError,KeyError):continue
                if eid in events:
                    if (v['version'],msg.key(),d['trade_id'],d['event'],d['kg'],d['crop'],d['price'])!=(1,str(order).encode(),order,events[eid],10,2,68):raise ValueError('Kafka payload mismatch')
                    seen.setdefault(eid,(part,msg.offset()))
            if msg.offset()+1>=ends[part]:del ends[part]
        if ends or set(seen)!=set(events):raise ValueError('Kafka evidence missing or outside 500-record window')
        positions=[seen[k] for k in events]
        if len({p for p,o in positions})!=1 or positions!=sorted(positions):raise ValueError('Kafka partition or ordering mismatch')
        return dict(total=total,positions=positions)
    finally:c.close()
if __name__=='__main__':
    try:
        order=int(sys.argv[1])
        if len(sys.argv)==2:
            with closing(sqlite3.connect('file:.local/v7/payments.sqlite?mode=ro',uri=True)) as db:
                print(json.dumps(db.execute('select action,result,amount from receipt where trade=? order by action',(order,)).fetchall()))
        else:print(json.dumps(read(order,{int(i):name for i,name in json.loads(sys.argv[2])})))
    except Exception as e:sys.exit(str(e) if isinstance(e,ValueError) else type(e).__name__)
