import os
from aws_cdk import App
import aws_cdk as cdk
from cdk_mitja_monitor_python.mitja_stack import MitjaStack

app = App()
MitjaStack(app, "MitjaMonitorStack", env=cdk.Environment(
    account=os.getenv('CDK_DEFAULT_ACCOUNT'),
    region=os.getenv('CDK_DEFAULT_REGION', 'eu-west-1')
))
app.synth()