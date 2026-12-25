from pathlib import Path
import json
def ref(k):return {'Ref':k}
def arn(k):return {'Fn::GetAtt':[k,'Arn']}
def allow(a,r):return dict(Effect='Allow',Action=a,Resource=r)
def policy(*statements):return {'Version':'2012-10-17','Statement':list(statements)}
def build():
    resources={}
    def add(key,kind,**kw):resources[key]=dict(Type='AWS::'+kind,Properties=kw)
    path='/agriconnect/monitor228/'
    root='arn:aws:ssm:ap-south-1:965952693857:parameter'+path
    hb=root+'heartbeat'
    st=root+'state'
    name='AgriConnectObserver228'
    add('Heartbeat','SSM::Parameter',Name=path+'heartbeat',Type='String',Tier='Standard',Value='{}')
    add('State','SSM::Parameter',Name=path+'state',Type='String',Tier='Standard',Value='{"mode":"pending","at":0}')
    add('HostReporter','IAM::Policy',Roles=['AgriConnectRuntime218-Role-pi5UdxM98eWw'],PolicyName='AgriConnectHeartbeat228',PolicyDocument=policy(allow('ssm:PutParameter',hb),allow('ssm:GetParameter',st)))
    add('Alerts','SNS::Topic',DisplayName='AgriConnect')
    add('Inbox','SNS::Subscription',Protocol='email',Endpoint=ref('AlertEmail'),TopicArn=ref('Alerts'))
    add('Logs','Logs::LogGroup',LogGroupName='/aws/lambda/'+name,RetentionInDays=7)
    add('ObserverRole','IAM::Role',AssumeRolePolicyDocument=policy(dict(Effect='Allow',Action='sts:AssumeRole',Principal={'Service':'lambda.amazonaws.com'})),Policies=[dict(PolicyName='Observe228',PolicyDocument=policy(allow('ec2:DescribeInstances','*'),allow('ssm:GetParameters',[st,hb]),allow('ssm:PutParameter',st),allow('sns:Publish',ref('Alerts')),allow(['logs:CreateLogStream','logs:PutLogEvents'],arn('Logs'))))])
    add('Observer','Lambda::Function',FunctionName=name,Role=arn('ObserverRole'),Code={'ZipFile':Path('observer.py').read_text()},Handler='index.handler',Runtime='python3.12',MemorySize=192,Timeout=90,Environment={'Variables':{'TOPIC':ref('Alerts')}})
    add('Clock','Events::Rule',ScheduleExpression='rate(5 minutes)',State='ENABLED',Targets=[dict(Arn=arn('Observer'),Id='Observe228',RetryPolicy={'MaximumRetryAttempts':0})])
    resources['Clock']['DependsOn']=['State','Heartbeat']
    add('Invoke','Lambda::Permission',Action='lambda:InvokeFunction',FunctionName=ref('Observer'),Principal='events.amazonaws.com',SourceArn=arn('Clock'))
    add('ObserverErrors','CloudWatch::Alarm',AlarmDescription='Monitoring function failed repeatedly. Inspect the observer.',Namespace='AWS/Lambda',MetricName='Errors',Statistic='Sum',Period=300,EvaluationPeriods=2,Threshold=1,ComparisonOperator='GreaterThanOrEqualToThreshold',TreatMissingData='notBreaching',Dimensions=[dict(Name='FunctionName',Value=ref('Observer'))],AlarmActions=[ref('Alerts')])
    return dict(AWSTemplateFormatVersion='2010-09-09',Description='AgriConnect V22.8 Mumbai timed demo monitoring only',Parameters={'AlertEmail':dict(Type='String',NoEcho=True,AllowedPattern=r'[^@,\s]+@[^@,\s]+\.[^@,\s]+')},Resources=resources,Outputs={'MonitorFunction':dict(Value=ref('Observer'))})
if __name__=='__main__':Path('AgriMonitor228.json').write_text(json.dumps(build(),indent=2))
