"""Project order events into V2/V3's inbox and monthly totals."""
from pathlib import Path
import sys, time, json, sqlite3, datetime, base64
from confluent_kafka import Consumer, Producer, KafkaException
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'ai-engine'))
import worker

BROKER='broker:9092'
TOPIC='agri.orders.v1'
GROUP='agri-forecast-v1'
DB=Path('.local/delivery/deliveries.sqlite')

def reader(group=GROUP):
    return Consumer({'bootstrap.servers':BROKER,'group.id':group,
        'enable.auto.commit':False,'enable.auto.offset.store':False,
        'auto.offset.reset':'earliest','allow.auto.create.topics':False,
        'session.timeout.ms':10000,'max.poll.interval.ms':60000})

def publisher():
    return Producer({'bootstrap.servers':BROKER,'partitioner':'murmur2_random','acks':'all','enable.idempotence':True,
                     'delivery.timeout.ms':15000,'request.timeout.ms':5000})

def decode(msg):
    payload=json.loads(msg.value() or b'')
    if not isinstance(payload,dict) or payload.get('version')!=1:
        raise ValueError('Unsupported schema')
    event=payload.get('data')
    if not isinstance(event,dict) or event.get('event') not in ('Reserved','Paid','Dispatched','Delivered','Cancelled'):
        raise ValueError('Invalid event')
    for k in ['id','trade_id','crop','kg','price']:
        if type(event.get(k)) is not int or not (0 if k=='crop' else 1)<=event[k]<=2**63-1:
            raise ValueError('Invalid '+k)
    if str(event['trade_id']).encode()!=msg.key():raise ValueError('Incorrect order key')
    if not isinstance(event.get('occurred'),str):raise ValueError('Missing time')
    if not datetime.datetime.fromisoformat(event['occurred']).tzinfo:raise ValueError('Missing time zone')
    return event

def confirmed(producer,topic,key,body):
    errors=[]
    producer.produce(topic,key=key,value=body,on_delivery=lambda err,record:errors.append(err))
    if producer.flush(20) or not errors or errors[0] is not None:
        raise RuntimeError('Kafka delivery unconfirmed')

def process(c,p,db,msg,after_store=lambda:None):
    if msg.error():raise KafkaException(msg.error())
    try:
        event=decode(msg)
    except (ValueError,OverflowError,UnicodeError,RecursionError) as err:
        identity=f'{msg.topic()}:{msg.partition()}:{msg.offset()}'
        body=json.dumps({'origin':identity,'reason':type(err).__name__,
                         'sample':base64.b64encode((msg.value() or b'')[:8192]).decode()})
        confirmed(p,TOPIC+'.dlq',identity,body)
        print('Quarantined',identity,flush=True)
    else:
        for attempt in range(3):
            try:
                inserted=worker.consume(db,event)
                break
            except sqlite3.OperationalError:
                if attempt==2:raise
                time.sleep(.25*2**attempt)
        after_store()
        print('Applied' if inserted else 'Duplicate skipped',event['id'],event['event'],flush=True)
        if inserted and event['event']=='Delivered':worker.report(db)
    # Commit only this partition after durable handling. Reopen on failure.
    offsets=c.commit(message=msg,asynchronous=False)
    if any(tp.error for tp in offsets):raise RuntimeError('Offset commit failed')

def run():
    db=worker.init(DB)
    while True:
        c=reader()
        try:
            p=publisher()
            c.subscribe([TOPIC])
            print('Forecast consumer ready',GROUP,flush=True)
            while True:
                msg=c.poll(1)
                if msg is not None:process(c,p,db,msg)
        except (KafkaException,sqlite3.Error,RuntimeError,BufferError) as err:
            print('Offset pending, restarting consumer:',type(err).__name__,flush=True)
            time.sleep(3)
        finally:c.close()

if __name__=='__main__':
    try:run()
    except KeyboardInterrupt:pass
