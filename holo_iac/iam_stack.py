# iam_stack.py
from aws_cdk import Stack
from aws_cdk import aws_iam as iam
from constructs import Construct


class HoloIamStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs):
        super().__init__(scope, construct_id, **kwargs)

        # 创建 Role
        self.ec2_role = iam.Role(
            self,
            "HoloEc2Role",
            assumed_by=iam.ServicePrincipal("ec2.amazonaws.com"),  # type: ignore
            description="EC2 Role for SSM access",
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "AmazonSSMManagedInstanceCore"
                )
            ],
        )

        # 输出 Role ARN 供其他 stack 使用
        self.role_arn_output = self.ec2_role.role_arn
