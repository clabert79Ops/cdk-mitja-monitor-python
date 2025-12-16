from aws_cdk import (
    Stack,
    Duration,
    aws_lambda as _lambda,
    aws_iam as iam,
    aws_logs as logs,
    aws_events as events,
    aws_events_targets as targets,
    aws_secretsmanager as secretsmanager,
)
from constructs import Construct
import os

class MitjaStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)


        # Paths
        lambda_path = os.path.join(os.getcwd(), "lambda")
        layer_build_path = os.path.join(os.getcwd(), "layer_build")


        # --------------------------------------------------------------
        # SECRET TWILIO
        twilio_secret = secretsmanager.Secret(
            self,
            "TwilioSecret",
            secret_name="twilio/mitja-monitor",
            generate_secret_string=secretsmanager.SecretStringGenerator(
            secret_string_template='{"account_sid":"", "auth_token":"", "from":"whatsapp:+14155238886", "to":"whatsapp:+39XXXXXXXXXX"}',
            generate_string_key="auth_token",
            exclude_punctuation=True
            ),
        )
        # --------------------------------------------------------------

        # --------------------------------------------------------------
        # LAYER (dependencies)
        # --------------------------------------------------------------
        layer = _lambda.LayerVersion(
            self,
            "MitjaDepsLayer",
            code=_lambda.Code.from_asset(layer_build_path),
            compatible_runtimes=[_lambda.Runtime.PYTHON_3_10],
            description="Requests, BeautifulSoup, Twilio"
        )

        # --------------------------------------------------------------
        # LAMBDA FUNCTION
        # --------------------------------------------------------------
        fn = _lambda.Function(
            self,
            "MitjaMonitorFunction",
            runtime=_lambda.Runtime.PYTHON_3_10,
            handler="lambda_function.lambda_handler",
            code=_lambda.Code.from_asset(lambda_path),
            memory_size=512,
            timeout=Duration.seconds(30),
            layers=[layer],
            environment={
            "PARAMETER_NAME": "/race-monitor/mitja2026/hash",
            "TWILIO_SECRET_ARN": twilio_secret.secret_arn
            },
            log_retention=logs.RetentionDays.ONE_MONTH,
        )

        # Lambda → SSM permissions
        fn.add_to_role_policy(
            iam.PolicyStatement(
            actions=["ssm:GetParameter", "ssm:PutParameter"],
            resources=["*"]
            )
        )

        # Lambda → Secrets Manager
        fn.add_to_role_policy(
            iam.PolicyStatement(
            actions=["secretsmanager:GetSecretValue"],
            resources=[twilio_secret.secret_arn]
            )
        )

        # --------------------------------------------------------------
        # EventBridge schedule: ogni 30 minuti
        # --------------------------------------------------------------
        rule = events.Rule(
            self,
            "Every30MinutesRule",
            schedule=events.Schedule.cron(minute="0/30"),
        )
